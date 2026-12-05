"""Command line entry point: `noland-capsules` or `uvx noland-capsules`."""

from __future__ import annotations

import os
import sys

from .bridge import run_bridge
from .core import DEFAULT_URL


def main() -> None:
    if "--help" in sys.argv or "-h" in sys.argv:
        print(
            "noland-capsules: stdio MCP bridge for Noland Context Capsules\n"
            "Usage: uvx noland-capsules\n"
            f"Env: NOLAND_CAPSULES_URL overrides the remote endpoint (default {DEFAULT_URL})"
        )
        return
    run_bridge(url=os.environ.get("NOLAND_CAPSULES_URL") or DEFAULT_URL)


if __name__ == "__main__":
    main()
