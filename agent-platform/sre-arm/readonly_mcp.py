"""Read-only ARM MCP client for the synthetic payments incident exercise.

Original workshop code. API reference: Azure/Azure-Resource-Manager-MCP
2c11aef0dbd278768ab09aabc5242c1a4304b938 (MIT), plus Microsoft Learn.
No general-purpose tool invocation or Azure write route is exposed here.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
from uuid import UUID

ENDPOINT = "https://mcp.management.azure.com"
# AzureCliCredential translates /.default to the resource for az --resource.
# Appending /MCP.Access here would turn a delegated permission into an audience.
SCOPE = "api://22bfbae3-f4e7-485f-be43-8cee15065084/.default"
READ_TOOLS = frozenset({"execute_query"})


def incident_plan() -> dict:
    """Synthetic exercise proposal, never an SRE investigation result."""
    return {
        "incident": "SYNTHETIC-PAY-0042",
        "company": "Contoso Bank",
        "symptom": "Synthetic payment authorizations time out after a release",
        "hypothesis": "The new release may have changed the upstream timeout",
        "evidence_needed": ["Deployment change timeline", "Latency and error traces"],
        "delegation": {"team": "synthetic-card-processing", "mode": "read-only",
                       "request": "Check timeout and dependency errors; propose no writes"},
        "proposed_remediation": "Roll back to the last approved release after impact review",
        "approval": {"status": "pending", "owner": "Payments incident commander"},
        "executed": False,
    }


def inventory_query(resource_group: str) -> str:
    # The RG literal cannot introduce Kusto operators or broaden the query.
    if not re.fullmatch(r"[A-Za-z0-9_().-]{1,90}", resource_group):
        raise ValueError("Use a valid explicitly scoped resource group")
    return ("Resources | where resourceGroup =~ '" + resource_group + "' "
            "| summarize resourceCount=count() by type | order by type asc")


def query_arguments(tool, subscription: str, resource_group: str) -> dict:
    """Require an inspected preview schema; never guess new parameter names."""
    subscription = str(UUID(subscription))
    schema = tool.input_schema
    props = schema.get("properties", {})
    required = set(schema.get("required", []))
    if schema.get("type") == "object" and props.get("query", {}).get("type") == "string":
        query = inventory_query(resource_group)
        if (props.get("subscriptions", {}).get("type") == "array"
                and required <= {"query", "subscriptions"}):
            return {"query": query, "subscriptions": [subscription]}
        # The December preview exposes query/options only. Scope the aggregate
        # inside Resource Graph before grouping and never send an unknown field.
        if (set(props) == {"query", "options"} and required == {"query"}
                and props["options"].get("type") == ["object", "null"]
                and set(props["options"].get("properties", {})) == {"$top", "$skipToken", "resultFormat"}):
            return {"query": query.replace("Resources |", f"Resources | where subscriptionId =~ '{subscription}' |", 1)}
    raise RuntimeError("ARM MCP execute_query schema changed; inspect current tool schema")


async def inventory(credential, tenant: str, subscription: str, resource_group: str) -> dict:
    """Initialize, discover, and call only scoped execute_query; redact raw inventory."""
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client
    import httpx2

    UUID(tenant)
    UUID(subscription)
    inventory_query(resource_group)
    token = await asyncio.to_thread(credential.get_token, SCOPE, tenant_id=tenant)
    async with httpx2.AsyncClient(
        headers={"Authorization": "Bearer " + token.token},
        timeout=30, follow_redirects=False,
    ) as http:
        async with streamable_http_client(ENDPOINT, http_client=http) as (read, write):
            async with ClientSession(read, write, read_timeout_seconds=45) as session:
                await session.initialize()
                listed = await session.list_tools()
                tools = {t.name: t for t in listed.tools}
                if "execute_query" not in tools:
                    raise RuntimeError("ARM MCP preview does not expose execute_query")
                arguments = query_arguments(tools["execute_query"], subscription, resource_group)
                result = await session.call_tool("execute_query", arguments=arguments)
                if result.is_error:
                    raise RuntimeError("ARM MCP execute_query returned an error; inspect privately")
                content = [c.text for c in result.content if getattr(c, "type", None) == "text"]
                if not content and not result.structured_content:
                    raise AssertionError("ARM MCP returned no query content")
                return {"status": "PASS", "scope": "read-only ARM MCP query",
                        "tool": "execute_query", "toolCount": len(tools),
                        "queryHasExplicitResourceGroup": True,
                        "subscriptionCount": 1,
                        "scopeMethod": "subscriptions" if "subscriptions" in arguments else "subscriptionId predicate",
                        "responseContentPresent": True, "writes": 0}


def missing_configuration() -> list[str]:
    return [k for k in ("AZURE_TENANT_ID", "AZURE_SUBSCRIPTION_ID", "ARM_MCP_RESOURCE_GROUP")
            if not os.getenv(k)]


async def run_inventory() -> dict:
    from azure.identity import AzureCliCredential
    if missing_configuration():
        return {"status": "SKIP", "reason": "Missing " + ", ".join(missing_configuration())}
    tenant = os.environ["AZURE_TENANT_ID"]
    with AzureCliCredential(tenant_id=tenant, process_timeout=90) as credential:
        # Unexpected auth, protocol, schema and query errors must fail, not become PASS/SKIP.
        return await asyncio.wait_for(inventory(credential, tenant,
            os.environ["AZURE_SUBSCRIPTION_ID"], os.environ["ARM_MCP_RESOURCE_GROUP"]), timeout=180)


if __name__ == "__main__":
    from dotenv import find_dotenv, load_dotenv
    load_dotenv(find_dotenv())
    print(json.dumps(asyncio.run(run_inventory()), indent=2))
