"""An explicit research tool allowlist; never expose account or billing routes."""
from dataclasses import dataclass
from importlib.resources import files
import json


@dataclass(frozen=True)
class ToolSpec:
    name: str
    method: str
    path: str
    description: str
    public: bool = False
    quota_free: bool = False


SPECS = (
    ToolSpec("get_corpus_coverage", "GET", "/v1/corpus/coverage", "Check cached indexed filing availability, optionally by market-qualified ticker. Requires a key; no quota consumed, including after quota exhaustion.", quota_free=True),
    ToolSpec("search_corpus", "POST", "/v1/corpus/search", "Search indexed US and Asian filings with a natural-language question or literal phrase. Returns cited source passages, dates and partial-result warnings. Never fetches or indexes documents; scores are rankings, not confidence."),
    ToolSpec("search_corpus_documents", "POST", "/v1/corpus/documents/search", "Discover indexed filing metadata using natural language and optional issuer/date/language filters. Discovery is not source evidence. Preserve continuation cursors."),
    ToolSpec("get_corpus_document", "GET", "/v1/corpus/documents/{document_id}", "Inspect metadata and version for an exact document reference returned by corpus search."),
    ToolSpec("get_corpus_outline", "GET", "/v1/corpus/documents/{document_id}/outline", "Navigate bounded source sections. Pass the returned version on subsequent outline pages."),
    ToolSpec("read_corpus_document", "GET", "/v1/corpus/documents/{document_id}/read", "Read a bounded canonical range, unit or section. Choose one selection; preserve returned version, citation IDs and Unicode-coordinate warnings."),
    ToolSpec("search_corpus_tables", "POST", "/v1/corpus/tables/search", "Find filing tables or candidate cells. Row and column filters are literal substrings; ambiguous matches remain separate. Verify period, scale and currency in the source."),
    ToolSpec("get_corpus_table", "GET", "/v1/corpus/documents/{document_id}/tables/{table_id}", "Read a bounded structured grid with row/cell citations. Pass the source version on subsequent pages; preserve truncated cells and context warnings."),
    ToolSpec("resolve_corpus_citation", "GET", "/v1/corpus/citations/{citation_id}", "Resolve an exact returned citation to source text and version. Stale references fail explicitly; never invent citation IDs."),
    ToolSpec("verify_corpus_citations", "POST", "/v1/corpus/citations/verify", "Check up to 25 selected quotes or numeric claims. Results preserve input order and failures. Presence does not establish financial interpretation or semantic truth."),
    ToolSpec("resolve_company", "GET", "/v1/resolve", "Resolve a company name or ticker before company-specific research. Quota-free. Preserve ambiguous/conflict/not_found results; private companies may have no ticker.", quota_free=True),
    ToolSpec("screen_events", "POST", "/v1/events/screen", "Find events by plain-language query, watchlist tickers, or both, with sentiment/catalyst/risk/theme filters. Best starting point for topic research and watchlists. Requires query or tickers. Similarity is not confidence."),
    ToolSpec("search_events", "POST", "/v1/search/events", "Rank stored events by semantic similarity to a query. Use screen_events when you also need company or structured filters."),
    ToolSpec("list_events", "GET", "/v1/events", "List recent stored events. ticker_match=impacted includes explicit impacts on the requested ticker and requires ticker; primary matches the main subject."),
    ToolSpec("get_event", "GET", "/v1/events/{event_id}", "Retrieve an event ID returned by search/screen/list: company impacts, source, context, and chain status."),
    ToolSpec("get_event_evidence", "GET", "/v1/events/{event_id}/evidence", "Retrieve original and merged source observations for an event. Preserve evidence resolution, publication dates, next_offset and truncation warnings."),
    ToolSpec("get_event_chain", "GET", "/v1/events/{event_id}/chain", "Retrieve stored linked developments for an event. Many events have no chain; missing links do not prove independence."),
    ToolSpec("get_company", "GET", "/v1/companies/{ticker}", "Retrieve a stored company profile and bounded relationships using the exact resolved ticker."),
    ToolSpec("get_company_brief", "GET", "/v1/companies/{ticker}/brief", "Single-call company intelligence brief combining profile, latest signals, top bullish/bearish forces, upcoming catalysts, top risks, latest transcript tone/themes, pair signals, and corpus filing availability. Supports as_of replay."),
    ToolSpec("compare_companies", "GET", "/v1/companies/compare", "Compare 2 to 5 comma-separated tickers side by side on signals, bullish/bearish forces, transcript tone, and shared risks, suppliers, and competitors. Supports as_of replay."),
    ToolSpec("get_watchlist_brief", "POST", "/v1/watchlist/brief", "Catch up on up to 25 portfolio or watchlist tickers in one call: per-ticker signals, top material forces, and explicit nothing_material flags for quiet holdings. Supports as_of replay."),
    ToolSpec("get_theme_radar", "GET", "/v1/themes/radar", "Compare themes rising in management disclosures (earnings calls & filings) versus financial press coverage, classifying management_led, press_led, and aligned themes with sample tickers. Supports sector filter and as_of replay."),
    ToolSpec("get_company_relationships", "GET", "/v1/companies/{ticker}/relationships", "Find suppliers, customers, competitors, partners and investment/acquisition relationships. Role is relative to the requested company. Counts are stored observations, not confidence or current contract guarantees."),
    ToolSpec("get_company_exposures", "GET", "/v1/companies/{ticker}/exposures", "Retrieve risk, geographic, commodity, macro and FX associations with evidence. Associations are not financial exposure percentages; structural links may cover all history."),
    ToolSpec("get_operating_updates", "GET", "/v1/companies/{ticker}/operating-updates", "Retrieve stored operating announcements such as production, capacity, products and orders. Supports category/date/source filters and pagination."),
    ToolSpec("get_company_filings", "GET", "/v1/companies/{ticker}/filings", "Retrieve stored issuer filing disclosures and extracted events. Full text and source links are omitted. filing_id is an ingestion identity, not an SEC accession number."),
    ToolSpec("get_company_transcripts", "GET", "/v1/companies/{ticker}/transcripts", "Retrieve stored earnings-call disclosures and available graph analytics. Fiscal year may differ from calendar year; full text/source links are omitted."),
    ToolSpec("analyze_scenario_impact", "POST", "/v1/scenarios/impact", "Rank winners, losers, mixed exposures, and second-order supply-chain/partner/competitor ripples for a theme, macro shock, or scenario query, backed by sourced event evidence."),
    ToolSpec("screen_signals", "GET", "/v1/signals/screen", "Screen covered companies across the latest signal-intelligence cross-section by sentiment rank, momentum rank, unusual news attention (attention_z), community_id, or graph centrality (pagerank_score)."),
    ToolSpec("get_company_signals", "GET", "/v1/signals/{ticker}", "Retrieve the latest signal-intelligence snapshot or daily history (from/to) for a ticker: sentiment, momentum, attention_z, certainty_ratio, risk_concentration, guidance_surprise, and graph topology."),
    ToolSpec("get_company_pairs", "GET", "/v1/pairs", "Retrieve pre-computed pair signals: supply_chain pairs (upstream stress vs downstream pricing lag) and similarity pairs (graph-similar peers with sentiment/attention divergence)."),
    ToolSpec("validate_claim", "POST", "/v1/validate/claims", "Compare one claim with supporting, conflicting and related stored evidence. This invokes the API's model-assisted assessment, not a truth guarantee or web search; it may take up to 85 seconds."),
    ToolSpec("list_graph_templates", "GET", "/v1/graph/templates", "Discover live approved graph template names, descriptions and parameter definitions. No key or quota required. Use with run_graph_template.", True),
    ToolSpec("run_graph_template", "POST", "/v1/graph/query", "Execute an approved named graph template with its documented params. Read list_graph_templates or the bundled template resource first. Raw Cypher is unavailable."),
    ToolSpec("get_usage", "GET", "/v1/usage", "Check the configured key's tier, rate limits and usage. Quota-free; check before a research workflow and respect per-minute limits."),
    ToolSpec("get_api_health", "GET", "/v1/health", "Check hosted API dependency health and reported data freshness. No key or quota required.", True),
)
BY_NAME = {spec.name: spec for spec in SPECS}

