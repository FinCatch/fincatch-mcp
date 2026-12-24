---
name: guidance-tracker
description: Compare management guidance updates against prior disclosures and filing tables using FinCatch MCP/API, enforcing matching fiscal periods, currency, scale, and accounting basis.
---

# Management Guidance Tracker (FinCatch)

Use this skill to track raised, maintained, lowered, or withdrawn management guidance without conflating incompatible periods or bases.

## Workflow

1. **Resolve the issuer** with `resolve_company`.
2. **Screen guidance catalysts**: call `screen_events(tickers=[TICKER], catalyst_types=["guidance"], days=90, limit=10)`.
3. **Verify event provenance**: call `get_event_evidence(event_id=...)` to inspect original and merged disclosures. Note publication dates and whether statements are `confirmed`, `projected`, or amended.
4. **Pull authoritative filing tables**: call `search_corpus_tables(query=..., tickers=[TICKER])` and `get_corpus_table(document_id=..., table_id=..., version=...)`. Pass the returned `version` on follow-up reads.
5. **Verify exact figures**: call `verify_corpus_citations` on every quoted number and guidance range before presenting a before-vs-after comparison.

## Required Guardrails

- Only compare guidance items when **issuer, metric, fiscal period, currency, scale (millions/billions), and accounting basis (GAAP/non-GAAP)** match. Otherwise state why they are not directly comparable.
- Preserve exact `document_id`, `version`, `citation_id`, `event_id`, and `published_at`.
- Do not extrapolate guidance into buy/sell recommendations or price targets.
- If a prior or updated filing is not indexed in Corpus, state that explicitly—never fill gaps from memory.
