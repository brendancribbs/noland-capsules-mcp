"""Build the Postman Collection v2.1 from the live OpenAPI spec.

Usage: python scripts/build_postman.py [openapi.json path or URL] [output path]
Only read only, free endpoints are included. Ordering, credit and webhook endpoints
are left out on purpose: they start real payments.
"""

import json
import sys
import urllib.request
from pathlib import Path

SPEC_DEFAULT = "https://capsules.nolandsoftwarellc.com/openapi.json"
OUT_DEFAULT = Path(__file__).resolve().parent.parent / "postman" / "noland-context-capsules.postman_collection.json"
FREE_ID = "live-llm-cloud-gpu-pricing-matrix"
SCHEMA = "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"


def load_spec(source: str) -> dict:
    if source.startswith("http"):
        with urllib.request.urlopen(source, timeout=30) as res:  # noqa: S310
            return json.load(res)
    return json.loads(Path(source).read_text())


def script(*lines: str) -> list[dict]:
    return [{"listen": "test", "script": {"type": "text/javascript", "exec": list(lines)}}]


def url(path: str, query: list[tuple[str, str]] | None = None) -> dict:
    raw = "{{baseUrl}}" + path + ("?" + "&".join(f"{k}={v}" for k, v in query) if query else "")
    return {
        "raw": raw,
        "host": ["{{baseUrl}}"],
        "path": [p for p in path.split("/") if p],
        "query": [{"key": k, "value": v} for k, v in (query or [])],
    }


def request(name, method, path, description, tests, query=None, body=None, headers=None):
    req = {"method": method, "header": headers or [], "url": url(path, query), "description": description}
    if body is not None:
        req["header"] = (headers or []) + [{"key": "Content-Type", "value": "application/json"}]
        req["body"] = {"mode": "raw", "raw": json.dumps(body, indent=2), "options": {"raw": {"language": "json"}}}
    return {"name": name, "event": tests, "request": req}


STATUS_OK = 'pm.test("Status is 200", () => pm.response.to.have.status(200));'


def rpc(name, rpc_id, method, params, description, extra_tests):
    body = {"jsonrpc": "2.0", "id": rpc_id, "method": method}
    if params is not None:
        body["params"] = params
    headers = [{"key": "Accept", "value": "application/json, text/event-stream"}]
    tests = script(STATUS_OK, "const body = pm.response.json();", *extra_tests)
    return request(name, "POST", "/mcp/readonly", description, tests, body=body, headers=headers)


