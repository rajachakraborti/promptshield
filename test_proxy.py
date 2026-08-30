"""
Test Client Script for PromptShield Proxy
Demonstrates PII redaction and OpenAI-compatible chat completion proxying.
"""

import asyncio
import httpx
from main import app


async def run_tests():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        print("\n--- Test 1: Direct Sanitization Endpoint ---")
        dirty_prompt = (
            "Hello, my SSN is 123-45-6789, email is raja.chakraborty@example.com, "
            "phone is (650) 555-0199, and API key is sk-1234567890abcdef1234567890."
        )

        response = await client.post("/sanitize", json={"prompt": dirty_prompt})
        assert response.status_code == 200
        data = response.json()

        print(f"Original:  {data['original_prompt']}")
        print(f"Sanitized: {data['sanitized_prompt']}")
        print(f"Entities Detected: {len(data['entities_detected'])}")
        for entity in data['entities_detected']:
            print(f"  - [{entity['type']}]: {entity['value']}")

        assert "[SSN_REDACTED]" in data['sanitized_prompt']
        assert "[EMAIL_REDACTED]" in data['sanitized_prompt']
        assert "[PHONE_REDACTED]" in data['sanitized_prompt']
        assert "[API_KEY_REDACTED]" in data['sanitized_prompt']
        print("[SUCCESS] Test 1 Passed!")

        print("\n--- Test 2: OpenAI-Compatible Chat Proxy ---")
        payload = {
            "model": "gpt-4o",
            "messages": [
                {"role": "system", "content": "You are a helpful customer support assistant."},
                {"role": "user", "content": "Please refund card 4111-2222-3333-4444 for john.doe@company.com"},
            ]
        }

        response = await client.post("/v1/chat/completions", json=payload)
        assert response.status_code == 200
        data = response.json()

        print("Proxy Response:")
        print(f"  Model: {data['model']}")
        print(f"  Entities Redacted: {data['promptshield_meta']['entities_redacted_count']}")
        print(f"  Guarded Message Content: {data['promptshield_meta']['sanitized_messages'][1]['content']}")

        assert "[CREDIT_CARD_REDACTED]" in data['promptshield_meta']['sanitized_messages'][1]['content']
        assert "[EMAIL_REDACTED]" in data['promptshield_meta']['sanitized_messages'][1]['content']
        print("[SUCCESS] Test 2 Passed!")

        print("\n--- Test 3: Audit Statistics Endpoint ---")
        response = await client.get("/stats")
        assert response.status_code == 200
        data = response.json()
        print("Audit Stats:", data)
        assert data["total_prompts_processed"] >= 2
        print("[SUCCESS] Test 3 Passed!")

    print("\n[COMPLETE] All PromptShield Proxy Tests Passed Successfully!")


if __name__ == "__main__":
    asyncio.run(run_tests())
