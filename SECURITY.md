# Security Policy

## Supported Versions

Security updates are provided for the latest released version on PyPI:

| Version | Supported |
| ------- | --------- |
| `0.1.x` | Yes       |

## Reporting a Vulnerability

Please **do not** report security vulnerabilities through public GitHub issues.

Instead, report them privately via one of the following channels:

- **GitHub Private Vulnerability Reporting:** [Open a security advisory](https://github.com/FinCatch/fincatch-mcp/security/advisories/new)
- **Email:** `support@fincatch.io`

Please include:

- Affected version of `fincatch-mcp`
- Steps to reproduce (or a minimal proof of concept)
- Potential impact

Do not include real API keys, tokens, or sensitive account data in your report.

## API Key & Credential Hygiene

- **Never commit FinCatch API keys** (`fck_live_*` or `fck_test_*`) to source control, issues, pull requests, logs, or tracked MCP client config files.
- For local stdio usage, prefer `FINCATCH_API_KEY_FILE` pointing to a file outside any repository with mode `0600` (enforced on POSIX systems), rather than placing raw keys in shared config files.
- For clients that support Streamable HTTP, prefer the hosted endpoint (`https://api.fincatch.io/mcp`) with OAuth 2.1. Do not send both `Authorization` and `X-API-Key` headers simultaneously.

## Built-in Safeguards

- Tool arguments are validated against JSON Schema (`Draft202012Validator`) before any credential is read or network request is made.
- Path parameters reject separators and traversal sequences, and unexpected argument keys (including `api_key`) are rejected.
- HTTP redirects are refused so API keys are never forwarded to another origin.
- Known secret patterns (`fck_live_*`, `fck_test_*`) are automatically redacted from error responses and `fincatch-mcp-client` output.
- All exposed tools are read-only and idempotent (`read_only_hint=True`, `idempotent_hint=True`, `destructive_hint=False`).
