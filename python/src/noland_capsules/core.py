"""Pure helpers for the bridge. No I/O here, so they are easy to unit test."""

from __future__ import annotations

import json
from typing import Any

DEFAULT_URL = "https://capsules.nolandsoftwarellc.com/mcp/readonly"

Message = dict[str, Any]


def error_response(msg_id: Any, message: str, code: int = -32000) -> Message:
    """Build a JSON-RPC error response for a request id."""
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}


def expects_reply(message: Any) -> bool:
    """True when a JSON-RPC message is a request (it has an id and a method)."""
    return isinstance(message, dict) and "id" in message and "method" in message


def parse_sse(text: str) -> list[Message]:
    """Extract JSON-RPC messages from an SSE body."""
    messages: list[Message] = []
    for block in text.replace("\r\n", "\n").split("\n\n"):
        data = "\n".join(
            line[5:].removeprefix(" ") for line in block.split("\n") if line.startswith("data:")
        )
        if data.strip():
            messages.append(json.loads(data))
    return messages


def parse_body(content_type: str, text: str) -> list[Message]:
    """Turn an HTTP response body into a list of JSON-RPC messages."""
    if not text.strip():
        return []
    parsed = parse_sse(text) if "text/event-stream" in content_type else json.loads(text)
    return parsed if isinstance(parsed, list) else [parsed]
