# Claims MCP tools and managed connectors

`function_app.py` exposes a deterministic `ClaimsStatus` MCP tool and registers an Agent Framework `ClaimsChecklist` binding. `validate_mcp.py` invokes only the native tool and verifies synthetic claim `SYN-CLM-0042`; listing the agent binding is not an execution result. Start with [the notebook](../3-functions-mcp-and-connectors.ipynb) and [module guide](../../website/docs/workshop-guide/06-ship-and-operate/T6-08.md).

## Prepare the isolated runtime

From this folder:

```sh
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python --require-hashes -r requirements.txt
uv pip check --python .venv/bin/python
```

On Windows use `.venv\Scripts\python.exe`. Keep this separate from the main kernel: the durable binding needs `python-dateutil<3`. The module retains other shared pins through the adjacent `durable-agents/constraints.txt`. Core Tools 4 and a supported Python 3.13 host are also required ([Functions Python guide](https://learn.microsoft.com/azure/azure-functions/functions-reference-python)).

Use `FOUNDRY_PROJECT_ENDPOINT` and `AZURE_AI_MODEL_DEPLOYMENT_NAME=gpt-6.1-sol` from the repo `.env`. [The December 2026 project-route issue](https://github.com/Azure/azure-sdk-for-python/issues/49169) prevents using GPT 6.2 as the current workshop default. Agent credentials use DefaultAzureCredential; hosted deployment uses managed identity.

## Prepare storage and authorization

The AgentFunctionApp binding uses durable storage even though ClaimsStatus itself is stateless. Use a dedicated storage account with local authentication disabled. Configure [identity-based AzureWebJobsStorage](https://learn.microsoft.com/azure/azure-functions/functions-reference#connecting-to-host-storage-with-an-identity), including the account name or service URIs and required storage roles. Do not put connection strings or keys in settings. For development, a dedicated approved emulator is another route.

`host.json` sets `extensions.mcp.system.webhookAuthorizationLevel=Anonymous` to remove the function-key requirement. This **does not make an Azure deployment safe by itself**. Before Azure exposure, enable [built-in Entra MCP authorization](https://learn.microsoft.com/azure/app-service/configure-authentication-mcp), require authentication for every request, set unauthenticated behavior to HTTP 401, and restrict allowed audiences/clients. The app refuses Azure startup without `WEBSITE_AUTH_ENABLED=true`; the test client additionally reads ARM authsettingsV2 and rejects incorrect policy. Never use `x-functions-key` or a `code` parameter.

## Run with local storage

To reproduce the local test, install [Azurite](https://learn.microsoft.com/azure/storage/common/storage-use-azurite) 3.35.0 and Functions Core Tools 4.17.0. Start Azurite in a separate terminal using an empty temporary directory. Leave its three default ports free and keep it on loopback.

```sh
azurite --location "$(mktemp -d)" --disableTelemetry --skipApiVersionCheck
```

In a second shell, activate the isolated runtime in this folder. Set the following variables **only in that shell**. The development storage shortcut targets the local emulator. Azure hosting requires the identity-based settings above.

```sh
export FUNCTIONS_WORKER_RUNTIME=python
export AzureWebJobsStorage=UseDevelopmentStorage=true
export AzureWebJobsSecretStorageType=files
func start --port 7071
```

Check that the host lists both MCP triggers. Run notebook sections 1, 2 and 4 with the URL and interpreter below. Section 3 skips if no test connector is configured. After the test, stop the Functions host and Azurite with Ctrl+C, then discard the temporary emulator directory. Core Tools may download an extension bundle on first use.

## Test an endpoint

If using dedicated identity-based storage instead, start the host with the isolated runtime activated and the approved storage settings configured.

```sh
func start --port 7071
```

Set the following in the repo ignored `.env`:

```dotenv
X6_FUNCTIONS_PYTHON=<absolute-path-to-isolated-python>
X6_FUNCTIONS_MCP_URL=http://localhost:7071/runtime/webhooks/mcp
# For an Azure host, use its HTTPS azurewebsites.net endpoint and add:
X6_FUNCTIONS_RESOURCE_ID=<exact-Function-App-ARM-resource-ID>
X6_FUNCTIONS_TOKEN_SCOPE=api://<Entra-application-ID>/.default
```

Run `.venv/bin/python validate_mcp.py`. It must list both tools, call ClaimsStatus and return `awaiting_documents`, `missing=[repair_estimate]`, `payout_authorized=false`. Azure calls use AzureCliCredential bearer tokens. The ARM read needs Reader on that Function App. The remote hostname must match the configured resource, and redirects, URL credentials and query parameters are refused.

## Optional managed connector

Create an approved test Connector Namespace and Office365 connection, complete its tenant consent, and grant the caller invoke permission as the [connector SDK guide](https://github.com/Azure/connectors-python-sdk/tree/8626100e6fe94c894e412539136fdef7f0b1020f) describes. Set `X6_OFFICE365_CONNECTION_URL` to its HTTPS runtime URL. Run `connector_probe.py`; it returns only a category count, never mail content, and sends nothing. No connection means SKIP; a configured connection's error fails the run.

Hosted skill and GitHub Copilot bindings are separate Preview surfaces with their own entitlements. The sample implements the Agent Framework binding and documents those alternatives; it does not claim a Copilot binding ran.

## Cost, cleanup and source

For this repository, new app, storage and connector resources go only in `rg-agentic-ai-immersion-data`, tagged `project=agentic-ai-immersion`, `createdBy=agentbus`. Estimate selected region/SKU hosting, requests, storage, connector operations and model tokens before provisioning ([Functions pricing](https://azure.microsoft.com/pricing/details/functions/)). Use a 10-minute validation window and delete newly created resources and role assignments afterward, recording exact IDs and undo. Never delete shared resources or the resource group.

The native tool is stateless; MCP/HTTP/connector contexts close automatically. Stop the local Functions host. If you separately invoke ClaimsChecklist, remove its dedicated durable session/task-hub state before removing the owned storage account. This notebook does not invoke that binding or claim its state was cleaned up.

Code patterns come from the pinned [MIT agent binding sample](https://github.com/microsoft/agent-framework-durable-extension/tree/ec5c712f2a1652bd513d531bdf706bee12d5e159/python/samples/azure_functions/08_mcp_server) and [MIT connector SDK](https://github.com/Azure/connectors-python-sdk/tree/8626100e6fe94c894e412539136fdef7f0b1020f). Full licenses are retained in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
