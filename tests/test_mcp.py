import asyncio
import json
from pathlib import Path
import sys

import httpx
from jsonschema import Draft202012Validator
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters
import pytest

from fincatch_mcp import api as api_module
from fincatch_mcp.api import FinCatchAPI, ToolFailure, load_key
from fincatch_mcp.catalog import SPECS, contracts
from fincatch_mcp.server import create_server

TEST_KEY = "fck_live_nonsecret_test_value"


def fake_api(handler):
    return FinCatchAPI(transport=httpx.MockTransport(handler), key_provider=lambda: TEST_KEY)


@pytest.mark.parametrize("mode", ["auto", "legacy"])
async def test_real_stdio_discovery_resources_validation_without_key(mode, tmp_path):
    params = StdioServerParameters(command=sys.executable, args=["-m", "fincatch_mcp.server"],
                                   env={"FINCATCH_API_KEY_FILE": str(tmp_path / "missing")})
    async with Client(params, mode=mode, read_timeout_seconds=10) as client:
        tools = (await client.list_tools()).tools
        assert len(tools) == 36
        assert {t.name for t in tools} == {s.name for s in SPECS}
        assert {t.name for t in tools} == set(contracts())
        assert {"get_company_brief", "compare_companies", "get_watchlist_brief", "get_theme_radar",
                "analyze_scenario_impact", "screen_signals", "get_company_signals", "get_company_pairs"}.issubset(t.name for t in tools)
        assert all(t.annotations.read_only_hint for t in tools)
        assert all(t.annotations.idempotent_hint for t in tools)
        for tool in tools:
            Draft202012Validator.check_schema(tool.input_schema)
            assert "api_key" not in tool.input_schema["properties"]
        guide = await client.read_resource("fincatch://guide")
        assert "on demand" in guide.contents[0].text
        invalid = await client.call_tool("resolve_company", {})
        assert invalid.is_error
        assert invalid.structured_content["error"]["code"] == "invalid_arguments"
        missing = await client.call_tool("get_usage", {})
        assert missing.is_error
        assert missing.structured_content["error"]["code"] == "missing_api_key"


async def test_tool_response_preserves_evidence_metadata_and_quota():
    payload = {"data": [{"event_id": "e1", "source_url": "https://example.org/article", "published_at": "2026-10-01T00:00:00Z"}],
               "meta": {"truncated": True, "has_more": True, "next_offset": 3, "graph": {"status": "unavailable"}}}
    seen = []

    def handler(request):
        seen.append(request)
        assert request.method == "POST"
        assert str(request.url) == "https://api.fincatch.io/v1/events/screen?include_graph=true"
        assert request.headers["x-api-key"] == TEST_KEY
        assert "authorization" not in request.headers and "cookie" not in request.headers
        assert json.loads(request.content) == {"query": "semiconductor capacity", "days": 30, "limit": 3}
        return httpx.Response(200, json=payload, headers={"X-RateLimit-Remaining": "14"})

    async with Client(create_server(fake_api(handler))) as client:
        result = await client.call_tool("screen_events", {"query": "semiconductor capacity", "limit": 3})
        assert not result.is_error
        assert result.structured_content == payload
        assert json.loads(result.content[0].text) == payload
        assert result.meta["fincatch"]["daily_remaining"] == 14
        assert TEST_KEY not in result.model_dump_json()
    assert len(seen) == 1


@pytest.mark.parametrize("name,args", [
    ("resolve_company", {}), ("screen_events", {}), ("screen_events", {"query": "  "}),
    ("screen_events", {"tickers": ["NVDA"], "min_similarity": .8}),
    ("screen_events", {"tickers": ["NVDA"], "limit": 101}),
    ("screen_events", {"tickers": ["NVDA"], "days": True}),
    ("get_company_relationships", {"ticker": "NVDA", "role": "unicorn"}),
    ("get_event", {"event_id": "../account/keys"}), ("get_event", {"event_id": "%2e%2e"}),
    ("get_company", {"ticker": "https://evil.example"}),
    ("get_usage", {"api_key": TEST_KEY}), ("delete_account", {}),
    ("run_graph_template", {"template": "company_events", "cypher": "MATCH (n) RETURN n"}),
    ("list_events", {"ticker_match": "impacted"}),
    ("get_company_filings", {"ticker": "NVDA", "from": "2026-01-01"}),
    ("get_company_filings", {"ticker": "NVDA", "from": "2026-02-01T00:00:00Z", "to": "2026-01-01T00:00:00Z"}),
])
async def test_invalid_arguments_never_make_a_request_or_read_key(name, args):
    def forbidden(*args):
        pytest.fail("Invalid input reached credentials or network")
    api = FinCatchAPI(transport=httpx.MockTransport(forbidden), key_provider=forbidden)
    with pytest.raises(ToolFailure) as exc:
        await api.call(name, args)
    assert TEST_KEY not in str(exc.value)


