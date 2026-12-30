# FinCatch MCP Examples

Hands-on scripts and prompt recipes you can run right away.

## Run the Zero-Key Demo Quickstart

[`demo_quickstart.py`](demo_quickstart.py) connects to the live unauthenticated endpoint (`https://api.fincatch.io/mcp/demo`), lists the 9 demo tools, fetches `NVDA`'s company brief, and prints its top suppliers with dated source URLs.

If you have `fincatch-mcp` installed in your environment:

```bash
python examples/demo_quickstart.py
```

Or run it ephemerally with `uvx` (no repo install needed):

```bash
uv run --with fincatch-mcp python examples/demo_quickstart.py
```

## Prompt Cookbook

See [`agent_prompts.md`](agent_prompts.md) for copy-paste workflows across both zero-auth `/mcp/demo` (briefs, suppliers, peer comparisons, watchlist catch-ups) and `/mcp/core` (macro shock ripples, US/Asian filing table lookups, and deterministic citation verification).
