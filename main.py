"""
PromptShield — Local AI Privacy & PII Guardrail Proxy
Author: Raja Chakraborty

A high-performance FastAPI proxy that sits between application clients and LLM endpoints
(Ollama, OpenAI, Bedrock). Automatically detects and redacts sensitive PII (emails, SSNs,
credit cards, IP addresses, API keys) from prompts before they leave the enterprise boundary.
"""

import re
import time
from typing import Dict, List, Any, Optional
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
import httpx

app = FastAPI(
    title="PromptShield — AI Privacy Guardrail Proxy",
    description="Inspects, redacts, and audits sensitive PII in LLM prompts in real time.",
    version="1.0.0",
)

# -----------------------------------------------------------------------------
# PII Detection Patterns
# -----------------------------------------------------------------------------
PII_PATTERNS = {
    "SSN": (r"\b\d{3}[-.\s]?\d{2}[-.\s]?\d{4}\b", "[SSN_REDACTED]"),
    "CREDIT_CARD": (r"\b(?:4[0-9]{3}|5[1-5][0-9]{2})[-.\s]?[0-9]{4}[-.\s]?[0-9]{4}[-.\s]?[0-9]{4}\b", "[CREDIT_CARD_REDACTED]"),
    "EMAIL": (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "[EMAIL_REDACTED]"),
    "PHONE": (r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b", "[PHONE_REDACTED]"),
    "IP_ADDRESS": (r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b", "[IP_ADDRESS_REDACTED]"),
    "API_KEY": (r"\b(?:sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36})\b", "[API_KEY_REDACTED]"),
}

# In-memory stats counter
STATS = {
    "prompts_processed": 0,
    "entities_redacted": 0,
    "redactions_by_type": {key: 0 for key in PII_PATTERNS.keys()},
    "start_time": time.time(),
}


# -----------------------------------------------------------------------------
# Data Models
# -----------------------------------------------------------------------------
class SanitizeRequest(BaseModel):
    prompt: str = Field(..., example="My SSN is 123-45-6789 and email is test@example.com")


class SanitizeResponse(BaseModel):
    original_prompt: str
    sanitized_prompt: str
    entities_detected: List[Dict[str, str]]
    is_modified: bool


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: str = "gpt-3.5-turbo"
    messages: List[ChatMessage]
    temperature: Optional[float] = 0.7


# -----------------------------------------------------------------------------
# Core Sanitization Logic
# -----------------------------------------------------------------------------
def sanitize_text(text: str) -> tuple[str, List[Dict[str, str]]]:
    sanitized = text
    detected = []

    for entity_type, (pattern, replacement) in PII_PATTERNS.items():
        matches = re.findall(pattern, text)
        for match in set(matches):
            detected.append({"type": entity_type, "value": match})
            sanitized = re.sub(re.escape(match), replacement, sanitized)
            STATS["entities_redacted"] += 1
            STATS["redactions_by_type"][entity_type] += 1

    STATS["prompts_processed"] += 1
    return sanitized, detected


# -----------------------------------------------------------------------------
# Endpoints
# -----------------------------------------------------------------------------
@app.get("/")
def root():
    return {
        "status": "active",
        "service": "PromptShield AI Privacy Guardrail Proxy",
        "docs": "/docs",
    }


@app.post("/sanitize", response_model=SanitizeResponse)
def sanitize_prompt(req: SanitizeRequest):
    """Directly inspects and sanitizes a prompt without forwarding to an LLM."""
    sanitized, detected = sanitize_text(req.prompt)
    return SanitizeResponse(
        original_prompt=req.prompt,
        sanitized_prompt=sanitized,
        entities_detected=detected,
        is_modified=len(detected) > 0,
    )


@app.post("/v1/chat/completions")
async def chat_completions_proxy(req: ChatCompletionRequest, target_url: Optional[str] = None):
    """
    OpenAI-compatible proxy endpoint. Sanitizes user messages, then forwards
    the request to an upstream LLM server (or returns a mock guarded response).
    """
    sanitized_messages = []
    total_detected = []

    for msg in req.messages:
        if msg.role == "user":
            sanitized_content, detected = sanitize_text(msg.content)
            sanitized_messages.append({"role": msg.role, "content": sanitized_content})
            total_detected.extend(detected)
        else:
            sanitized_messages.append({"role": msg.role, "content": msg.content})

    # If target_url is provided, forward via HTTPX; otherwise return mock completion
    if target_url:
        payload = req.model_dump()
        payload["messages"] = sanitized_messages
        async with httpx.AsyncClient() as client:
            try:
                resp = await client.post(target_url, json=payload, timeout=30.0)
                return resp.json()
            except Exception as e:
                raise HTTPException(status_code=502, detail=f"Upstream LLM error: {str(e)}")

    # Mock response illustrating proxy protection
    return {
        "id": f"promptshield-{int(time.time())}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": req.model,
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": f"[PromptShield Guarded Response] Received prompt after redacting {len(total_detected)} sensitive entities.",
                },
                "finish_reason": "stop",
            }
        ],
        "promptshield_meta": {
            "entities_redacted_count": len(total_detected),
            "sanitized_messages": sanitized_messages,
        },
    }


@app.get("/stats")
def get_stats():
    """Returns runtime audit statistics on prompts sanitized and PII entities blocked."""
    uptime_seconds = int(time.time() - STATS["start_time"])
    return {
        "uptime_seconds": uptime_seconds,
        "total_prompts_processed": STATS["prompts_processed"],
        "total_entities_redacted": STATS["entities_redacted"],
        "breakdown_by_type": STATS["redactions_by_type"],
    }