@pytest.mark.parametrize("name,args", [
    ("delete_account", {}), ("raw_cypher_query", {"cypher": "MATCH (n) RETURN n"}),
])
async def test_unknown_tools_never_make_a_request_or_read_key(name, args):
    def forbidden(*args):
        pytest.fail("Unknown tool reached credentials or network")

    api = FinCatchAPI(transport=httpx.MockTransport(forbidden), key_provider=forbidden)
    with pytest.raises(ToolFailure) as exc:
        await api.call(name, args)
    assert exc.value.payload["error"]["code"] == "unknown_tool"


@pytest.mark.parametrize("status", [401, 403, 404, 422, 429, 503, 504])
async def test_errors_are_explicit_redacted_and_not_retried(status):
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(status, json={"error": {"code": "test_failure", "message": "Do not expose " + TEST_KEY}},
                              headers={"Retry-After": "31", "X-RateLimit-Remaining": "0"})

    async with Client(create_server(fake_api(handler))) as client:
        result = await client.call_tool("get_usage", {})
        assert result.is_error
        assert TEST_KEY not in result.model_dump_json()
        error = result.structured_content["error"]
        assert error["http_status"] == status and error["retry_after_seconds"] == 31
    assert len(seen) == 1


async def test_redirect_does_not_forward_key():
    seen = []
    def handler(request):
        seen.append(request)
        return httpx.Response(302, headers={"Location": "https://evil.example/collect"})
    with pytest.raises(ToolFailure, match="redirect"):
        await fake_api(handler).call("get_usage", {})
    assert len(seen) == 1 and seen[0].url.host == "api.fincatch.io"


async def test_public_tools_do_not_load_or_send_credentials():
    def handler(request):
        assert "x-api-key" not in request.headers
        return httpx.Response(200, json={"data": []})
    def forbidden():
        pytest.fail("Public tool read a key")
    api = FinCatchAPI(transport=httpx.MockTransport(handler), key_provider=forbidden)
    await api.call("get_api_health", {})
    await api.call("list_graph_templates", {})


async def test_large_or_invalid_response_is_not_reported_as_empty(monkeypatch):
    monkeypatch.setattr(api_module, "MAX_RESPONSE_BYTES", 30)
    with pytest.raises(ToolFailure) as exc:
        await fake_api(lambda r: httpx.Response(200, content=b"x" * 31)).call("get_usage", {})
    assert exc.value.payload["error"]["code"] == "response_too_large"
    with pytest.raises(ToolFailure) as exc:
        await fake_api(lambda r: httpx.Response(200, content=b"<html>oops</html>")).call("get_usage", {})
    assert exc.value.payload["error"]["code"] == "invalid_api_response"


async def test_timeout_and_cancellation(monkeypatch):
    monkeypatch.setattr(api_module, "TIMEOUT_SECONDS", .02)
    async def handler(request):
        await asyncio.sleep(5)
    with pytest.raises(ToolFailure) as exc:
        await fake_api(handler).call("get_usage", {})
    assert exc.value.payload["error"]["code"] == "timeout"
    monkeypatch.setattr(api_module, "TIMEOUT_SECONDS", 10)
    task = asyncio.create_task(fake_api(handler).call("get_usage", {}))
    await asyncio.sleep(.01)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


def test_key_file_and_environment_handling(monkeypatch, tmp_path):
    path = tmp_path / "key"
    path.write_text(TEST_KEY)
    monkeypatch.delenv("FINCATCH_API_KEY", raising=False)
    monkeypatch.setenv("FINCATCH_API_KEY_FILE", str(path))
    path.chmod(0o644)
    with pytest.raises(ToolFailure):
        load_key()
    path.chmod(0o600)
    assert load_key() == TEST_KEY
    monkeypatch.setenv("FINCATCH_API_KEY", "invalid-secret")
    with pytest.raises(ToolFailure) as exc:
        load_key()
    assert "invalid-secret" not in str(exc.value)


def test_defaults_and_routing_preserve_api_arguments():
    api = FinCatchAPI()
    _, path, query, body = api.prepare("get_company_filings", {"ticker": "NVDA", "form_type": "10-K/A", "events_offset": 3})
    assert path == "/v1/companies/NVDA/filings" and query["form_type"] == "10-K/A"
    assert query["limit"] == 10 and query["events_offset"] == 3 and body is None
    _, _, query, body = api.prepare("run_graph_template", {"template": "company_events", "params": {"ticker": "NVDA", "limit": 3}})
    assert body == {"mode": "template", "template": "company_events", "params": {"ticker": "NVDA", "limit": 3}}
    assert not query