def build(spec: dict) -> dict:
    ops = {(m, p): o for p, item in spec["paths"].items() for m, o in item.items()}
    desc = lambda method, path: ops[(method, path)].get("description") or ops[(method, path)]["responses"]["200"]["description"]  # noqa: E731
    info = spec["info"]

    rest = [
        request("Health", "GET", "/health", desc("get", "/health"),
                script(STATUS_OK, 'pm.test("ok is true", () => pm.expect(pm.response.json().ok).to.eql(true));')),
        request("Search capsules", "GET", "/v1/search", desc("get", "/v1/search"),
                script(STATUS_OK, "const body = pm.response.json();",
                       'pm.test("Has results", () => pm.expect(body.results).to.be.an("array").that.is.not.empty);',
                       'pm.test("Free flagship is listed", () => pm.expect(body.results.map(r => r.id)).to.include(pm.collectionVariables.get("freeCapsuleId")));'),
                query=[("q", "gpu")]),
        request("Search capsules by tag", "GET", "/v1/search", "Filter by tag. The tag sample returns the free capsules.",
                script(STATUS_OK, 'pm.test("Only free samples", () => pm.response.json().results.forEach(r => pm.expect(r.price_cents).to.eql(0)));'),
                query=[("tag", "sample")]),
        request("Get capsule (free)", "GET", "/v1/capsules/{{freeCapsuleId}}", desc("get", "/v1/capsules/{id}"),
                script(STATUS_OK, "const body = pm.response.json();",
                       'pm.test("Has checksum and manifest", () => { pm.expect(body.checksum).to.match(/^[a-f0-9]{64}$/); pm.expect(body.manifest).to.be.an("object"); });',
                       'pm.test("Is a free sample", () => pm.expect(body.price_cents).to.eql(0));',
                       'pm.collectionVariables.set("freeChecksum", body.checksum);')),
        request("Download free sample (zip)", "GET", "/v1/capsules/{{freeCapsuleId}}/sample", desc("get", "/v1/capsules/{id}/sample"),
                script(STATUS_OK,
                       'pm.test("Returns a zip", () => pm.expect(pm.response.headers.get("Content-Type")).to.include("zip"));',
                       'pm.test("Has X-Capsule-Sha256", () => pm.expect(pm.response.headers.get("X-Capsule-Sha256")).to.match(/^[a-f0-9]{64}$/));')),
        request("Check rows (free capsule)", "POST", "/v1/capsules/{{freeCapsuleId}}/check", desc("post", "/v1/capsules/{id}/check"),
                script(STATUS_OK, "const body = pm.response.json();",
                       'pm.test("Has counts and results", () => { pm.expect(body.counts).to.be.an("object"); pm.expect(body.results).to.be.an("array"); });'),
                body={"row_ids": ["GP00001", "ML00001"], "max_age_days": 30}),
    ]
    mcp = [
        rpc("Initialize", 1, "initialize",
            {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "postman", "version": "1.0"}},
            "Start an MCP session with the read only server.",
            ['pm.test("Server name", () => pm.expect(body.result.serverInfo.name).to.eql("noland-context-capsules"));']),
        rpc("List tools", 2, "tools/list", None, "Lists search_capsules, preview_capsule and download_free_sample.",
            ['pm.test("Has search tool", () => pm.expect(body.result.tools.map(t => t.name)).to.include("search_capsules"));']),
        rpc("Call search_capsules", 3, "tools/call", {"name": "search_capsules", "arguments": {"query": "gpu"}},
            "Search the catalog through MCP.",
            ['pm.test("Tool returned content", () => pm.expect(body.result.content[0].type).to.eql("text"));']),
        rpc("Call preview_capsule", 4, "tools/call", {"name": "preview_capsule", "arguments": {"id": "{{freeCapsuleId}}"}},
            "Preview a free capsule: schema, provenance, verification.",
            ['pm.test("Preview names the capsule", () => pm.expect(body.result.content[0].text).to.include(pm.collectionVariables.get("freeCapsuleId")));']),
    ]
    discovery = [
        request("MCP discovery", "GET", "/.well-known/mcp.json", "Machine readable description of the MCP endpoints.",
                script(STATUS_OK, 'pm.test("Has streamable_http url", () => pm.expect(pm.response.json().streamable_http.url).to.include("/mcp"));')),
        request("OpenAPI spec", "GET", "/openapi.json", "The OpenAPI 3 document this collection was generated from.",
                script(STATUS_OK, 'pm.test("Is OpenAPI 3", () => pm.expect(pm.response.json().openapi).to.match(/^3\\./));')),
    ]
    description = (
        "Search, preview and download free samples of Noland Context Capsules: dated, checksummed reference "
        "datasets for AI agents and developers. Every request here is read only and free, and needs no API key. "
        "Capsule data is reference data, not legal, tax, or compliance advice.\n\n"
        "Orders, prepaid credits and Stripe webhooks are in the OpenAPI spec but are not in this collection, "
        "because they start real payments.\n\n"
        f"Generated from {SPEC_DEFAULT} (API version {info['version']}). "
        "Source: https://github.com/brendancribbs/noland-capsules-mcp. Store: https://capsules.nolandsoftwarellc.com"
    )
    return {
        "info": {"name": info["title"], "description": description, "schema": SCHEMA},
        "item": [
            {"name": "REST API", "item": rest},
            {"name": "MCP read only (JSON-RPC)", "item": mcp},
            {"name": "Discovery", "item": discovery},
        ],
        "variable": [
            {"key": "baseUrl", "value": "https://capsules.nolandsoftwarellc.com", "type": "string"},
            {"key": "freeCapsuleId", "value": FREE_ID, "type": "string"},
            {"key": "freeChecksum", "value": "", "type": "string"},
        ],
    }


if __name__ == "__main__":
    spec = load_spec(sys.argv[1] if len(sys.argv) > 1 else SPEC_DEFAULT)
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT_DEFAULT
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(build(spec), indent=2) + "\n")
    print("wrote", out)
