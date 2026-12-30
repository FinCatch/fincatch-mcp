"""Bounded HTTPS requests using the caller's FinCatch key; no model credentials."""
import asyncio
from datetime import datetime
import json
import os
from pathlib import Path
import re
import stat
from urllib.parse import quote

import httpx
from jsonschema import Draft202012Validator, FormatChecker

from . import __version__
from .catalog import BY_NAME, contracts

API_ORIGIN = os.environ.get("FINCATCH_API_URL", "https://api.fincatch.io").rstrip("/")
MAX_RESPONSE_BYTES = 2_000_000
TIMEOUT_SECONDS = 100
TRUST_ENV = os.environ.get("FINCATCH_TRUST_ENV", "").lower() in {"1", "true", "yes"}

_CORPUS_FILTER_TOOLS = frozenset({"search_corpus", "search_corpus_documents", "search_corpus_tables"})
_DATE_ONLY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_REPORT_PERIOD_ALIAS_RE = re.compile(r"^(?:FY)?(20\d{2})(?:[- ]?(Q[1-4]))?$", re.IGNORECASE)
_DOC_TYPE_ALIASES = {
    "10-k": "annual", "10k": "annual", "10-k/a": "annual", "20-f": "annual", "20f": "annual", "40-f": "annual", "40f": "annual", "annual_report": "annual",
    "10-q": "quarterly", "10q": "quarterly", "10-q/a": "quarterly", "quarterly_report": "quarterly",
    "interim_report": "interim", "h1": "interim",
    "8-k": "current", "8k": "current", "8-k/a": "current", "6-k": "current", "6k": "current", "exhibit": "current",
}


def _normalize_corpus_arguments(name: str, arguments: dict) -> dict:
    """Normalize common model-friendly date/form/period aliases for corpus filter tools."""
    if name not in _CORPUS_FILTER_TOOLS:
        return arguments
    out = dict(arguments)
    for field in ("published_from", "published_to", "as_of"):
        val = out.get(field)
        if isinstance(val, str):
            text = val.strip()
            if _DATE_ONLY_RE.fullmatch(text):
                out[field] = text + ("T23:59:59Z" if field == "as_of" else "T00:00:00Z")
    dtypes = out.get("document_types")
    if isinstance(dtypes, list):
        out["document_types"] = [
            _DOC_TYPE_ALIASES.get(v.strip().lower(), v.strip().lower()) if isinstance(v, str) else v
            for v in dtypes
        ]
    rp = out.get("report_period")
    if isinstance(rp, str):
        m = _REPORT_PERIOD_ALIAS_RE.fullmatch(rp.strip())
        if m:
            year, quarter = m.group(1), m.group(2)
            out["report_period"] = f"{year}{quarter.upper()}" if quarter else year
    return out


class ToolFailure(Exception):
    def __init__(self, code: str, message: str, **details):
        self.payload = {"error": {"code": code, "message": message, **details}}
        super().__init__(message)


def load_key() -> str:
    key = os.environ.get("FINCATCH_API_KEY", "").strip()
    if not key:
        path = Path(os.environ.get("FINCATCH_API_KEY_FILE", str(Path.home() / ".config/fincatch/api-key"))).expanduser()
        try:
            if os.name != "nt" and stat.S_IMODE(path.stat().st_mode) & 0o077:
                raise ToolFailure("insecure_key_file", "API key file must be private (chmod 600).")
            key = path.read_text().strip()
        except OSError:
            raise ToolFailure("missing_api_key", "Configure FINCATCH_API_KEY or a private FINCATCH_API_KEY_FILE. In the research workspace run: python3 fincatch.py configure") from None
    allow_test = API_ORIGIN != "https://api.fincatch.io"
    pattern = r"fck_(?:live|test)_[A-Za-z0-9_-]+" if allow_test else r"fck_live_[A-Za-z0-9_-]+"
    if not re.fullmatch(pattern, key):
        raise ToolFailure("invalid_api_key", "Configure a production FinCatch key beginning fck_live_.")
    return key


def redact(text: str, key: str = "") -> str:
    if key:
        text = text.replace(key, "[REDACTED]")
    return re.sub(r"fck_(?:live|test)_[A-Za-z0-9_-]+", "[REDACTED]", text)


def response_metadata(response: httpx.Response) -> dict:
    meta = {"http_status": response.status_code}
    for header, name in (("retry-after", "retry_after_seconds"), ("x-ratelimit-limit", "daily_limit"),
                         ("x-ratelimit-remaining", "daily_remaining"), ("x-ratelimit-reset", "reset_seconds")):
        value = response.headers.get(header, "")
        if value.isdigit() and len(value) < 12:
            meta[name] = int(value)
    return meta