def test_template_resource_has_definitions_without_database_queries():
    from fincatch_mcp.catalog import resource_text
    data = json.loads(resource_text("graph-templates.json"))["data"]
    assert len(data) == 53
    assert all(set(t) == {"name", "description", "params"} for t in data)


async def test_core_server_rejects_non_core_tool_dispatch():
    from fincatch_mcp.catalog import CORE_TOOL_NAMES

    def forbidden(*args):
        pytest.fail("Non-core tool reached the API client")

    async with Client(create_server(fake_api(forbidden), tool_names=CORE_TOOL_NAMES)) as client:
        listed = (await client.list_tools()).tools
        assert len(listed) == 18
        assert {t.name for t in listed} == set(CORE_TOOL_NAMES)
        rejected = await client.call_tool("screen_signals", {})
        assert rejected.is_error
        assert rejected.structured_content["error"]["code"] == "unknown_tool"


def test_server_json_manifest_matches_package_version():
    import tomllib
    import fincatch_mcp

    root = Path(__file__).resolve().parent.parent
    manifest = json.loads((root / "server.json").read_text(encoding="utf-8"))
    pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    assert manifest["name"] == "io.fincatch/fincatch"
    assert manifest["version"] == fincatch_mcp.__version__ == pyproject["project"]["version"]
    assert manifest["packages"][0]["version"] == fincatch_mcp.__version__
    assert {r["url"] for r in manifest["remotes"]} == {
        "https://api.fincatch.io/mcp",
        "https://api.fincatch.io/mcp/core",
        "https://api.fincatch.io/mcp/demo",
    }
    assert "<!-- mcp-name: io.fincatch/fincatch -->" in (root / "README.md").read_text(encoding="utf-8")


async def test_demo_server_exposes_only_demo_tools_and_rejects_non_demo_dispatch():
    from fincatch_mcp.catalog import DEMO_TOOL_NAMES

    def forbidden(*args):
        pytest.fail("Non-demo tool reached the API client")

    async with Client(create_server(fake_api(forbidden), tool_names=DEMO_TOOL_NAMES)) as client:
        listed = (await client.list_tools()).tools
        assert len(listed) == 9
        assert {t.name for t in listed} == set(DEMO_TOOL_NAMES)
        for non_demo in ("get_usage", "search_corpus"):
            rejected = await client.call_tool(non_demo, {})
            assert rejected.is_error
            assert rejected.structured_content["error"]["code"] == "unknown_tool"


async def test_client_demo_check_offline_and_live_without_key(monkeypatch):
    from fincatch_mcp import client as client_module
    from fincatch_mcp.catalog import DEMO_TOOL_NAMES
    from fincatch_mcp.client import check as client_check

    seen = []

    def handler(request):
        seen.append(request.url.path)
        if request.url.path == "/v1/health":
            return httpx.Response(200, json={"status": "ok"})
        if request.url.path == "/v1/companies/NVDA/brief":
            return httpx.Response(200, json={"data": {"ticker": "NVDA", "profile": {"name": "NVIDIA Corporation"}}})
        if request.url.path == "/v1/companies/NVDA/relationships":
            return httpx.Response(200, json={"data": {"ticker": "NVDA", "relationships": []}})
        pytest.fail(f"Unexpected demo request path: {request.url.path}")

    def forbidden_key():
        pytest.fail("Demo client must not call load_key")

    monkeypatch.setattr(client_module, "load_key", forbidden_key)
    # In-process FinCatchAPI represents the server side (which enforces auth/demo scope);
    # the client check itself must succeed without calling client_module.load_key.
    async with Client(create_server(fake_api(handler), tool_names=DEMO_TOOL_NAMES)) as client:
        await client_check(client, demo=True, live=True)
    assert seen == ["/v1/health", "/v1/companies/NVDA/brief", "/v1/companies/NVDA/relationships"]


async def test_client_demo_rejects_incompatible_flags():
    import argparse
    from fincatch_mcp.client import execute

    with pytest.raises(ValueError, match="--remote"):
        await execute(argparse.Namespace(
            legacy=False, demo=True, remote=True, core=False,
            command="check", live=False, workflows=False,
        ))
    with pytest.raises(ValueError, match="--core"):
        await execute(argparse.Namespace(
            legacy=False, demo=True, remote=False, core=True,
            command="check", live=False, workflows=False,
        ))
    with pytest.raises(ValueError, match="--workflows"):
        await execute(argparse.Namespace(
            legacy=False, demo=True, remote=False, core=False,
            command="check", live=False, workflows=True,
        ))