# Curated toolset exposed on /mcp/core to minimize context tokens while giving
# agents full cited research, relationship, verification, and health workflows.
# Paused signal tools (screen_signals, get_company_pairs) stay on full /mcp.
CORE_TOOL_NAMES = frozenset({
    "resolve_company",
    "get_company_brief",
    "get_watchlist_brief",
    "compare_companies",
    "analyze_scenario_impact",
    "get_theme_radar",
    "screen_events",
    "get_event_evidence",
    "get_company_relationships",
    "search_corpus",
    "search_corpus_tables",
    "get_corpus_table",
    "read_corpus_document",
    "resolve_corpus_citation",
    "verify_corpus_citations",
    "validate_claim",
    "get_api_health",
    "get_usage",
})

# Unauthenticated /mcp/demo toolset: zero-LLM-cost, high-signal research tools
# scoped server-side to 25 flagship tickers with a 7-day lag and IP rate limits.
DEMO_TOOL_NAMES = frozenset({
    "get_api_health",
    "list_graph_templates",
    "resolve_company",
    "get_company_brief",
    "compare_companies",
    "get_watchlist_brief",
    "list_events",
    "get_company_relationships",
    "get_company_exposures",
})


def resource_text(name: str) -> str:
    return files("fincatch_mcp").joinpath("resources", name).read_text(encoding="utf-8")


def contracts() -> dict:
    return json.loads(resource_text("contracts.json"))
