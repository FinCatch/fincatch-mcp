<!-- mcp-name: io.fincatch/fincatch -->

<p align="center">
  <img src="assets/icon-light-512.png" alt="FinCatch logo" width="96" />
</p>

<h1 align="center">FinCatch MCP Server</h1>

<p align="center">
  Connect AI agents (Claude, ChatGPT, Codex, Cursor, VS Code, Windsurf) to FinCatch's point-in-time financial event intelligence, cross-border supply-chain knowledge graph, and cited US/Asian filing corpus.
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

## Why FinCatch

- **Zero-key live demo:** Connect directly to `https://api.fincatch.io/mcp/demo` in 10 seconds—no signup, no local ingestion, no API key required.
- **US + Asian filing corpus with deterministic citation checks:** Search pre-indexed regulatory filings and tables, then verify exact quotes and cell values (`verify_corpus_citations`, `resolve_corpus_citation`).
- **Cross-border supply-chain knowledge graph:** Trace dated suppliers, customers, competitors, and second-order macro shocks (`analyze_scenario_impact`, `get_company_relationships`)—for example, `NVDA` → `TSM`, `000660` (SK hynix), `MU`.
- **Single-call composite briefs & point-in-time replay:** Use `get_company_brief`, `compare_companies`, `get_watchlist_brief`, and `get_theme_radar` with `as_of` replay and preserved `meta` freshness/truncation warnings to save context tokens.

## Try in 10 Seconds — No API Key Required (`/mcp/demo`)

The hosted demo endpoint (`https://api.fincatch.io/mcp/demo`) is live with **no authentication** and exposes **9 read-only tools** across **25 flagship tickers** (7-day lag, IP rate-limited).

**Claude Code:**

```bash
claude mcp add --transport http fincatch-demo https://api.fincatch.io/mcp/demo
```

**Cursor / VS Code / Windsurf / Generic HTTP MCP JSON:**

```json
{
  "mcpServers": {
    "fincatch-demo": {
      "url": "https://api.fincatch.io/mcp/demo"
    }
  }
}
```

**Diagnostic CLI (`uvx`):**

```bash
uvx --from fincatch-mcp fincatch-mcp-client --demo check --live
```

