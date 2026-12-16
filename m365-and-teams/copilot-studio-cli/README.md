# T6-11: author and publish a Copilot Studio agent with the CLI

Create a Fabrikam Insurance intake assistant from reviewable local instructions. Deploy a draft, publish it to a dedicated development environment, run a synthetic claim check and delete the workshop agent. Local authoring and live runtime are different: [the CLI edits local files, while deployment, evaluations and conversations use cloud services](https://learn.microsoft.com/en-us/copilot/managed-runtime/developer/agents/cli/).

**Preview.** Validated API documentation date: 2026-12-05. A CLI presence check is not a live deployment or publication pass. This module has no recorded live tenant publication yet.

## Prerequisites

- Readiness: `RC-PYTHON`, `RC-PINS`, `RC-PREVIEW`, `RC-M365-CONSENT`. The last check does not prove license or environment access.
- [.NET 10 SDK](https://dotnet.microsoft.com/download/dotnet/10.0), which includes .NET and ASP.NET Core 10; Windows or macOS. Python is only used by the workshop readiness tooling.
- A work/school account with create, publish and invoke rights in a **dedicated nonproduction Power Platform environment**, Copilot Studio access and sufficient Copilot Credits ([requirements](https://learn.microsoft.com/en-us/microsoft-copilot-studio/requirements-licensing-subscriptions)). Azure subscription ownership is not those rights.
- Confirm a GPT 6.1 or later model is available in this agent's Copilot Studio model settings before running it. If the service cannot offer that model, skip live invocation. Foundry's `.env` deployment does not select the Copilot Studio model.
- Use [claims-instructions.md](claims-instructions.md) and [cases.json](cases.json), both synthetic. No connectors are required or enabled.

## Install and inspect

The [documented package](https://www.nuget.org/packages/Microsoft.Agents.Hosting.Cli/0.2.238-beta) is pinned for this workshop. Keep the returned version with the run evidence.

```powershell
dotnet tool install --global Microsoft.Agents.Hosting.Cli --version 0.2.238-beta
msagent --version
msagent --help
msagent auth create --name immersion-workshop --tenant '<intended-tenant>' --cloud Public --deviceCode
msagent auth status
msagent env list
```

For the pinned CLI 0.2.238-beta, `Public` selects the public cloud. The installed `auth create --help` uses `--deviceCode`. Learn's older `auth login --cloud prod` syntax is rejected by this version. Select the dedicated nonproduction environment. The CLI does not provision one. [Authentication status only reads saved sign-in details; `env list` tests service access](https://learn.microsoft.com/en-us/copilot/managed-runtime/developer/agents/cli/authenticate). Reuse the existing account when available. Use `auth list` to check profile names before creating one. Never replace or clear another profile. Check the installed help because preview commands change.

Set these session variables to verified values (or pass `-EnvironmentId` and `-VerifiedModel`). They are nonsecret configuration; keep actual tenant IDs in local evidence only.

```powershell
$env:COPILOT_STUDIO_ENVIRONMENT_ID = '<dedicated-development-environment-id>'
$env:COPILOT_STUDIO_VERIFIED_MODEL = 'gpt-6.1-sol' # only after checking the actual agent setting
```

## Create, review and deploy

Run one step at a time from the repo root:

```powershell
pwsh -File m365-and-teams/copilot-studio-cli/workshop.ps1 -Step Check
pwsh -File m365-and-teams/copilot-studio-cli/workshop.ps1 -Step Create
pwsh -File m365-and-teams/copilot-studio-cli/workshop.ps1 -Step Register
pwsh -File m365-and-teams/copilot-studio-cli/workshop.ps1 -Step Deploy
```

`Create` calls `msagent agent create --agent-type MCSAgent`: it creates local files **and a managed-agent record**, so it is not a dry run. The new workspace is under `.validation-run/T6-11-claims`. The script saves an intent receipt before the request and the exact returned JSON after success. Keep its actual workspace path and cloud record ID. `Register` saves a local `dev` deployment target. `Deploy` uploads a cloud draft ([quickstart](https://learn.microsoft.com/en-us/copilot/managed-runtime/developer/agents/cli/quickstart)). If interrupted, inspect the prior result before rerunning; the script refuses to overwrite an existing project or creation intent, and later steps require a matching successful creation receipt.

Open the generated workspace. Review `settings.mcs.yml`, particularly `configuration.agentSettings.instructions.segments`. Check the instructions, tools, connections and target environment. The wrapper records the SHA256 of `.config/agent.config.json` after each successful change. A later step refuses to continue if that target file has changed. Inspect and reconcile an interrupted operation before retrying. The test command also asserts the destination environment. In Copilot Studio, open the same environment and configure an eligible model before testing. Prompt instructions cannot select the service model.

## Publish and validate

```powershell
pwsh -File m365-and-teams/copilot-studio-cli/workshop.ps1 -Step Publish
pwsh -File m365-and-teams/copilot-studio-cli/workshop.ps1 -Step Test
```

`Publish` uses `msagent agent deploy --publish`. Confirm the published agent and intended user access in the portal. `Test` uses `msagent test ask --plain --non-interactive` for one synthetic case and requires the configured current-model confirmation. It checks the case reference, missing photos, authorized-adjuster statement and absence of two prohibited claims. Those narrow assertions are not a complete safety evaluation; read the answer. The second case in `cases.json` is a facilitator-led challenge to review manually or use in a subsequent service evaluation ([live query semantics](https://learn.microsoft.com/en-us/copilot/managed-runtime/developer/agents/cli/live-testing)).

## Release review without a tenant

Use the [Copilot Studio documentation](https://learn.microsoft.com/microsoft-copilot-studio/) and the [deployment lifecycle](https://learn.microsoft.com/en-us/copilot/managed-runtime/developer/agents/cli/deploy) to review the two cases in `cases.json` with a facilitator. Record these decisions in the workshop tracker.

| Decision | Evidence to request before release |
|---|---|
| Which agent and workflow belong in the release? | Identify the Git revision, the matching development target and the previous revision to restore. |
| Who may share or invoke the agent? | Name an owner, the intended adjusters and the permitted scope of any agent account. |
| Can one claim affect another? | Have the facilitator check the second case for facts carried over from the first. Specify which memory must be cleared. |
| Can the assistant choose a model or delegate to another agent? | Record the selected model and any allowed handoff. Keep automatic selection and agent-to-agent connections out of this run unless their outcomes can be verified. |

This review produces a release checklist. The CLI sample exercises one agent and one target. It does not configure a Git-backed release, publish a workflow, grant sharing rights or enable memory.

## Cleanup, troubleshooting and cost

```powershell
pwsh -File m365-and-teams/copilot-studio-cli/workshop.ps1 -Step CleanupHelp
```

Use the actual create/deploy receipt and `msagent agent delete --help` for the installed CLI to identify the exact workshop target. Version 0.2.238-beta supports `msagent agent delete --project '<recorded-project-path>' --agent-name 'Fabrikam Claims Workshop' --deployment-name workshop-dev --json`. Inspect its name/environment first, then delete only that owned target through the command or Copilot Studio agent menu. Never add `--all-resources`: it also deletes dependent flows, prompts, connection references and custom connectors. Confirm the cloud agent and managed-agent record are removed; deleting local files alone is insufficient. Remove local workspace/receipts after reconciliation. Do not remove shared connections or the environment itself.

A missing CLI/environment produces `SKIP`. Authorization, deployment and assertion failures are errors. For a missing environment, check tenant, API ring and permissions; selecting an environment does not retarget existing projects or deployment records. On an expired session, reauthenticate to the same tenant. Never enable an unprotected token cache to make an unattended run pass ([CLI troubleshooting](https://learn.microsoft.com/en-us/copilot/managed-runtime/developer/agents/cli/troubleshoot)).

Plan for the environment's license and [Copilot Credits consumption](https://learn.microsoft.com/en-us/microsoft-copilot-studio/requirements-messages-management). There is no universal dollar estimate: obtain the tenant's current rate and allocate a maximum of two short synthetic queries for this exercise; create no connectors, workflows or recurring triggers. Stop on unexpected credit use. Portal/model verification and cleanup remain mandatory even when local assertions pass.

## References

- [CLI quickstart](https://learn.microsoft.com/en-us/copilot/managed-runtime/developer/agents/cli/quickstart), [command reference](https://learn.microsoft.com/en-us/copilot/managed-runtime/developer/agents/cli/command-reference), [deployment lifecycle](https://learn.microsoft.com/en-us/copilot/managed-runtime/developer/agents/cli/deploy).
- [CLI repository](https://github.com/microsoft/AgentHosting.Cli), [pinned NuGet package](https://www.nuget.org/packages/Microsoft.Agents.Hosting.Cli/0.2.238-beta). The workshop script is original code based on the public command contract, not copied CLI implementation.
