"""Reference MCP client: discovery, individual calls and explicit live checks."""
import argparse
import asyncio
from contextlib import AsyncExitStack
import json
import os
from pathlib import Path
import sys

from mcp.client import Client
from mcp.client.stdio import StdioServerParameters
from mcp.client.streamable_http import streamable_http_client
import httpx2

from .api import API_ORIGIN, load_key, redact
from .catalog import CORE_TOOL_NAMES, DEMO_TOOL_NAMES, SPECS


def server_parameters():
    # MCP SDK supplies basic OS environment. Forward only our explicit settings.
    env = {name: os.environ[name] for name in ("FINCATCH_API_KEY", "FINCATCH_API_KEY_FILE") if name in os.environ}
    return StdioServerParameters(command=sys.executable, args=["-m", "fincatch_mcp.server"], env=env)


def emit(value):
    print(redact(json.dumps(value, indent=2, ensure_ascii=False)), flush=True)


async def check(client, *, live=False, workflows=False, usage_only=False, core=False, demo=False):
    tools = await client.list_tools()
    if demo:
        expected = set(DEMO_TOOL_NAMES)
    elif core:
        expected = set(CORE_TOOL_NAMES)
    else:
        expected = {s.name for s in SPECS}
    if {t.name for t in tools.tools} != expected:
        raise RuntimeError("Tool discovery returned an unexpected catalogue.")
    resources = await client.list_resources()
    await client.read_resource("fincatch://guide")
    invalid = await client.call_tool("resolve_company", {})
    if not invalid.is_error:
        raise RuntimeError("Invalid arguments were not rejected.")
    emit({"status": "pass", "check": "MCP connection, discovery, resource reading and validation",
          "tools": len(tools.tools), "resources": len(resources.resources), "api_requests": 0})
    if demo:
        if not live:
            return
        demo_jobs = [
            ("get_api_health", {}),
            ("get_company_brief", {"ticker": "NVDA"}),
            ("get_company_relationships", {"ticker": "NVDA", "role": "supplier", "limit": 3, "evidence_limit": 1}),
        ]
        for name, arguments in demo_jobs:
            result = await client.call_tool(name, arguments)
            if result.is_error:
                emit(result.model_dump(by_alias=True, exclude_none=True))
                raise RuntimeError(f"Live demo tool {name!r} returned an error. No automatic retry was made.")
            emit({"status": "pass", "check": name, "arguments": arguments})
        emit({"status": "pass", "check": "live unauthenticated /mcp/demo round trips",
              "requests": len(demo_jobs),
              "note": "Demo mode covers 25 flagship tickers with a 7-day lag and IP rate limits; no API key was used."})
        return
    if usage_only:
        result = await client.call_tool("get_usage", {})
        if result.is_error:
            raise RuntimeError("The authenticated usage check failed.")
        emit({"status": "pass", "check": "authenticated MCP usage", "quota_bearing_requests": 0,
              "result": result.structured_content})
    if not live:
        return
    prereqs = ("get_api_health", "get_usage") if core else ("get_api_health", "list_graph_templates", "get_usage")
    for name in prereqs:
        result = await client.call_tool(name, {})
        if result.is_error:
            emit(result.model_dump(by_alias=True, exclude_none=True))
            raise RuntimeError("Live prerequisite failed; no data query was attempted.")
        payload = result.structured_content
        emit({"status": "pass", "check": name,
              "result": payload if name != "list_graph_templates" else {"templates": len(payload.get("data", []))}})
        if name == "get_usage":
            usage = payload["data"]
    # Explicit live mode makes one data request; --workflows adds two, paced to the plan.
    jobs = [("screen_events", {"query": "semiconductor capacity expansion", "days": 30, "limit": 3})]
    if workflows:
        jobs += [("screen_events", {"tickers": ["NVDA", "TSM"], "days": 30, "limit": 3}),
                 ("get_company_relationships", {"ticker": "NVDA", "role": "supplier", "limit": 3, "evidence_limit": 1})]
    if usage["today"]["remaining"] < len(jobs):
        raise RuntimeError("Insufficient remaining daily quota for the requested live checks.")
    pause = 60 / max(1, usage["limits"]["per_minute"]) + 1
    for index, (name, arguments) in enumerate(jobs):
        if index:
            emit({"check": "rate-limit pacing", "wait_seconds": round(pause, 1)})
            await asyncio.sleep(pause)
        result = await client.call_tool(name, arguments)
        emit({"check": name, "arguments": arguments, "response": result.model_dump(by_alias=True, exclude_none=True)})
        if result.is_error:
            raise RuntimeError("Live tool returned an error. No automatic retry was made.")
    emit({"status": "pass", "check": "live MCP/API round trips", "quota_bearing_requests": len(jobs),
          "note": "Empty data is valid coverage, not proof that relevant events or relationships do not exist."})


