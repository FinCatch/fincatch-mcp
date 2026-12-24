---
name: supply-chain-shock
description: Trace how a company catalyst, macro shock, or policy change propagates across dated suppliers, customers, and competitors using FinCatch MCP/API with explicit evidence gaps.
---

# Supply-Chain Shock Analysis (FinCatch)

Use this skill when assessing first- and second-order supply-chain exposure for a company or macro shock.

## Workflow

1. **Resolve exact identity** with `resolve_company(name=... or ticker=...)`. Preserve exchange/share-class qualifiers and stop to clarify `ambiguous` or `conflict` results.
2. **Pull direct exposure and shock context**:
   - For a named theme/shock: call `analyze_scenario_impact(query=..., days=30, limit=10)`.
   - For a specific company: call `get_company_relationships(ticker=..., role="supplier" | "customer", limit=10, evidence_limit=3)`.
3. **Check supporting evidence** with `get_event_evidence(event_id=...)` on every material catalyst you cite. Verify `published_at`, `certainty` (`confirmed` vs `projected`/`rumored`), and role direction (outgoing `SUPPLIES` = customer; incoming = supplier).
4. **Cross-check filings** where relevant with `search_corpus` and `resolve_corpus_citation` so revenue concentration or supplier mentions are tied to an exact disclosure version.

## Required Guardrails

- Cite `event_id`, `citation_id`, `published_at`, and `source_url` (when provided). Never invent URLs for filing/transcript routes that omit them.
- Treat structural relationship counts as **stored observations**, not contract guarantees or financial exposure percentages.
- Separate confirmed events from `rumored`/`speculated` claims, and note that structural graph edges reflect latest stored state rather than strictly leakage-free historical snapshots.
- Explicitly report empty results, `truncated: true`, `graph` warnings, and coverage gaps.
