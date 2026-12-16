# Read-only payments incident triage

T6-09 pairs a synthetic incident review with a scoped [ARM MCP query](https://learn.microsoft.com/azure/azure-resource-manager/management/azure-resource-manager-mcp-tools). It does not deploy an SRE Agent or execute remediation.

Open `../4-sre-agent-and-arm-mcp.ipynb` with the root Python 3.13 environment. Set `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` and `ARM_MCP_RESOURCE_GROUP` in the ignored root `.env`. Run `python agent-platform/sre-arm/readonly_mcp.py` from the repository root for the query alone.

ARM MCP uses delegated `MCP.Access` consent for its resource application. A management-plane token is insufficient. Follow the [supported-client quickstart](https://learn.microsoft.com/azure/azure-resource-manager/management/azure-resource-manager-mcp-quickstart) or [public-client OAuth setup](https://learn.microsoft.com/azure/azure-resource-manager/management/azure-resource-manager-mcp-other-clients). Prefer PKCE; do not put client secrets or access tokens in `.env`, notebook cells, source control or evidence. Azure CLI credential acquisition works only when this client is consented for that scope. Otherwise use the documented supported client and record the entitlement limitation.

The sample accepts only `execute_query`, validates its runtime input schema, supplies one subscription, and generates an aggregate query for exactly the configured resource group. It fails on preview schema changes and query errors. Results reveal resource type counts, not payment records. No model is invoked.

An existing SRE Agent can be inspected using the [SRE CLI](https://github.com/microsoft/sre-agent/tree/b082f3cf75174d8830fdb1c32506111db57c9bc9/cli): `az sre agent show --subscription <subscription> --resource-group <agent-rg> --name <agent-name>`. This only checks the resource; it does not prove an investigation, A2A delegation or Teams integration. In its portal chat, explicitly request a read-only investigation and Review mode. Keep the proposed mitigation pending for the incident commander. See the [public A2A recipe](https://github.com/microsoft/sre-agent/tree/b082f3cf75174d8830fdb1c32506111db57c9bc9/sreagent-templates/recipes/caldova-platform-azmon-lawappinsights-a2a) for a separately provisioned environment.

This module has no deployment or cleanup bill. An existing SRE Agent may incur ongoing charges, and connected telemetry has its own retention/ingestion cost. Use the [SRE Agent pricing page](https://azure.microsoft.com/pricing/details/sre-agent/) before creating one outside this exercise. Close the MCP client and clear outputs after use.

Original workshop implementation based on documented APIs. References: Microsoft `sre-agent` commit `b082f3cf75174d8830fdb1c32506111db57c9bc9` (MIT); Azure `Azure-Resource-Manager-MCP` commit `2c11aef0dbd278768ab09aabc5242c1a4304b938` (MIT). No third-party implementation copied.
