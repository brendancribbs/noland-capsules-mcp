import { createInterface } from "node:readline";
import { DEFAULT_URL, errorResponse, expectsReply, parseBody } from "./core.mjs";

/** Forward one JSON-RPC message to the remote server. Returns the reply messages. */
export async function forward(message, state, fetchImpl = fetch) {
  const headers = {
    "content-type": "application/json",
    accept: "application/json, text/event-stream",
    "user-agent": "noland-capsules-bridge/1.0",
  };
  if (state.sessionId) headers["mcp-session-id"] = state.sessionId;
  try {
    const res = await fetchImpl(state.url, { method: "POST", headers, body: JSON.stringify(message) });
    const session = res.headers.get("mcp-session-id");
    if (session) state.sessionId = session;
    const text = await res.text();
    if (!res.ok && !text.trim().startsWith("{")) throw new Error(`HTTP ${res.status}`);
    return parseBody(res.headers.get("content-type") ?? "", text);
  } catch (err) {
    if (!expectsReply(message)) return [];
    return [errorResponse(message.id, `Remote server unreachable: ${err.message}`)];
  }
}

/** Read newline delimited JSON-RPC from input, write replies to output. */
export function runBridge({ input = process.stdin, output = process.stdout, url = DEFAULT_URL, fetchImpl = fetch } = {}) {
  const state = { url, sessionId: null };
  const pending = new Set();
  const rl = createInterface({ input });
  const write = (msg) => output.write(`${JSON.stringify(msg)}\n`);

  rl.on("line", (line) => {
    if (!line.trim()) return;
    let message;
    try {
      message = JSON.parse(line);
    } catch {
      write(errorResponse(null, "Parse error", -32700));
      return;
    }
    const job = forward(message, state, fetchImpl).then((replies) => replies.forEach(write));
    pending.add(job);
    job.finally(() => pending.delete(job));
  });
  return new Promise((resolve) => rl.on("close", () => Promise.all(pending).then(resolve)));
}
