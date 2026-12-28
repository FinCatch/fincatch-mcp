# Contributing to `fincatch-mcp`

Thanks for your interest in contributing to the FinCatch MCP server and bundled Agent Skills.

## Local Development Setup

Requires Python 3.12 or later.

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[test]'
```

Run the test suite and offline diagnostic client (0 API calls, no API key required):

```bash
.venv/bin/pytest -v
.venv/bin/fincatch-mcp --version
.venv/bin/fincatch-mcp-client check
```

Optional checks against the hosted API require a FinCatch API key in `FINCATCH_API_KEY` or a mode-`0600` file pointed to by `FINCATCH_API_KEY_FILE`:

```bash
.venv/bin/fincatch-mcp-client --remote check        # discovery + quota-free usage check
.venv/bin/fincatch-mcp-client --remote --core check # curated 18-tool /mcp/core check
.venv/bin/fincatch-mcp-client --remote --live check # runs 1 small research query (consumes 1 call)
```

## Repository Structure & Generated Files

Do **not** hand-edit generated contract resources in this repository:

- `src/fincatch_mcp/resources/contracts.json` — generated and synced from `fincatch-api` (`mcp-server/export_contracts.py`).
- `src/fincatch_mcp/resources/graph-templates.json` — generated and synced from `fincatch-api` (`mcp-server/export_contracts.py`).

If a tool schema, parameter, or graph template needs to change, make that change in `fincatch-api` and re-export.

Files maintained directly in this repository:

- `src/fincatch_mcp/` — MCP server, API client wrapper, tool catalog, and diagnostic CLI (`fincatch-mcp-client`).
- `src/fincatch_mcp/resources/guide.md` — bundled `fincatch://guide` resource.
- `tests/test_mcp.py` — offline unit and stdio integration tests.
- `skills/` — bundled Agent Skills.
- `server.json`, `glama.json`, `Dockerfile` — registry and directory metadata.

## Bundled Agent Skills (`skills/`)

Each skill lives under `skills/<skill-name>/SKILL.md` with YAML frontmatter containing `name` (matching the directory name) and `description`.

When adding or updating a skill:

1. Verify every referenced tool name matches the current catalogue (`fincatch-mcp-client tools`).
2. Keep instructions grounded in returned citations, dates, and explicit coverage gaps—never encourage fabricating missing filings or giving investment advice.
3. Update the **Bundled Agent Skills** list in `README.md` if you add a new skill.

## Pull Request Guidelines

- Keep PRs focused and include or update tests in `tests/test_mcp.py` for behavioral changes.
- **Never commit API keys or live account responses.** Use `httpx.MockTransport` and non-secret placeholder values (like `TEST_KEY`) in tests.
- Preserve the `<!-- mcp-name: io.fincatch/fincatch -->` marker in `README.md` (used for Official MCP Registry verification).
- Before opening a PR, confirm:
  - `pytest -v` passes
  - `fincatch-mcp-client check` passes
  - `docker build .` succeeds (if you modified packaging, dependencies, or `Dockerfile`)

## Version Bump & Release Checklist (Maintainers)

CI checks that the package version stays synchronized across all manifest files. To cut a new release:

1. Bump the version in all three files:
   - `pyproject.toml` (`[project].version`)
   - `src/fincatch_mcp/__init__.py` (`__version__`)
   - `server.json` (`version` and `packages[0].version`)
   (`User-Agent` in `src/fincatch_mcp/api.py` reads `__version__` automatically.)
2. Run `pytest -v` and `fincatch-mcp-client check`.
3. Merge the version bump to `main`.
4. Tag and push `vX.Y.Z` on `main` to trigger `.github/workflows/release.yml`, which verifies the tag matches the package version, runs tests, publishes to PyPI via Trusted Publishing (OIDC), and creates the GitHub Release with attached artifacts.
