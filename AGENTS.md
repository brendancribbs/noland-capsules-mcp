# Agent notes

Read `docs/ARCHITECTURE.md` first.

## Where code goes
- `npm/src/core.mjs` and `python/src/noland_capsules/core.py`: pure helpers, no I/O. Keep both in sync.
- `npm/src/bridge.mjs` and `python/src/noland_capsules/bridge.py`: all network and stdio code.
- `bin` and `cli.py`: argument and env handling only.
- `scripts/`: dev tools. Never imported by the packages.

## Rules
- Zero runtime dependencies in both packages. Standard library only.
- Files stay under 300 lines. Split before adding.
- A change to bridge behavior lands in the npm and Python packages together, with tests in both.
- Write the failing test first. Tests never call the network: inject a fake `fetch` or transport.
- Live checks live in `scripts/e2e_client.py` and the Postman collection only.
- Output to stdout is JSON-RPC only. Logs go to stderr.
- Secrets never go in source. Publishing uses trusted publishing or CI secrets, never committed tokens.
- No hyphens or dashes in prose docs.

## Checks before a PR
`npm test`, `pytest`, `ruff check .`, `mypy src`, then the e2e script.
