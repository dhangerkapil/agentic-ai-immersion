# Workshop readiness checks

Run readiness before choosing the workshop modules. The Python checker is the single implementation; the PowerShell entry point calls it with the same options. It uses read-only probes and does not deploy models, change roles, alter networking, submit training jobs or invoke chat models.

From the repository root, with the workshop Python environment active:

```powershell
.\.venv\Scripts\python.exe scripts/readiness/check_readiness.py --modules T1-01 T2-01
& ./scripts/Test-WorkshopReadiness.ps1 -Modules @('T1-01','T2-01')
```

On Linux or macOS, use `.venv/bin/python` for the Python command. The checker uses the selected interpreter when it checks Python and installed dependencies. A PowerShell caller can select it explicitly with `-PythonPath`.

The PowerShell parameter is an array. When running from another PowerShell session, use `-Modules @('T1-01','T2-01')`; pass a single module if launching with `pwsh -File` from a non-PowerShell shell.

A full run omits `--modules` or `-Modules`. Use `--timeout 90` / `-Timeout 90` to bound each external probe. Readiness uses the repository-root `.env` by default; `--env-file` / `-EnvFile` selects another local configuration file. Keep configuration files out of version control.

For a local configuration check without cloud probes:

```powershell
.\.venv\Scripts\python.exe scripts/readiness/check_readiness.py --offline
pwsh -NoProfile -File scripts/Test-WorkshopReadiness.ps1 -Offline
```

Offline results cannot establish cloud readiness. Checks that need live evidence remain `UNKNOWN` or `SKIP`, as their messages explain.

For a presentation using synthetic results:

```powershell
.\.venv\Scripts\python.exe scripts/readiness/check_readiness.py --demo
pwsh -NoProfile -File scripts/Test-WorkshopReadiness.ps1 -Demo
```

**Demo is synthetic.** It does not inspect the current environment and is never evidence that a module will run. The validation runner rejects demo results for real execution.

## Read the report

The default outputs are `.readiness/readiness.json` and `.readiness/readiness.html`. The output directory is local and git-ignored. Use `--output-dir` / `-OutputDirectory` to choose another local location. Review the HTML report before sharing it. Neither report should contain configuration values, tokens, account identifiers, full resource IDs or raw service errors.

| Status | Meaning | Effect on module execution |
| --- | --- | --- |
| PASS | The specific probe described by the check succeeded. | Satisfies this check only. |
| FAIL | The probe found a definite missing or incompatible prerequisite. | The validation runner skips the affected module and records the reason. |
| UNKNOWN | The probe could not establish readiness, for example because access, a network route or a service entitlement could not be verified. | The validation runner skips the affected module. |
| SKIP | The check was not performed for this scope or mode. | Does not satisfy a required prerequisite. |

A `PASS` for management-plane inspection does not prove a model invocation, Search query, telemetry ingestion, hosted deployment or cloud evaluation will succeed. Those operations are validated by the module itself. In particular, inspecting a storage firewall or reaching storage from the attendee's machine does not prove that a managed evaluation worker can write to it. `RC-STORAGE-NETWORK` remains `UNKNOWN` for restricted or unidentified storage network paths. A `PASS` for explicitly enabled public ingress with a default-allow firewall describes that configuration only; managed-worker access and Entra grants still need a separate live validation. The checker does not open networking to make it pass. See [Azure Storage network security](https://learn.microsoft.com/azure/storage/common/storage-network-security).

