<!-- mcp-name: io.fincatch/fincatch -->

<p align="center">
  <img src="assets/icon-light-512.png" alt="FinCatch logo" width="96" />
</p>

<h1 align="center">FinCatch MCP Server</h1>

<p align="center">
  Connect AI agents (Claude, ChatGPT, Codex, Cursor, VS Code, Windsurf) to FinCatch's point-in-time financial event intelligence, supply-chain knowledge graph, and cited US/Asian filing corpus.
</p>

<p align="center">
  <a href="https://glama.ai/mcp/servers/FinCatch/fincatch-mcp">
    <img src="https://glama.ai/mcp/servers/FinCatch/fincatch-mcp/badges/score.svg" alt="FinCatch/fincatch-mcp MCP server on Glama" />
  </a>
  <a href="https://glama.ai/mcp/connectors/io.fincatch.api/fin-catch-mcp-server">
    <img src="https://glama.ai/mcp/connectors/io.fincatch.api/fin-catch-mcp-server/badges/score.svg" alt="FinCatch MCP connector on Glama" />
  </a>
  <a href="https://pypi.org/project/fincatch-mcp/">
    <img src="https://img.shields.io/pypi/v/fincatch-mcp" alt="PyPI version" />
  </a>
  <a href="https://github.com/FinCatch/fincatch-mcp/actions/workflows/ci.yml">
    <img src="https://github.com/FinCatch/fincatch-mcp/actions/workflows/ci.yml/badge.svg" alt="CI status" />
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License" />
  </a>
</p>

- **API Overview & Live Trial:** https://www.fincatch.io/api
- **Documentation & API Keys:** https://console.fincatch.io/docs
- **Pricing & Free Tier:** https://www.fincatch.io/api/pricing
- **Official MCP Registry:** `io.fincatch/fincatch`
- **Machine-Readable Discovery:** https://api.fincatch.io/llms.txt · https://api.fincatch.io/openapi.json · https://api.fincatch.io/tools.json

## Try Online on Glama

Visit our listings on [Glama MCP Servers (`FinCatch/fincatch-mcp`)](https://glama.ai/mcp/servers/FinCatch/fincatch-mcp) and [Glama Connectors (`io.fincatch.api/fin-catch-mcp-server`)](https://glama.ai/mcp/connectors/io.fincatch.api/fin-catch-mcp-server) to try FinCatch before installing:

- **Browse tools & quality score:** inspect the full tool definitions, parameter schemas, and live quality rating.
- **Test online with [MCP Inspector](https://glama.ai/mcp/inspector):** run interactive requests directly in your browser against `https://api.fincatch.io/mcp`.

## Hosted HTTP MCP (Recommended)

No local install required. Connect any MCP client supporting Streamable HTTP + OAuth 2.1 (including RFC 7591 Dynamic Client Registration) or `X-API-Key`:

- **Full toolset (36 tools):** `https://api.fincatch.io/mcp`
- **Curated core toolset (18 evidence, relationship & verification tools):** `https://api.fincatch.io/mcp/core`
- **OAuth discovery:** `https://api.fincatch.io/.well-known/oauth-authorization-server`

Do not send both `Authorization` and `X-API-Key` headers simultaneously. Discovery, resources, prompts, `resolve_company`, `get_usage`, `get_corpus_coverage`, `get_api_health`, and `list_graph_templates` do not consume research quota.

## Local stdio Install (`pip` / `uvx`)

Requires Python 3.12+. Tool discovery and bundled documentation resources (`fincatch://guide`, `fincatch://graph-templates`) work offline. Research calls require outbound HTTPS and a FinCatch API key stored in `FINCATCH_API_KEY` or a mode-`0600` file pointed to by `FINCATCH_API_KEY_FILE`.

```bash
# Install from PyPI
pip install fincatch-mcp

# Or run directly with uvx
uvx fincatch-mcp
uvx --from fincatch-mcp fincatch-mcp-client check
uvx --from fincatch-mcp fincatch-mcp-client --remote --core check
```

Generic MCP client configuration:

```json
{
  "mcpServers": {
    "fincatch": {
      "command": "uvx",
      "args": ["fincatch-mcp"],
      "env": {
        "FINCATCH_API_KEY_FILE": "/absolute/path/to/private/api-key"
      }
    }
  }
}
```

## Diagnostic Client (`fincatch-mcp-client`)

```bash
fincatch-mcp-client check                    # local stdio discovery & validation (0 API calls)
fincatch-mcp-client --remote check           # hosted /mcp discovery + quota-free usage check
fincatch-mcp-client --remote --core check    # hosted /mcp/core (18 tools) discovery + usage check
fincatch-mcp-client --remote --live check    # runs 1 small research query (consumes 1 call)
fincatch-mcp-client call get_api_health      # single tool call
```

## Bundled Agent Skills

This repository includes three ready-to-use Agent Skills under [`skills/`](skills/):

- **[`guidance-tracker`](skills/guidance-tracker/SKILL.md):** Compare management guidance updates against prior disclosures and filing tables while enforcing matching fiscal periods, currency, scale, and accounting basis.
- **[`supply-chain-shock`](skills/supply-chain-shock/SKILL.md):** Trace first- and second-order supply-chain exposure across dated suppliers, customers, and competitors with explicit evidence gaps.
- **[`verify-financial-claims`](skills/verify-financial-claims/SKILL.md):** Verify numeric or factual financial claims against indexed filings and stored FinCatch evidence using deterministic citation checks and neutral phrasing.

## Development & Tests

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[test]'
.venv/bin/pytest -q
```

All tool responses preserve FinCatch's `data` and `meta` envelopes, truncation flags, freshness warnings, and rate-limit headers under `_meta.fincatch`.

## License

[MIT](LICENSE)
