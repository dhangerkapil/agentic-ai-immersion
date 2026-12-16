# Microsoft 365 and Teams electives

These modules take a reviewed financial-services agent into collaboration tools. Use synthetic cases, a dedicated development target, Microsoft Entra authentication and a named owner for cleanup.

| Module | Start here | What runs | Prerequisites |
|---|---|---|---|
| T6-03 Publish to Teams and Microsoft 365 | [Notebook](1-publish-to-teams-and-m365.ipynb), [publication guide](publish-to-teams-and-m365/README.md) | Read-only preflight, then explicit Shared publication and receipt-bound cleanup | A new Activity host, tenant app policy/consent and publication rights |
| T6-11 Copilot Studio CLI | [CLI guide](copilot-studio-cli/README.md) | Check, create, register, deploy, publish and one bounded synthetic query | .NET 10, preview CLI, a nonproduction Power Platform environment, license/credits, verified current model |

Install the root Python hash lock in the Python 3.13 workshop environment for T6-03. No new Python packages are required. The Microsoft 365 elective prerequisite is `RC-M365-CONSENT`; its readiness result checks configuration only. Follow each guide to verify service access. A local check or SKIP is not a tenant publication pass.

Chat deployments must be GPT 6.1 or later. The Foundry example reads `AZURE_AI_MODEL_DEPLOYMENT_NAME` from the ignored root `.env`; the interim default is `gpt-6.1-sol`. As of 2026-12-16, keep that default until a live GPT 6.2 project-route probe returns non-empty output ([known issue](https://github.com/Azure/azure-sdk-for-python/issues/49169)). Copilot Studio uses its own model settings; inspect the selected model before the live test.

The workshop scripts are original code, using the public SDK/CLI contracts linked in each module. The azd configuration reference is MIT-licensed at commit `0731af2666140468638c09fd2680a51f073c3aff`; no sample implementation or dependency pins were copied from the Ignite labs.
