"""Stdio to streamable HTTP forwarder, standard library only."""

from __future__ import annotations

import json
import sys
import threading
import urllib.error
import urllib.request
from typing import Any, Callable, TextIO

from .core import DEFAULT_URL, Message, error_response, expects_reply, parse_body

# transport(url, headers, body) -> (status, response headers, text)
Transport = Callable[[str, dict[str, str], bytes], tuple[int, dict[str, str], str]]


def http_transport(
    url: str, headers: dict[str, str], body: bytes
) -> tuple[int, dict[str, str], str]:
    """POST with urllib. HTTP error statuses are returned, not raised."""
    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=60) as res:
            return res.status, {k.lower(): v for k, v in res.headers.items()}, res.read().decode()
    except urllib.error.HTTPError as err:
        return err.code, {k.lower(): v for k, v in err.headers.items()}, err.read().decode()


def forward(
    message: Any, state: dict[str, Any], transport: Transport = http_transport
) -> list[Message]:
    """Forward one JSON-RPC message to the remote server and return the replies."""
    headers = {
        "content-type": "application/json",
        "accept": "application/json, text/event-stream",
        "user-agent": "noland-capsules-bridge/1.0",
    }
    if state.get("session_id"):
        headers["mcp-session-id"] = state["session_id"]
    try:
        status, res_headers, text = transport(state["url"], headers, json.dumps(message).encode())
        if res_headers.get("mcp-session-id"):
            state["session_id"] = res_headers["mcp-session-id"]
        if status >= 400 and not text.lstrip().startswith("{"):
            raise RuntimeError(f"HTTP {status}")
        return parse_body(res_headers.get("content-type", ""), text)
    except Exception as err:  # noqa: BLE001
        if not expects_reply(message):
            return []
        return [error_response(message["id"], f"Remote server unreachable: {err}")]


def run_bridge(
    stdin: TextIO = sys.stdin,
    stdout: TextIO = sys.stdout,
    url: str = DEFAULT_URL,
    transport: Transport = http_transport,
) -> None:
    """Read newline delimited JSON-RPC from stdin, write replies to stdout."""
    state: dict[str, Any] = {"url": url, "session_id": None}
    lock = threading.Lock()
    workers: list[threading.Thread] = []

    def write(msg: Message) -> None:
        with lock:
            stdout.write(json.dumps(msg) + "\n")
            stdout.flush()

    def handle(message: Any) -> None:
        for reply in forward(message, state, transport):
            write(reply)

    for line in stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            write(error_response(None, "Parse error", -32700))
            continue
        worker = threading.Thread(target=handle, args=(message,), daemon=True)
        worker.start()
        workers.append(worker)
    for worker in workers:
        worker.join()
