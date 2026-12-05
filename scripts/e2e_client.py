"""End to end check with the official MCP Python SDK client over stdio.

Usage: python scripts/e2e_client.py <command> [args...]
Example: python scripts/e2e_client.py npx -y noland-capsules
Needs: pip install mcp
"""

import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

FREE_ID = "live-llm-cloud-gpu-pricing-matrix"


def text_of(result) -> dict:
    return json.loads(result.content[0].text)


async def main(command: str, args: list[str]) -> None:
    params = StdioServerParameters(command=command, args=args)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            info = init.server_info
            print("server:", info.name, info.version)

            tools = {t.name for t in (await session.list_tools()).tools}
            assert {"search_capsules", "preview_capsule", "download_free_sample"} <= tools, tools
            print("tools:", sorted(tools))

            found = text_of(await session.call_tool("search_capsules", {"query": "gpu"}))
            assert any(c["id"] == FREE_ID for c in found["capsules"]), found
            print("search ok:", found["count"], "result(s)")

            preview = text_of(await session.call_tool("preview_capsule", {"id": FREE_ID}))
            assert preview.get("id", FREE_ID) == FREE_ID or FREE_ID in json.dumps(preview)
            print("preview ok, keys:", sorted(preview)[:8])

            sample = await session.call_tool("download_free_sample", {"id": FREE_ID})
            assert not sample.is_error, sample
            print("download_free_sample ok")
    print("E2E PASS")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2:]))
