"""Zero-key quickstart against the live FinCatch /mcp/demo Streamable HTTP server."""
import asyncio
import json

import httpx2
from mcp.client import Client
from mcp.client.streamable_http import streamable_http_client

DEMO_URL = "https://api.fincatch.io/mcp/demo"


def _payload(result) -> dict:
    if result.structured_content is not None:
        return result.structured_content
    return json.loads(result.content[0].text)


async def main() -> None:
    async with httpx2.AsyncClient(follow_redirects=False, trust_env=False, timeout=60) as http:
        transport = streamable_http_client(DEMO_URL, http_client=http)
        async with Client(transport, read_timeout_seconds=60) as client:
            tools = (await client.list_tools()).tools
            print(f"Connected to {DEMO_URL} ({len(tools)} tools, no API key required):")
            print("  " + ", ".join(t.name for t in tools))

            brief_res = await client.call_tool("get_company_brief", {"ticker": "NVDA"})
            if brief_res.is_error:
                raise RuntimeError(f"get_company_brief failed: {_payload(brief_res)}")
            brief = _payload(brief_res)
            data = brief.get("data") or {}
            profile = data.get("profile") or {}
            forces = data.get("forces") or {}
            print(f"\n=== {profile.get('ticker', 'NVDA')} — {profile.get('name', 'Unknown')} ===")
            print(f"Industry: {profile.get('industry')} / {profile.get('sub_industry')}")
            for side in ("bullish", "bearish"):
                items = forces.get(side) or []
                print(f"\nTop {side} forces ({len(items)}):")
                for item in items[:2]:
                    print(f"  - [{item.get('published_at', 'n/a')}] {item.get('summary', '')}")

            rel_res = await client.call_tool(
                "get_company_relationships",
                {"ticker": "NVDA", "role": "supplier", "limit": 5, "evidence_limit": 1},
            )
            if rel_res.is_error:
                raise RuntimeError(f"get_company_relationships failed: {_payload(rel_res)}")
            rels = (_payload(rel_res).get("data") or {}).get("relationships") or []
            print(f"\n=== Top Suppliers for NVDA ({len(rels)}) ===")
            for rel in rels:
                ev = (rel.get("evidence") or [{}])[0]
                print(
                    f"  - {rel.get('ticker')} ({rel.get('name')}): "
                    f"{rel.get('relationship_count')} observations | "
                    f"context={ev.get('context')!r} | "
                    f"last_ev={ev.get('published_at', 'n/a')} | {ev.get('source_url', 'n/a')}"
                )


if __name__ == "__main__":
    asyncio.run(main())
