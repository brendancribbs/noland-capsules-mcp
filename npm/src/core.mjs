// Pure helpers for the bridge. No I/O here, so they are easy to unit test.

export const DEFAULT_URL = "https://capsules.nolandsoftwarellc.com/mcp/readonly";

/** Build a JSON-RPC error response for a request id. */
export function errorResponse(id, message, code = -32000) {
  return { jsonrpc: "2.0", id, error: { code, message } };
}

/** True when a JSON-RPC message expects a reply (it has an id). */
export function expectsReply(message) {
  return message !== null && typeof message === "object" && "id" in message && "method" in message;
}

/** Extract JSON-RPC messages from an SSE body (data: lines, blank line separated). */
export function parseSse(text) {
  const messages = [];
  for (const block of text.split(/\r?\n\r?\n/)) {
    const data = block
      .split(/\r?\n/)
      .filter((line) => line.startsWith("data:"))
      .map((line) => line.slice(5).replace(/^ /, ""))
      .join("\n");
    if (data.trim()) messages.push(JSON.parse(data));
  }
  return messages;
}

/** Turn an HTTP response body into a list of JSON-RPC messages. */
export function parseBody(contentType, text) {
  if (!text.trim()) return [];
  const parsed = contentType.includes("text/event-stream") ? parseSse(text) : JSON.parse(text);
  return Array.isArray(parsed) ? parsed : [parsed];
}