async def execute(args):
    if args.demo and args.remote:
        raise ValueError("--demo cannot be combined with --remote.")
    if args.demo and args.core:
        raise ValueError("--demo cannot be combined with --core.")
    if args.demo and getattr(args, "workflows", False):
        raise ValueError("--workflows is not supported with --demo; use --demo check --live.")
    async with AsyncExitStack() as stack:
        transport = server_parameters()
        if args.demo:
            http = await stack.enter_async_context(httpx2.AsyncClient(
                follow_redirects=False, trust_env=False, timeout=115))
            transport = streamable_http_client(API_ORIGIN + "/mcp/demo", http_client=http)
        elif args.remote:
            http = await stack.enter_async_context(httpx2.AsyncClient(
                headers={"X-API-Key": load_key()}, follow_redirects=False, trust_env=False, timeout=115))
            mcp_path = "/mcp/core" if args.core else "/mcp"
            transport = streamable_http_client(API_ORIGIN + mcp_path, http_client=http)
        client = await stack.enter_async_context(Client(transport, mode="legacy" if args.legacy else "auto", read_timeout_seconds=115))
        if args.command == "tools":
            result = await client.list_tools()
            emit(result.model_dump(by_alias=True, exclude_none=True) if args.schemas else
                 [{"name": t.name, "description": t.description} for t in result.tools])
        elif args.command == "call":
            arguments = json.loads(args.args_file.read_text() if args.args_file else args.args)
            result = await client.call_tool(args.tool, arguments)
            emit(result.model_dump(by_alias=True, exclude_none=True))
            return 1 if result.is_error else 0
        elif args.command == "resource":
            result = await client.read_resource(args.uri)
            emit(result.model_dump(by_alias=True, exclude_none=True))
        else:
            await check(client, live=args.live or args.workflows, workflows=args.workflows,
                        usage_only=args.remote and not args.demo and not (args.live or args.workflows),
                        core=args.core, demo=args.demo)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy", action="store_true", help="Test the older initialize-based MCP handshake")
    parser.add_argument("--demo", action="store_true", help="Connect to https://api.fincatch.io/mcp/demo without an API key (9 tools, 25 flagship tickers, 7-day lag)")
    parser.add_argument("--remote", action="store_true", help="Connect to https://api.fincatch.io/mcp with your environment/file key")
    parser.add_argument("--core", action="store_true", help="Use the curated 18-tool /mcp/core endpoint when combined with --remote")
    subs = parser.add_subparsers(dest="command", required=True)
    tool_list = subs.add_parser("tools", help="List tools; no API calls")
    tool_list.add_argument("--schemas", action="store_true")
    call = subs.add_parser("call", help="Call one tool; research tools consume API quota")
    call.add_argument("tool")
    group = call.add_mutually_exclusive_group()
    group.add_argument("--args", default="{}", help="JSON arguments; never include keys")
    group.add_argument("--args-file", type=Path)
    resource = subs.add_parser("resource")
    resource.add_argument("uri", choices=["fincatch://guide", "fincatch://graph-templates"])
    diagnostic = subs.add_parser("check", help="Local discovery by default; --remote also checks usage without research quota")
    diagnostic.add_argument("--live", action="store_true", help="Also check public API/key/usage and make ONE small data request")
    diagnostic.add_argument("--workflows", action="store_true", help="Run THREE live data requests for research, watchlist and relationships")
    args = parser.parse_args()
    try:
        code = asyncio.run(execute(args))
    except KeyboardInterrupt:
        code = 130
    except (ValueError, OSError, RuntimeError) as exc:
        print(redact(str(exc)), file=sys.stderr)
        code = 1
    except Exception:
        print("MCP connection failed. Check the server installation and stderr output above.", file=sys.stderr)
        code = 1
    sys.exit(code)


if __name__ == "__main__":
    main()
