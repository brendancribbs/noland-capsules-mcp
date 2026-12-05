# noland-capsules (npm)

Run it with `npx -y noland-capsules`.

Noland Context Capsules sells dated, checksummed reference datasets (CSV, JSON, Markdown) for AI agents and developers. This bridge lets any MCP client that prefers a local command talk to the hosted read only server at https://capsules.nolandsoftwarellc.com/mcp/readonly. It has no dependencies, needs no API key, and only forwards messages.

## Tools you get

| Tool | What it does |
| --- | --- |
| `search_capsules` | Search the catalog by text or tag |
| `preview_capsule` | Schema, provenance, verification status, and price for one capsule |
| `download_free_sample` | Returns the download URL for a free capsule |

Free capsules include `live-llm-cloud-gpu-pricing-matrix`, `browser-support-decisions`, and `web-platform-baseline`.

## MCP client config

```json
{
  "mcpServers": {
    "noland-capsules": {
      "command": "npx",
      "args": ["-y", "noland-capsules"]
    }
  }
}
```

Set `NOLAND_CAPSULES_URL` to point at a different endpoint, for example the full `/mcp` server.

## Links

Store: https://capsules.nolandsoftwarellc.com
REST spec: https://capsules.nolandsoftwarellc.com/openapi.json
Source and Postman collection: https://github.com/brendancribbs/noland-capsules-mcp

MIT licensed. The capsule data is sold separately under the store terms. Capsules are dated reference data, not legal, tax, or compliance advice.
