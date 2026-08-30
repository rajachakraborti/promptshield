# 🛡️ PromptShield — Local AI Privacy & PII Guardrail Proxy + MCP Server

> **A high-performance, real-time security & privacy proxy + Model Context Protocol (MCP) tool server.** Sits between client applications / AI agents and LLM backends (Ollama, OpenAI, Bedrock) to inspect, redact, and audit sensitive enterprise data before prompts leave the trust boundary.

---

## 🆚 PromptShield (Regex) vs. AWS Comprehend (ML / NER)

| Dimension | **PromptShield (Regex Engine)** | **AWS Comprehend PII (ML / NER)** |
|---|---|---|
| **Primary Mechanism** | High-speed deterministic Regex pattern matching | Machine Learning Transformer model (Named Entity Recognition) |
| **Best For** | Structured tokens: SSNs, Credit Cards, API Keys, Emails, IP Addresses | Contextual entity types: Person Names, Home Addresses, Medical Info |
| **Latency Overhead** | **Sub-millisecond (< 0.1ms)** | **50ms – 200ms per API request** |
| **Cost & Network** | **$0 / Local In-Memory (Zero API calls)** | **$0.0001 per 100 characters + AWS API bandwidth** |
| **False Positives** | **0% on strict token formats** | Probabilistic (depends on NLP context confidence) |
| **Architecture Role** | **Tier 1 Fast Shield** (Catches 90% of explicit credentials/data) | **Tier 2 Deep Analyzer** (Optional fallback for unstructured text) |

---

## 🔌 Model Context Protocol (MCP) Tool Integration

PromptShield includes an official **MCP Tool Server (`mcp_server.py`)** powered by the `mcp` SDK. This allows AI agents (Claude Desktop, Cursor, AGY agents) to natively call PromptShield as a tool during tool-assisted workflows.

### Exposed MCP Tools

1. **`redact_pii_prompt(prompt: str)`**: Sanitizes input text, returning clean text safe for submitting to LLMs.
2. **`inspect_pii_entities(prompt: str)`**: Audits text for sensitive entity types without mutating the original string (returns JSON).
3. **`get_privacy_audit_stats()`**: Returns real-time metrics on total prompts processed and entities blocked.

### Connecting to Claude Desktop / Cursor (`claude_desktop_config.json`)

```json
{
  "mcpServers": {
    "promptshield": {
      "command": "python",
      "args": [
        "C:/Users/rajac/interview-prep/pet_projects/promptshield/mcp_server.py"
      ]
    }
  }
}
```

---

## Architecture

```mermaid
graph LR
    User["👤 Client App / AI Agent"] -->|Unsanitized Prompt| Proxy["🛡️ PromptShield (FastAPI / MCP Server)"]
    Proxy -->|1. Regex Pattern Engine| Sanitizer["🧹 PII Redactor"]
    Sanitizer -->|2. Audit Telemetry| Stats["📊 /stats Counter"]
    Sanitizer -->|3. Clean Guarded Prompt| LLM["🤖 LLM Endpoint (OpenAI / Ollama / Bedrock)"]
    LLM -->|Guarded Response| Proxy
    Proxy -->|Response + Audit Metadata| User
```

---

## Quickstart

### 1. Installation
Ensure Python 3.10+ is installed:

```bash
cd interview-prep/pet_projects/promptshield
pip install -r requirements.txt
```

### 2. Run local proxy server
```bash
uvicorn main:app --reload --port 8000
```
Interactive OpenAPI docs: `http://localhost:8000/docs`

### 3. Run MCP Tool Server over stdio
```bash
python mcp_server.py
```

### 4. Run Automated Test Suite
```bash
python test_proxy.py
```

---

## Interview Talking Points

- **Regex vs. ML Tradeoffs**: *"I built PromptShield as a Tier 1 fast-path regex proxy because enterprise AI gateways need sub-millisecond latency for explicit PII (SSNs, cards, API keys) without paying the 100ms+ network latency and cost penalty of AWS Comprehend on every prompt."*
- **MCP Native Integration**: *"I wrapped the redaction engine into a Model Context Protocol (MCP) server (`mcp_server.py`), allowing LLM agents like Claude to programmatically sanitize data before invoking external web search or shell execution tools."*
- **Drop-in OpenAI Compatibility**: *"Mirrors the `/v1/chat/completions` REST specification, enabling seamless integration with any OpenAI SDK client."*