> **Demo universe (25 tickers):** `AAPL, AMD, AMZN, ASML, AVGO, BRK.B, CAT, COST, CVX, GOOGL, JNJ, JPM, LLY, MA, META, MSFT, NFLX, NVDA, ORCL, TSLA, TSM, UNH, V, WMT, XOM`.
>
> Ready for full coverage? Get a **free API key** at [console.fincatch.io](https://console.fincatch.io) for **1,500+ US & Asian tickers**, real-time data, the cited filing corpus, and a **500-call/day 7-day evaluation burst**.

## What You Can Ask Your Agent

Try these prompts once connected (see [`examples/agent_prompts.md`](examples/agent_prompts.md) for the full cookbook):

1. **Company brief (`/mcp/demo`):** *"Give me a pre-earnings brief on NVDA: key bullish/bearish forces, upcoming catalysts, top risks, and dated sources."*
2. **Cross-border supplier map (`/mcp/demo`):** *"Who are NVDA's top semiconductor and memory suppliers, with observation counts, contexts, and dated evidence?"*
3. **Macro shock ripple (`/mcp/core`):** *"Trace first- and second-order winners, losers, and supply-chain ripples from US export controls on HBM memory."*
4. **Filing claim verification (`/mcp/core`):** *"Check whether TSMC's latest capex guidance matches its indexed filing table and cite the exact document and cell IDs."*

<details>
<summary>Sample live output from <code>/mcp/demo</code> — <code>get_company_relationships(ticker="NVDA", role="supplier", limit=3, evidence_limit=1)</code></summary>

```json
{
  "data": {
    "ticker": "NVDA",
    "name": "NVIDIA Corporation",
    "relationships": [
      {
        "ticker": "TSM",
        "name": "Taiwan Semiconductor Manufacturing Company",
        "kind": "public",
        "role": "supplier",
        "relationship_count": 961,
        "evidence_count": 961,
        "first_seen": "2026-01-01",
        "last_seen": "2026-12-23",
        "evidence": [
          {
            "event_id": "kagaold4ud3pfja3-0",
            "resolution": "event",
            "summary": "TSMC reported third-quarter 2026 revenue of $46.72 billion, up 41.2% year over year in U.S. dollars; advanced technologies, including 7-nanometer and more advanced processes, accounted for 79% of wafer revenue.",
            "published_at": "2026-12-23T00:03:39+00:00",
            "source_url": "https://finance.yahoo.com/markets/stocks/articles/tsmc-stock-market-dominance-getting-000339958.html",
            "context": "chips"
          }
        ],
        "evidence_has_more": true,
        "truncated": true
      },
      {
        "ticker": "000660",
        "name": "SK hynix",
        "kind": "public",
        "role": "supplier",
        "relationship_count": 539,
        "evidence_count": 539,
        "first_seen": "2026-01-06",
        "last_seen": "2026-12-17",
        "evidence": [
          {
            "reference_id": "c65riiwytqnkwgi2",
            "resolution": "document",
            "published_at": "2026-12-17T05:51:58+00:00",
            "source_url": "https://finance.yahoo.com/technology/articles/nvidia-chip-deal-beneficiaries-tsmc-055158994.html",
            "context": "High-bandwidth memory (HBM)"
          }
        ],
        "evidence_has_more": true,
        "truncated": true
      },
      {
        "ticker": "MU",
        "name": "Micron Technology, Inc.",
        "kind": "public",
        "role": "supplier",
        "relationship_count": 538,
        "evidence_count": 538,
        "first_seen": "2026-01-02",
        "last_seen": "2026-12-18",
        "evidence": [
          {
            "reference_id": "abyzyhrlyoqil6xg",
            "resolution": "document",
            "published_at": "2026-12-18T01:35:08+00:00",
            "source_url": "https://finance.yahoo.com/markets/stocks/articles/top-5-debt-free-stocks-013508325.html",
            "context": "High-bandwidth memory; Micron is one of three memory makers capable of supplying it to NVIDIA at volume."
          }
        ],
        "evidence_has_more": true,
        "truncated": true
      }
    ]
  },
  "meta": {
    "source": "graph",
    "coverage": "stored_relationship_observations",
    "as_of": "2026-12-23T08:58:44Z",
    "row_count": 3,
    "limit": 3,
    "offset": 0,
    "has_more": true,
    "next_offset": 3,
    "evidence": {
      "status": "available",
      "attempted": 3,
      "resolved_events": 1,
      "resolved_documents": 2,
      "unresolved": 0
    },
    "truncated": true
  }
}
```

</details>

## Endpoints & Toolset Summary

| Endpoint | Tools | Auth | Best for |
| --- | ---: | --- | --- |
| `https://api.fincatch.io/mcp/demo` | 9 | None (IP rate-limited) | Instant trial on 25 flagship tickers (7-day lag) |
| `https://api.fincatch.io/mcp/core` | 18 | OAuth 2.1 or `X-API-Key` | **Recommended** — smaller context window, full cited research & verification |
| `https://api.fincatch.io/mcp` | 36 | OAuth 2.1 or `X-API-Key` | Complete API surface including signals, filings, transcripts, and graph templates |

### All 36 Tools by Category

| Category | Count | Tools |
| --- | ---: | --- |
| **Composite Briefs & Scenarios** | 5 | `get_company_brief`, `compare_companies`, `get_watchlist_brief`, `get_theme_radar`, `analyze_scenario_impact` |
| **Supply-Chain & Knowledge Graph** | 4 | `get_company_relationships`, `get_company_exposures`, `list_graph_templates` (public), `run_graph_template` |
| **Cited US & Asian Filing Corpus** | 10 | `get_corpus_coverage` (free), `search_corpus`, `search_corpus_documents`, `get_corpus_document`, `get_corpus_outline`, `read_corpus_document`, `search_corpus_tables`, `get_corpus_table`, `resolve_corpus_citation`, `verify_corpus_citations` |
| **Events, Filings, Transcripts & Claims** | 11 | `get_company`, `screen_events`, `search_events`, `list_events`, `get_event`, `get_event_evidence`, `get_event_chain`, `get_operating_updates`, `get_company_filings`, `get_company_transcripts`, `validate_claim` |
| **Signals & Utilities** | 6 | `screen_signals`*, `get_company_signals`*, `get_company_pairs`*, `resolve_company` (free), `get_usage` (free), `get_api_health` (public) |

*\*Signal tables are currently paused in production and return `503 signals_unavailable` until activated.*

## Full Production Setup

### Hosted Streamable HTTP (Recommended)

No local install required. Connect any MCP client supporting Streamable HTTP + OAuth 2.1 (including RFC 7591 Dynamic Client Registration) or `X-API-Key`:

- **Curated core toolset (18 tools):** `https://api.fincatch.io/mcp/core`
- **Full toolset (36 tools):** `https://api.fincatch.io/mcp`
- **OAuth discovery:** `https://api.fincatch.io/.well-known/oauth-authorization-server`

```bash
# Claude Code with hosted core endpoint
claude mcp add --transport http fincatch https://api.fincatch.io/mcp/core
```

Do not send both `Authorization` and `X-API-Key` headers simultaneously. Discovery, resources, prompts, `resolve_company`, `get_usage`, `get_corpus_coverage`, `get_api_health`, and `list_graph_templates` do not consume research quota.

### Local `stdio` Install (`pip` / `uvx`)

Requires Python 3.12+. Tool discovery and bundled documentation resources (`fincatch://guide`, `fincatch://graph-templates`) work offline. Research calls require outbound HTTPS and a FinCatch API key stored in `FINCATCH_API_KEY` or a mode-`0600` file pointed to by `FINCATCH_API_KEY_FILE`.

```bash
# Install from PyPI
pip install fincatch-mcp

# Or run directly with uvx
uvx fincatch-mcp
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

### Diagnostic Client (`fincatch-mcp-client`)

```bash
fincatch-mcp-client --demo check --live    # unauthenticated /mcp/demo discovery + 3 live smoke checks
fincatch-mcp-client --demo call get_company_brief --args '{"ticker":"NVDA"}'
fincatch-mcp-client check                    # local stdio discovery & validation (0 API calls)
fincatch-mcp-client --remote --core check    # hosted /mcp/core (18 tools) discovery + quota-free usage check
fincatch-mcp-client --remote --live check    # runs 1 small research query (consumes 1 call)
fincatch-mcp-client call get_api_health      # single tool call
```

## Bundled Agent Skills

This repository includes three ready-to-use Agent Skills under [`skills/`](skills/) that can be loaded directly into skill-compatible agents (for example, copying a skill directory into `~/.claude/skills/` or referencing its `SKILL.md`):

- **[`guidance-tracker`](skills/guidance-tracker/SKILL.md):** Compare management guidance updates against prior disclosures and filing tables while enforcing matching fiscal periods, currency, scale, and accounting basis.
- **[`supply-chain-shock`](skills/supply-chain-shock/SKILL.md):** Trace first- and second-order supply-chain exposure across dated suppliers, customers, and competitors with explicit evidence gaps.
- **[`verify-financial-claims`](skills/verify-financial-claims/SKILL.md):** Verify numeric or factual financial claims against indexed filings and stored FinCatch evidence using deterministic citation checks and neutral phrasing.

## Examples & Changelog

- **[`examples/README.md`](examples/README.md):** How to run the zero-key quickstart and explore workflows.
- **[`examples/demo_quickstart.py`](examples/demo_quickstart.py):** Standalone async Python script querying `/mcp/demo` for `NVDA`'s brief and suppliers with no API key.
- **[`examples/agent_prompts.md`](examples/agent_prompts.md):** Copy-paste prompt cookbook covering demo and full-core research workflows.
- **[`CHANGELOG.md`](CHANGELOG.md):** Release history and notable changes.

## Try Online on Glama

Browse tool definitions, live quality scores, and test interactively in your browser via [MCP Inspector](https://glama.ai/mcp/inspector) against `https://api.fincatch.io/mcp`:

- [Glama MCP Servers (`FinCatch/fincatch-mcp`)](https://glama.ai/mcp/servers/FinCatch/fincatch-mcp)
- [Glama Connectors (`io.fincatch.api/fin-catch-mcp-server`)](https://glama.ai/mcp/connectors/io.fincatch.api/fin-catch-mcp-server)

## Links & Discovery

- **API Overview & Live Trial:** https://www.fincatch.io/api
- **Documentation & Free API Keys:** https://console.fincatch.io/docs
- **Pricing & Free Tier:** https://www.fincatch.io/api/pricing
- **Official MCP Registry:** `io.fincatch/fincatch`
- **Machine-Readable Discovery:** https://api.fincatch.io/llms.txt · https://api.fincatch.io/openapi.json · https://api.fincatch.io/tools.json

## Development & Tests

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[test]'
.venv/bin/pytest -q
```

All tool responses preserve FinCatch's `data` and `meta` envelopes, truncation flags, freshness warnings, and rate-limit headers under `_meta.fincatch`.

## License

[MIT](LICENSE)