class FinCatchAPI:
    def __init__(self, *, transport=None, key_provider=load_key):
        self._transport = transport
        self._key_provider = key_provider
        self._contracts = contracts()
        self._validators = {name: Draft202012Validator(c["input_schema"], format_checker=FormatChecker())
                            for name, c in self._contracts.items()}

    def prepare(self, name: str, arguments: dict):
        if name not in BY_NAME:
            raise ToolFailure("unknown_tool", "Choose a tool from tools/list.")
        contract = self._contracts[name]
        if not isinstance(arguments, dict):
            raise ToolFailure("invalid_arguments", "Arguments must be a JSON object matching this tool's input schema.")
        arguments = _normalize_corpus_arguments(name, arguments)
        first_err = next(self._validators[name].iter_errors(arguments), None)
        if first_err is not None:
            # Never echo user-supplied values (which could contain secrets); report only schema path and constraint.
            field_path = ".".join(str(p) for p in first_err.path) if first_err.path else "arguments"
            props = contract["input_schema"].get("properties") or {}
            if first_err.validator == "required":
                required_fields = [k for k in (first_err.validator_value or []) if isinstance(k, str) and k not in arguments]
                if "ticker" in arguments and "tickers" in required_fields and "tickers" in props:
                    if props["tickers"].get("type") == "string":
                        hint = 'Use "tickers" (comma-separated string, e.g. "NVDA,AMD") instead of singular "ticker".'
                    else:
                        hint = 'Use "tickers" (array, e.g. ["NVDA"]) instead of singular "ticker".'
                else:
                    hint = f"Missing required field(s): {', '.join(required_fields[:5])}." if required_fields else "Missing required field."
            elif first_err.validator == "additionalProperties":
                if "ticker" in arguments and "tickers" in props:
                    if props["tickers"].get("type") == "string":
                        hint = 'Use "tickers" (comma-separated string, e.g. "NVDA,AMD") instead of singular "ticker".'
                    else:
                        hint = 'Use "tickers" (array, e.g. ["NVDA"]) instead of singular "ticker".'
                else:
                    hint = "Unexpected argument key(s) not allowed by this tool's schema."
            elif first_err.validator == "oneOf" and name == "search_corpus":
                hint = "Supply either 'query' or 'exact_phrase', but not both."
            elif first_err.validator == "enum" and isinstance(first_err.validator_value, list):
                allowed = ", ".join(str(v) for v in first_err.validator_value[:10])
                hint = f"Field '{field_path}' must be one of: {allowed}."
            else:
                hint = f"Field '{field_path}' failed schema constraint '{first_err.validator}'."
            raise ToolFailure("invalid_arguments", hint)
        args = {k: v for k, v in arguments.items() if v is not None}
        for field, schema in contract["input_schema"]["properties"].items():
            if field not in args and schema.get("default") is not None:
                args[field] = schema["default"]
        if name == "list_events" and args.get("ticker_match") == "impacted" and not args.get("ticker"):
            raise ToolFailure("invalid_arguments", "ticker_match=impacted requires ticker.")
        if name == "screen_events" and "min_similarity" in args and not args.get("query"):
            raise ToolFailure("invalid_arguments", "min_similarity requires query.")
        for field in ("query", "claim", "name", "template"):
            if field in args and isinstance(args[field], str):
                if not args[field].strip():
                    raise ToolFailure("invalid_arguments", "Text fields must not be blank.")
        if "from" in args and "to" in args:
            start, end = (datetime.fromisoformat(args[k].replace("Z", "+00:00")) for k in ("from", "to"))
            if start >= end or (name != "list_events" and (end-start).total_seconds() > 365 * 86400):
                raise ToolFailure("invalid_arguments", "Use an ordered date range within the endpoint's supported window.")
        spec = BY_NAME[name]
        path, query, body = spec.path, {}, {}
        for field, value in args.items():
            location = contract["locations"][field]
            if location == "path":
                if str(value) in (".", "..") or any(c in str(value) for c in "/\\%?#\x00\r\n"):
                    raise ToolFailure("invalid_arguments", "Use an exact identifier without path separators or escapes.")
                path = path.replace("{" + field + "}", quote(str(value), safe=""))
            elif location == "query":
                query[field] = str(value).lower() if isinstance(value, bool) else value
            else:
                body[field] = value
        if name == "run_graph_template":
            body["mode"] = "template"
        return spec, path, query, body if spec.method == "POST" else None

    async def call(self, name: str, arguments: dict) -> tuple[dict, dict]:
        spec, path, query, body = self.prepare(name, arguments)
        key = "" if spec.public else self._key_provider()
        headers = {"Accept": "application/json", "User-Agent": f"FinCatch-MCP/{__version__}"}
        if key:
            headers["X-API-Key"] = key
        try:
            async with asyncio.timeout(TIMEOUT_SECONDS):
                async with httpx.AsyncClient(transport=self._transport, follow_redirects=False, trust_env=TRUST_ENV,
                                             timeout=httpx.Timeout(TIMEOUT_SECONDS, connect=10)) as client:
                    async with client.stream(spec.method, API_ORIGIN + path, params=query, json=body, headers=headers) as response:
                        meta = response_metadata(response)
                        if 300 <= response.status_code < 400:
                            raise ToolFailure("redirect_refused", "The API returned a redirect; credentials were not forwarded.", **meta)
                        raw = bytearray()
                        async for chunk in response.aiter_bytes():
                            raw.extend(chunk)
                            if len(raw) > MAX_RESPONSE_BYTES:
                                raise ToolFailure("response_too_large", "Response exceeded the MCP size limit. Narrow the query or reduce limits; no partial result was returned.")
                        try:
                            result = json.loads(redact(raw.decode("utf-8"), key), parse_constant=lambda _: None)
                        except (UnicodeError, ValueError):
                            result = None
                        if response.is_error:
                            error = result.get("error", {}) if isinstance(result, dict) else {}
                            error = error if isinstance(error, dict) else {}
                            code = error.get("code", "api_error")
                            code = code if isinstance(code, str) and re.fullmatch(r"[a-z_]{1,80}", code) else "api_error"
                            message = error.get("message", "The API request failed. Check credentials, parameters, limits or service availability.")
                            message = message[:1000] if isinstance(message, str) else "The API request failed."
                            raise ToolFailure(code, message, **meta)
                        if not isinstance(result, dict):
                            raise ToolFailure("invalid_api_response", "The API did not return a JSON object.", **meta)
                        return result, meta
        except (httpx.TimeoutException, TimeoutError):
            raise ToolFailure("timeout", "The API request timed out. No automatic retry was made.") from None
        except httpx.HTTPError:
            raise ToolFailure("connection_error", "Unable to reach the hosted FinCatch API. Check networking; no local API is required.") from None
