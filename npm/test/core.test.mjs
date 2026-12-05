import test from "node:test";
import assert from "node:assert/strict";
import { errorResponse, expectsReply, parseBody, parseSse } from "../src/core.mjs";

test("expectsReply is true only for requests with id and method", () => {
  assert.equal(expectsReply({ jsonrpc: "2.0", id: 1, method: "ping" }), true);
  assert.equal(expectsReply({ jsonrpc: "2.0", method: "notifications/initialized" }), false);
  assert.equal(expectsReply(null), false);
});

test("errorResponse builds a JSON-RPC error", () => {
  assert.deepEqual(errorResponse(7, "boom"), { jsonrpc: "2.0", id: 7, error: { code: -32000, message: "boom" } });
});

test("parseSse reads data events", () => {
  const body = 'event: message\ndata: {"id":1}\n\ndata: {"id":2}\n\n';
  assert.deepEqual(parseSse(body), [{ id: 1 }, { id: 2 }]);
});

test("parseBody handles json, sse, empty and batches", () => {
  assert.deepEqual(parseBody("application/json", '{"id":1}'), [{ id: 1 }]);
  assert.deepEqual(parseBody("text/event-stream", 'data: {"id":3}\n\n'), [{ id: 3 }]);
  assert.deepEqual(parseBody("application/json", ""), []);
  assert.deepEqual(parseBody("application/json", '[{"id":1},{"id":2}]'), [{ id: 1 }, { id: 2 }]);
});
