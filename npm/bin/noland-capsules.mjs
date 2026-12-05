#!/usr/bin/env node
import { runBridge } from "../src/bridge.mjs";
import { DEFAULT_URL } from "../src/core.mjs";

if (process.argv.includes("--help") || process.argv.includes("-h")) {
  process.stdout.write(
    "noland-capsules: stdio MCP bridge for Noland Context Capsules\n" +
      "Usage: npx -y noland-capsules\n" +
      "Env: NOLAND_CAPSULES_URL overrides the remote endpoint (default " + DEFAULT_URL + ")\n"
  );
  process.exit(0);
}
await runBridge({ url: process.env.NOLAND_CAPSULES_URL || DEFAULT_URL });
