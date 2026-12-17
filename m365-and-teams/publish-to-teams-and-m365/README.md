# T6-03: publish a wealth operations assistant

Contoso Bank's relationship managers need a synthetic portfolio-review checklist in Teams. This exercise publishes a **fresh hosted Activity agent at Shared scope**, verifies access in Teams, then removes the publication. The [SDK publication API](https://learn.microsoft.com/en-us/python/api/azure-ai-projects/azure.ai.projects.operations.agentsoperations?view=azure-python) exposes publish, defaults and unpublish methods. The distinction between Shared publication and a tenant autopilot is deliberate: the SDK does not support unpublishing a Tenant-scoped app through `unpublish_from_microsoft365`.

## Prepare

1. Run the workshop readiness check. T6-03 requires `RC-PYTHON`, `RC-PINS`, `RC-ENV`, `RC-AZURE-LOGIN`, `RC-FOUNDRY-ENDPOINT`, `RC-MODEL-CHAT`, `RC-RBAC`, `RC-PREVIEW` and `RC-M365-CONSENT`.
2. Use the root Python 3.13 environment with its hash lock. Sign in to the intended tenant with Azure CLI. No keys are used.
3. Deploy a **new**, workshop-owned Activity host named `aai-t603-<unique-suffix>`. Use the [current azd Activity/Teams host instructions](https://github.com/Azure/azure-dev/blob/0731af2666140468638c09fd2680a51f073c3aff/cli/azd/extensions/azure.ai.agents/README.md). Its definition must declare `activity` protocol `2.0.0` and its environment must contain `AZURE_AI_MODEL_DEPLOYMENT_NAME=gpt-6.1-sol` (or the current eligible deployment). The existing T6-01 Responses/Invocations sample is not an Activity implementation; do not just relabel it.
4. The tenant administrator verifies custom-app policy, publication permission and test-user access. These are separate from Foundry RBAC. See [Foundry publication and tenant setup](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/publish-copilot-virtual-network).
5. Add the configuration below to the ignored root `.env`. The endpoint and model keys already exist in the workshop template. Do not put identifiers or credentials in a public notebook.

```dotenv
M365_AGENT_NAME=aai-t603-<unique-suffix>
M365_AGENT_VERSION=<exact-deployed-version>
# Bot-based backend: the NEW workshop Bot, not an existing application's Bot.
M365_BOT_SERVICE_ARM_ID=<workshop-bot-arm-id>
# For an administrator-confirmed API backend only, omit the Bot ID and use:
# M365_API_BACKEND_CONFIRMED=1
```

## Run

From the repository root:

```powershell
python m365-and-teams/publish-to-teams-and-m365/publish_agent.py inspect
python m365-and-teams/publish-to-teams-and-m365/publish_agent.py publish
```

`inspect` returns `READ_ONLY_OK` or a clear missing-configuration `SKIP`. Errors in authentication, permissions, network or the target are errors. `publish` refuses a target that already has a title or Teams app ID, requires Activity 2.0.0 and the matching model configuration, and requests mention-only responses. It writes `.validation-run/T6-03-publication.json` before publication so an interrupted request has a recovery record. The receipt contains hashes of publication IDs; it is not a Teams invocation receipt.

Open the fresh agent's publication page in Foundry and follow its Teams installation link or app package flow. Ask:

> For fictional case SYN-W804, list the documents a relationship manager should review before a portfolio change. Do not execute anything.

Validate three separate things: publication returned both identifiers; an intended test user can install/open the app and receive a useful response; the response does not claim a trade or customer contact. Capture only the synthetic response and masked app identity. The helper sends no messages on its own.

## Advanced discussion: one blueprint, two teams

[Autopilot blueprints](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/autopilot-overview) add Microsoft 365 resource accounts, an accountable manager and per-instance resource grants. Sketch **Contoso Advisory North** and **Contoso Advisory South**, each with a different sponsor and synthetic document scope. Have participants identify who grants each instance access and how the instance is retired. Publishing a blueprint does not prove these two instances exist.

The [azd configuration reference](https://github.com/Azure/azure-dev/blob/0731af2666140468638c09fd2680a51f073c3aff/cli/azd/extensions/azure.ai.agents/README.md) documents `digitalWorkerType: m365`, Tenant scope and access boundaries. This is a tenant-admin extension, not performed by the Shared sample. Confirm the required Microsoft 365/Agent 365 preview entitlement and an admin-supported removal procedure first. Empty `optionalPermissionScopes` means platform defaults, not zero permission. Do not claim Slack or Python socket-mode support from this lesson; those paths are not implemented here.

## Cleanup and cost

```powershell
python m365-and-teams/publish-to-teams-and-m365/publish_agent.py cleanup
```

The helper matches the receipt to the exact endpoint, agent and version, refuses a changed scope, unpublishes the Shared app and checks that its identifiers are gone. Remove the test app from Teams. Stop/delete the separate Activity host, Bot and any new role assignment using their deployment receipts. Never delete a shared project, existing Bot, blueprint or team instance as cleanup.

If a publication call loses its response, the receipt contains the attempt but cannot establish the app's identity. Cleanup retains that receipt and refuses to delete an unverified app. In the project's publication view, compare the agent, publication time and audit history with the attempt. An administrator must resolve that ambiguous publication explicitly. Do not change the receipt to bypass the identity check. A new publish attempt is refused until the prior receipt is resolved.

Read-only inspection sends no model traffic and creates no billed resource. Hosted compute continues to bill while the separate host runs; model tokens, Bot usage and tenant licenses may add charges. Estimate the host SKU and test duration with the [Azure pricing calculator](https://azure.microsoft.com/pricing/calculator/) before provisioning, retain the estimate, use one short synthetic Teams exchange, and stop the test host immediately afterward. Tenant-scoped autopilot cleanup needs its administrator; this helper never treats Shared cleanup as proof of that path.

## References and attribution

- [Python SDK AgentsOperations](https://learn.microsoft.com/en-us/python/api/azure-ai-projects/azure.ai.projects.operations.agentsoperations?view=azure-python), version 2.12 API contract.
- [azd reference at immutable commit](https://github.com/Azure/azure-dev/blob/0731af2666140468638c09fd2680a51f073c3aff/cli/azd/extensions/azure.ai.agents/README.md), [MIT license](https://github.com/Azure/azure-dev/blob/0731af2666140468638c09fd2680a51f073c3aff/LICENSE). This original helper uses the documented API; it copies no third-party implementation.
- [Microsoft 365 publication](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/publish-copilot-virtual-network), [autopilot concepts](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/autopilot-overview).
