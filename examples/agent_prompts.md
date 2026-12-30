# FinCatch Agent Prompt Cookbook

Copy and paste these prompts into Claude Code, Cursor, VS Code, Windsurf, or any MCP-connected agent.

## Works immediately on zero-auth `/mcp/demo`

Connect to `https://api.fincatch.io/mcp/demo` (no API key required; 25 flagship tickers, 7-day lag).

### 1. Pre-Earnings Company Brief & Cross-Border Suppliers

> Give me a pre-earnings brief on `NVDA`:
> 1. Call `get_company_brief(ticker="NVDA")` to summarize top bullish and bearish forces, upcoming catalysts, and key risks.
> 2. Call `get_company_relationships(ticker="NVDA", role="supplier", limit=5, evidence_limit=1)` to map major semiconductor and memory suppliers.
> 3. Cite exact `published_at` timestamps and `source_url` links, and disclose any `truncated` flags or coverage gaps.

### 2. Side-by-Side Peer Comparison

> Compare `NVDA`, `AMD`, and `AVGO` using `compare_companies(tickers="NVDA,AMD,AVGO")`.
> Highlight differences in bullish/bearish forces, transcript tone, and shared suppliers or competitors. Cite dates and preserve any `meta` warnings.

### 3. Watchlist Catch-Up

> Run `get_watchlist_brief` for `AAPL, MSFT, TSM, ASML, NVDA`.
> Group material developments by ticker, list quiet holdings separately (`nothing_material`), and include source dates for every cited force.

---

## Requires free API key (`/mcp/core` or `/mcp`)

Get a free key at [console.fincatch.io](https://console.fincatch.io) (1,500+ US & Asian tickers, real-time data, cited filing corpus, 500-call/day 7-day evaluation burst).

### 4. Macro Shock & Second-Order Supply-Chain Ripples

> Use `analyze_scenario_impact` to assess: *"US export controls on high-bandwidth memory (HBM)"*.
> Rank direct winners, losers, mixed exposures, and second-order supply-chain ripples. Call `get_event_evidence` on the top catalysts, separate `confirmed` from `projected`/`rumored` items, and note that structural graph edges reflect latest stored state.

### 5. US & Asian Filing Table & Claim Verification

> Check whether `TSM`'s latest capex guidance matches its indexed regulatory filing:
> 1. Check filing availability: on full `/mcp`, call `get_corpus_coverage(ticker="TSM")` (quota-free); on `/mcp/core`, call `get_company_brief(ticker="TSM")` (which includes `corpus_coverage`) or proceed directly to `search_corpus_tables`.
> 2. Search with `search_corpus_tables` and open the matching table with `get_corpus_table`, preserving `version`, period, currency, and scale.
> 3. Call `verify_corpus_citations` on every quoted figure and report exact `document_id` and `citation_id` references using neutral phrasing (*"Supported by indexed filing..."* or *"Not supported in indexed filings as of..."*).
