---
name: verify-financial-claims
description: Verify numeric or factual financial claims against indexed filings and stored FinCatch evidence using deterministic citation checks and model-assisted comparison, using neutral legal-safe phrasing.
---

# Financial Claim Verification (FinCatch)

Use this skill whenever checking a financial claim, earnings quote, supply-chain assertion, or social-media statistic.

## Workflow

1. **Check availability** with `get_api_health` (quota-free) and — on full `/mcp` — `get_corpus_coverage(ticker=...)` (quota-free) before concluding data is absent. On `/mcp/core`, check `corpus_coverage` via `get_company_brief(ticker=...)` or proceed directly to `search_corpus` / `search_corpus_tables`.
2. **Search authoritative filings first**:
   - Text assertions: `search_corpus(query=..., tickers=[...])`
   - Numeric/table assertions: `search_corpus_tables(query=..., tickers=[...])` + `get_corpus_table`
3. **Verify exact quotes and numbers**: call `verify_corpus_citations` (up to 25 items per batch) and `resolve_corpus_citation` on cited passages. Pass exact returned `citation_id` and `version`.
4. **Check broader event & relationship context**: call `validate_claim(claim=..., tickers=[...], days=365)` (model-assisted comparison; allow up to 85 seconds; consumes 1 quota call and counts toward the account daily claims cap).

## Required Guardrails

- **Neutral phrasing:** Use *"Supported by indexed filing..."*, *"Conflicting evidence found in..."*, or *"Not supported in indexed filings/events as of [timestamp]"* — **never** label a claim outright *"False"* based solely on missing coverage.
- Remember: `verify_corpus_citations` confirms exact text/numeric presence, not semantic interpretation; `validate_claim` compares stored summaries/graph edges, not a universal truth guarantee or live web search.
- Preserve period mismatches, stale-version errors, `truncated` flags, and `meta.warnings`.
