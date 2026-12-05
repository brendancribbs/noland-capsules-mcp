import io
import json

from noland_capsules.bridge import forward, run_bridge
from noland_capsules.core import error_response, expects_reply, parse_body, parse_sse


def ok(body, headers=None, status=200):
    return status, {"content-type": "application/json", **(headers or {})}, json.dumps(body)


def test_expects_reply():
    assert expects_reply({"jsonrpc": "2.0", "id": 1, "method": "ping"})
    assert not expects_reply({"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert not expects_reply(None)


def test_error_response():
    assert error_response(7, "boom") == {
        "jsonrpc": "2.0",
        "id": 7,
        "error": {"code": -32000, "message": "boom"},
    }


def test_parse_sse_and_body():
    assert parse_sse('event: message\ndata: {"id":1}\n\ndata: {"id":2}\n\n') == [
        {"id": 1},
        {"id": 2},
    ]
    assert parse_body("application/json", '{"id":1}') == [{"id": 1}]
    assert parse_body("text/event-stream", 'data: {"id":3}\n\n') == [{"id": 3}]
    assert parse_body("application/json", "") == []
    assert parse_body("application/json", '[{"id":1},{"id":2}]') == [{"id": 1}, {"id": 2}]


def test_forward_keeps_session_id():
    state = {"url": "http://x", "session_id": None}
    out = forward(
        {"jsonrpc": "2.0", "id": 1, "method": "ping"},
        state,
        lambda *_: ok({"jsonrpc": "2.0", "id": 1, "result": {}}, {"mcp-session-id": "abc"}),
    )
    assert out == [{"jsonrpc": "2.0", "id": 1, "result": {}}]
    assert state["session_id"] == "abc"


def test_forward_network_failure():
    def boom(*_):
        raise OSError("offline")

    state = {"url": "http://x", "session_id": None}
    [reply] = forward({"jsonrpc": "2.0", "id": 5, "method": "ping"}, state, boom)
    assert reply["id"] == 5 and "offline" in reply["error"]["message"]
    assert forward({"jsonrpc": "2.0", "method": "notifications/initialized"}, state, boom) == []


def test_run_bridge_pipes_lines():
    def transport(_url, _headers, body):
        return ok({"jsonrpc": "2.0", "id": json.loads(body)["id"], "result": "ok"})

    stdin = io.StringIO('{"jsonrpc":"2.0","id":9,"method":"ping"}\nnot json\n')
    stdout = io.StringIO()
    run_bridge(stdin, stdout, "http://x", transport)
    lines = [json.loads(line) for line in stdout.getvalue().strip().split("\n")]
    assert any(m.get("id") == 9 and m.get("result") == "ok" for m in lines)
    assert any(m.get("error", {}).get("code") == -32700 for m in lines)
