import test from "node:test";
import assert from "node:assert/strict";
import { PassThrough } from "node:stream";
import { forward, runBridge } from "../src/bridge.mjs";

const jsonResponse = (body, status = 200, headers = {}) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json", ...headers } });

test("forward returns remote reply and remembers session id", async () => {
  const state = { url: "http://x", sessionId: null };
  const fake = async () => jsonResponse({ jsonrpc: "2.0", id: 1, result: {} }, 200, { "mcp-session-id": "abc" });
  const out = await forward({ jsonrpc: "2.0", id: 1, method: "ping" }, state, fake);
  assert.deepEqual(out, [{ jsonrpc: "2.0", id: 1, result: {} }]);
  assert.equal(state.sessionId, "abc");
});

test("forward turns a network failure into a JSON-RPC error for requests only", async () => {
  const state = { url: "http://x", sessionId: null };
  const fake = async () => {
    throw new Error("offline");
  };
  const [reply] = await forward({ jsonrpc: "2.0", id: 5, method: "ping" }, state, fake);
  assert.equal(reply.id, 5);
  assert.match(reply.error.message, /offline/);
  assert.deepEqual(await forward({ jsonrpc: "2.0", method: "notifications/initialized" }, state, fake), []);
});

test("runBridge pipes lines through and reports parse errors", async () => {
  const input = new PassThrough();
  const output = new PassThrough();
  const fake = async (_url, init) => jsonResponse({ jsonrpc: "2.0", id: JSON.parse(init.body).id, result: "ok" });
  const done = runBridge({ input, output, url: "http://x", fetchImpl: fake });
  input.write('{"jsonrpc":"2.0","id":9,"method":"ping"}\nnot json\n');
  input.end();
  await done;
  output.end();
  const lines = (await output.toArray()).join("").trim().split("\n").map((l) => JSON.parse(l));
  assert.ok(lines.some((m) => m.id === 9 && m.result === "ok"));
  assert.ok(lines.some((m) => m.error?.code === -32700));
});