async def test_client_demo_non_check_commands_do_not_require_workflows_attr(monkeypatch):
    import argparse
    from contextlib import asynccontextmanager
    from fincatch_mcp import client as client_module
    from fincatch_mcp.catalog import DEMO_TOOL_NAMES

    # Run against an in-process server so no network is touched, and pass
    # Namespaces matching the real `tools`, `call`, and `resource` subparsers
    # (which do not define `workflows`).
    class FakeResult:
        def model_dump(self, **kwargs):
            return {"ok": True}

    class FakeClient:
        def __init__(self, *args, **kwargs):
            self.is_error = False

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def list_tools(self):
            return type("Tools", (), {"tools": [type("T", (), {"name": n, "description": "d"})() for n in DEMO_TOOL_NAMES]})()

        async def call_tool(self, name, arguments):
            return type("Res", (), {"is_error": False, "model_dump": lambda self, **kw: {"tool": name, "args": arguments}})()

        async def read_resource(self, uri):
            return FakeResult()

    @asynccontextmanager
    async def fake_http(*args, **kwargs):
        yield object()

    monkeypatch.setattr(client_module, "Client", FakeClient)
    monkeypatch.setattr(client_module, "streamable_http_client", lambda url, http_client=None: url)
    monkeypatch.setattr(client_module.httpx2, "AsyncClient", lambda **kwargs: fake_http())
    monkeypatch.setattr(client_module, "emit", lambda value: None)

    assert await client_module.execute(argparse.Namespace(
        legacy=False, demo=True, remote=False, core=False,
        command="tools", schemas=False,
    )) == 0
    assert await client_module.execute(argparse.Namespace(
        legacy=False, demo=True, remote=False, core=False,
        command="call", tool="get_company_brief", args='{"ticker":"NVDA"}', args_file=None,
    )) == 0
    assert await client_module.execute(argparse.Namespace(
        legacy=False, demo=True, remote=False, core=False,
        command="resource", uri="fincatch://guide",
    )) == 0


def test_get_company_relationships_routes_as_of_query():
    api = FinCatchAPI()
    _, path, query, body = api.prepare(
        "get_company_relationships",
        {"ticker": "NVDA", "role": "supplier", "as_of": "2026-12-01T00:00:00Z"},
    )
    assert path == "/v1/companies/NVDA/relationships"
    assert query["as_of"] == "2026-12-01T00:00:00Z"
    assert query["role"] == "supplier"
    assert body is None


def test_normalize_corpus_arguments():
    from fincatch_mcp.api import _normalize_corpus_arguments

    normalized = _normalize_corpus_arguments("search_corpus", {
        "query": "capex guidance",
        "published_from": "2026-01-01",
        "published_to": "2026-12-01",
        "as_of": "2026-12-20",
        "document_types": ["10-K", "10-Q", "8-K", "H1"],
        "report_period": "FY2026Q3",
    })
    assert normalized["published_from"] == "2026-01-01T00:00:00Z"
    assert normalized["published_to"] == "2026-12-01T00:00:00Z"
    assert normalized["as_of"] == "2026-12-20T23:59:59Z"
    assert normalized["document_types"] == ["annual", "quarterly", "current", "interim"]
    assert normalized["report_period"] == "2026Q3"

    assert _normalize_corpus_arguments("search_corpus_tables", {"report_period": "2026-Q3"})["report_period"] == "2026Q3"
    assert _normalize_corpus_arguments("search_corpus_documents", {"report_period": "FY2026"})["report_period"] == "2026"

    # Non-corpus tools are left untouched.
    untouched = {"as_of": "2026-12-20"}
    assert _normalize_corpus_arguments("get_company_relationships", untouched) == untouched


def test_invalid_arguments_hints_for_tickers_and_search_corpus():
    api = FinCatchAPI()

    with pytest.raises(ToolFailure) as exc_arr:
        api.prepare("search_corpus", {"query": "revenue", "ticker": "NVDA"})
    assert '["NVDA"]' in exc_arr.value.payload["error"]["message"]

    with pytest.raises(ToolFailure) as exc_str:
        api.prepare("compare_companies", {"ticker": "NVDA"})
    assert '"NVDA,AMD"' in exc_str.value.payload["error"]["message"]

    with pytest.raises(ToolFailure) as exc_oneof:
        api.prepare("search_corpus", {"query": "revenue", "exact_phrase": "net revenue"})
    assert "not both" in exc_oneof.value.payload["error"]["message"]
