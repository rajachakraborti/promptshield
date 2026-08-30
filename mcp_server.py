"""
PromptShield — Model Context Protocol (MCP) Server
Author: Raja Chakraborty

Exposes PromptShield's privacy & PII redaction engine as standard MCP tools
that can be invoked by AI agents (Claude Desktop, Cursor, Custom Agents).
"""

from mcp.server import MCPServer
from main import sanitize_text, STATS
import json

# Initialize MCP Server
server = MCPServer("PromptShield-Privacy-Guardrail")


@server.tool()
def redact_pii_prompt(prompt: str) -> str:
    """
    Inspects and redacts sensitive PII (SSNs, Credit Cards, Emails, Phone Numbers, API Keys)
    from prompt text. Returns sanitized text safe for submitting to LLMs.
    """
    sanitized, _ = sanitize_text(prompt)
    return sanitized


@server.tool()
def inspect_pii_entities(prompt: str) -> str:
    """
    Inspects text for PII entities without modifying the original text.
    Returns a JSON string listing all detected entity types and matched strings.
    """
    _, detected = sanitize_text(prompt)
    return json.dumps({
        "detected_count": len(detected),
        "entities": detected
    }, indent=2)


@server.tool()
def get_privacy_audit_stats() -> str:
    """
    Returns audit statistics on total prompts processed and sensitive entity types blocked.
    """
    return json.dumps(STATS, indent=2)


if __name__ == "__main__":
    # Runs standard MCP server over stdio for agent connection
    server.run(transport="stdio")