Role assignments are evidence about a scope and principal; effective access can still depend on conditions, propagation and network access. See [Azure role assignments](https://learn.microsoft.com/azure/role-based-access-control/role-assignments) and [Azure AI Foundry role-based access control](https://learn.microsoft.com/azure/ai-foundry/concepts/rbac-azure-ai-foundry). The checker must not present a local sign-in or a configured variable as proof of Microsoft 365 admin consent, a product license or a preview enrollment.

## Readiness IDs and module ownership

[readiness-mapping.json](../../website/data/readiness-mapping.json) is the contract between the checker, module authors and the validation runner. It contains `schemaVersion: 1` and a `checks` array. Each check has an `id`, `title`, `modules`, `description` and `remediation`. Each mapped module must exist in `website/data/modules/`.

The readiness notebook `T0-01` has no readiness prerequisites: it must remain runnable so an attendee can discover missing prerequisites. Module authors add the applicable check IDs to their own module JSON `requires` array and explain specialized prerequisites in the module page. The runner uses the union of that array and the central mapping; an empty transitional `requires` array does not bypass mapped prerequisites.

| IDs | Probe scope |
| --- | --- |
| RC-PYTHON, RC-PINS | Selected interpreter and all applicable installed lock-pinned package versions. |
| RC-ENV, RC-AZURE-LOGIN | Required configuration and intended Azure CLI subscription/tenant. |
| RC-FOUNDRY-ENDPOINT, RC-RBAC | Authenticated Foundry agent listing and scoped role evidence. |
| RC-MODEL-CHAT, RC-MODEL-EMBEDDING, RC-MODEL-ROUTER | Exact deployment/underlying-model name match, model family/version policy and provisioning state, without inference traffic. |
| RC-REGION-QUOTA | Regional quota inspection; specific model/SKU capacity still matters. |
| RC-SEARCH, RC-STORAGE-NETWORK, RC-APP-INSIGHTS | Search, connected storage network configuration and telemetry prerequisites. |
| RC-PREVIEW | Module-specific preview availability; a feature flag alone is insufficient. |
| RC-DOCKER, RC-REDIS | Local container and Redis prerequisites. |
| RC-APIM, RC-FABRIC, RC-M365-CONSENT | Optional gateway, Fabric and Microsoft 365 requirements. |
| RC-SQL, RC-HORIZONDB, RC-COSMOS, RC-CONTENT-UNDERSTANDING | Optional data-service configuration and feature prerequisites. |
| RC-GITHUB-COPILOT, RC-LOCAL-MODEL | Copilot entitlement and local-model prerequisites. |
| RC-AKS, RC-FUNCTIONS | Optional deployment-platform requirements. |
| RC-SPEECH, RC-COMPUTER-USE, RC-BROWSER | Optional voice and dedicated automation environments. |
| RC-ENTRA-AGENT, RC-RFT | Optional identity and training prerequisites. |

The mapping groups prerequisites at module level. A module containing several notebooks may therefore require prerequisites used by only one of those notebooks, such as Redis in `T2-11` or file-search storage in `T1-10`. Consult the module page when planning an individual exercise. Specialized models, API features, database permissions and admin consent remain explicit module validations; a successful general chat-deployment check does not validate them.

If the CLI cannot list agents or Search indexes after the account check succeeds, readiness retries that read with the workshop SDK and AzureCliCredential scoped to the verified tenant. The report identifies a successful retry. If both reads fail, the result remains UNKNOWN. Shared CLI defaults stay unchanged.

For Azure SQL, set AZURE_SQL_SERVER to the server hostname ending in .database.windows.net. For Cosmos DB, supply COSMOS_ENDPOINT and COSMOS_RESOURCE_GROUP as shown in the environment template. Readiness looks up the corresponding resource names in Azure Resource Manager. A successful lookup confirms the resource state only. Check database access separately from an authorized network.

The report JSON has this outer shape:

```json
{
  "schemaVersion": 1,
  "mode": "live",
  "generatedAt": "2026-12-15T00:00:00Z",
  "checks": [
    {
      "id": "RC-STORAGE-NETWORK",
      "status": "UNKNOWN",
      "message": "Managed-service storage access has not been established.",
      "modules": ["T4-02"]
    }
  ],
  "summary": {}
}
```

This fragment illustrates the contract; it is not live evidence. Do not edit a report to force a check to `PASS`. Resolve the prerequisite and regenerate the report. Real notebook validation uses fresh live results and keeps `SKIP` separate from `PASS` and `FAIL`.

## Model policy and cached readiness

Primary chat roles use GPT 6.1 or later. Readiness requires `AZURE_AI_MODEL_DEPLOYMENT_NAME`, `FOUNDRY_MODEL` and `AZURE_OPENAI_CHAT_DEPLOYMENT_NAME`; it also checks configured light/agentic roles. Optional router tiers must satisfy the same GPT floor. A `model-router` deployment cannot establish this model floor because the actual model pool is not proved by its name. The checker compares each configured deployment with its ARM `properties.model.name`; aliases, missing metadata and older model families cannot pass.

The interim default for every GPT role is `gpt-6.1-sol`. **Known issue (2026-12-15):** GPT 6.2 project Responses can return empty output ([public issue](https://github.com/Azure/azure-sdk-for-python/issues/49169)). Switch back only after a live project-route probe returns non-empty text; a management-plane readiness PASS does not establish that result.

Configured Claude roles must use Claude 5.5 or later and an explicit `CLAUDE_PROJECT_ENDPOINT`. The GPT route is never substituted. Local role validation does not prove Claude deployment availability or invocation access; Claude modules verify their separate route live. Protected proxy deployment names are rejected. Embedding models are validated separately as the current `text-embedding` family, with `text-embedding-3-large` as the default.

`RC-ENV` and `RC-MODEL-*` results carry a model-policy version and a SHA-256 configuration fingerprint. The fingerprint covers selected model names and route identity settings; it excludes credentials, tokens and connection strings, and reports never contain the raw inputs. Before every real execution item, the runner compares those receipts with the current effective repository-root `.env` and inherited settings. A missing, older-policy or mismatched receipt skips affected modules and asks you to rerun readiness. Synthetic dry runs and the readiness bootstrap do not require model receipts. This check does not attest notebook source, prove live inference, or protect against someone deliberately editing a report.

## Optional configuration and conservative results

APIM, Functions, AKS, Cosmos DB and SQL use authenticated, scoped Azure Resource Manager reads. A ready resource state can pass that narrow prerequisite; data-plane access, product features, licensing and module-specific settings still need notebook validation. Docker checks engine health and Redis uses PING. The remaining optional-service checks inspect setup presence only and leave service access or entitlement `UNKNOWN`, so those prerequisites continue to skip automated execution. The checker does not accept a manual `PASS` override.

| Check | Configuration inspected |
| --- | --- |
| RC-APIM | APIM_SERVICE_NAME |
| RC-FABRIC | FABRIC_WORKSPACE_ID |
| RC-M365-CONSENT | M365_TENANT_ID |
| RC-SQL | AZURE_SQL_SERVER |
| RC-HORIZONDB | HORIZONDB_ENDPOINT |
| RC-COSMOS | COSMOS_ACCOUNT_NAME |
| RC-CONTENT-UNDERSTANDING | AZURE_CONTENT_UNDERSTANDING_ENDPOINT |
| RC-AKS | AKS_CLUSTER_NAME |
| RC-FUNCTIONS | AZURE_FUNCTION_APP_NAME |
| RC-SPEECH | AZURE_SPEECH_ENDPOINT |
| RC-REDIS | REDIS_URL, or REDIS_CONNECTION_STRING, using redis:// or rediss:// |

For the five Azure resource probes, use an ARM resource name rather than a URL. The resource group comes from `<KEY>_RESOURCE_GROUP` (for example, `APIM_SERVICE_NAME_RESOURCE_GROUP`), falling back to `AZURE_RESOURCE_GROUP`. All reads use the configured subscription and require the matching Azure sign-in. They never obtain AKS credentials or update a resource.

Copilot, Foundry Local, computer use, browser automation, Entra agent identity, RFT and preview availability require separate verification and return `UNKNOWN`. A general preview prerequisite cannot establish entitlement for every feature.

The checker exits 0 for a synthetic demo or when every selected prerequisite passes, 1 when a selected check is FAIL, UNKNOWN or SKIP, and 2 when input or report generation fails. An exit of 0 for T0-01 reflects that the readiness module has no prerequisites; it does not certify the rest of the workshop.

## Validation runner time limits

In scripts/run-workshop-validation.ps1, -Timeout is the notebook **per-cell** limit (900 seconds by default). The entire notebook command, including imports, kernel startup and every cell, must also finish within Timeout + StartupTimeout + 30 seconds: 1110 seconds with the defaults. Several individually valid cells can exceed this total and produce FAIL. -StartupTimeout defaults to 180 seconds and bounds kernel startup. Hosted tests and pytest use a total command limit of Timeout + 30 seconds. A timeout is not a cleanup receipt; follow the module cleanup instructions after an interrupted live run.
