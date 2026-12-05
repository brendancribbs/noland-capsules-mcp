# Noland Context Capsules MCP bridge

Zero config stdio MCP bridge for [Noland Context Capsules](https://capsules.nolandsoftwarellc.com): dated, checksummed reference datasets (CSV, JSON, Markdown) for AI agents and developers. Use it when your MCP client prefers a local command over a remote HTTP URL, or when you sit behind a firewall that likes `npx` and `uvx`.

The bridge has no dependencies and no API key. It reads JSON-RPC from stdin, forwards each message to the hosted read only server at `https://capsules.nolandsoftwarellc.com/mcp/readonly`, and writes the replies to stdout.

## Run it

```bash
npx -y noland-capsules
uvx noland-capsules
```

Client config (Claude Desktop, Cursor, Cline, Gemini CLI and others use this shape):

```json
{
  "mcpServers": {
    "noland-capsules": { "command": "npx", "args": ["-y", "noland-capsules"] }
  }
}
```

For `uvx`, use `"command": "uvx", "args": ["noland-capsules"]`.

Set `NOLAND_CAPSULES_URL` to use another endpoint, for example the full `/mcp` server.

## Tools

| Tool | What it does |
| --- | --- |
| `search_capsules` | Search the catalog by text or tag |
| `preview_capsule` | Schema, provenance, verification status and price for one capsule |
| `download_free_sample` | Download URL for a free capsule |

Free capsules: `live-llm-cloud-gpu-pricing-matrix`, `browser-support-decisions`, `web-platform-baseline`.

## Repository layout

| Path | Contents |
| --- | --- |
| `npm/` | Node package `noland-capsules` (Node 18 or newer) |
| `python/` | Python package `noland-capsules` (Python 3.9 or newer) |
| `postman/` | Postman Collection v2.1 for the REST API and the MCP endpoint |
| `scripts/` | `e2e_client.py` (real MCP client check) and `build_postman.py` |
| `docs/ARCHITECTURE.md` | How the bridge works |

## Develop and test

```bash
cd npm && npm test
cd python && pip install -e . pytest ruff mypy && pytest && ruff check . && mypy src
pip install mcp && python scripts/e2e_client.py npx -y --package=./npm noland-capsules
newman run postman/noland-context-capsules.postman_collection.json
```

## Postman

Import `postman/noland-context-capsules.postman_collection.json`. Every request is read only and free. Regenerate it with `python scripts/build_postman.py`.

## License

The bridge code is MIT licensed (see `LICENSE`). Capsule data is sold separately under the store terms at https://capsules.nolandsoftwarellc.com/terms. Capsules are dated reference data, not legal, tax, or compliance advice.
