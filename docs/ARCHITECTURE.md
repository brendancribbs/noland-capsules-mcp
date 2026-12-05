# Architecture

The remote server at `/mcp/readonly` speaks streamable HTTP MCP: each JSON-RPC message is a POST, and the reply is a JSON body (or an SSE stream, which the bridge also handles). Local MCP clients speak newline delimited JSON-RPC over stdio. The bridge converts between the two.

```
MCP client  <--stdio-->  bridge  <--HTTPS POST-->  capsules.nolandsoftwarellc.com/mcp/readonly
```

## Modules (identical in npm and Python)
- core: `errorResponse`, `expectsReply`, `parseSse`, `parseBody`. Pure.
- bridge: `forward` sends one message and returns reply messages. `runBridge` reads stdin line by line and runs forwards concurrently.
- cli: reads `NOLAND_CAPSULES_URL`, handles `--help`.

## Behavior
- Requests (id plus method) always get an answer. A network failure becomes a JSON-RPC error with code -32000.
- Notifications (no id) get no answer, even on failure. The server replies 202 with no body.
- Invalid JSON on stdin gets a -32700 parse error.
- If the server sends an `Mcp-Session-Id` header, the bridge stores it and sends it on later requests. The read only endpoint is stateless today.
- Stdin close waits for in flight requests, then exits.

## State
Only the optional session id, held in memory.

## Known debt
- No retry or backoff. The client decides whether to retry.
- No server initiated streams (GET). The remote server does not offer them.
