# Changelog

All notable changes to `fincatch-mcp` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.1] - 2026-12-30

### Added
- `--demo` CLI flag in `fincatch-mcp-client` for zero-key connections to `https://api.fincatch.io/mcp/demo` (9 tools, 25 flagship tickers, 7-day lag), including `--demo check --live` smoke checks.
- Unit tests covering demo tool allowlisting, key-free demo checks, mutually exclusive CLI flags, non-`check` `--demo` commands, `as_of` routing, corpus filter normalization, and `invalid_arguments` hints.
- `examples/` directory with [`examples/demo_quickstart.py`](examples/demo_quickstart.py), [`examples/agent_prompts.md`](examples/agent_prompts.md), and [`examples/README.md`](examples/README.md).
- `CHANGELOG.md`.

### Changed
- Revamped `README.md` to lead with the zero-key `/mcp/demo` quickstart, client-specific setup snippets, a live sample supplier output, and a grouped table of all 36 tools.
- Advertised `/mcp/demo` in `server.json` and `guide.md`, and clarified `get_corpus_coverage` availability on `/mcp` vs `/mcp/core` in `examples/agent_prompts.md` and `skills/verify-financial-claims/SKILL.md`.

### Fixed
- Guarded non-`check` `--demo` subcommands in `fincatch-mcp-client` without a `workflows` attribute and rejected `--demo --remote`.
- Synced `contracts.json` with `fincatch-api`: added `as_of` on `get_company_relationships` and updated corpus filter/table parameter descriptions.
- Fixed singular `ticker` -> `tickers` error hint in `api.py` to suggest a comma-separated string for `compare_companies` and handle `required` validation errors.
- Guarded `examples/demo_quickstart.py` against `null` sections and fixed `uv run` command in `examples/README.md`.

## [0.1.0] - 2026-12-24

### Added
- Initial public release of the FinCatch MCP Server (`fincatch-mcp`) and diagnostic client (`fincatch-mcp-client`).
- 36 explicit, schema-validated read-only research tools covering composite company/watchlist briefs, scenario impact analysis, supply-chain knowledge graph, cited US/Asian filing corpus, events, filings, transcripts, signals, and utilities.
- Hosted Streamable HTTP endpoints (`/mcp` and curated 18-tool `/mcp/core`) plus local `stdio` transport.
- Three bundled Agent Skills under `skills/`: `guidance-tracker`, `supply-chain-shock`, and `verify-financial-claims`.
- GitHub Actions CI/release workflows, `Dockerfile`, `glama.json`, `server.json`, `CONTRIBUTING.md`, and `SECURITY.md`.
