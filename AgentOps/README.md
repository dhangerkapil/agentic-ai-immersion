# 🛠️ AgentOps — GitOps for a Foundry Hosted Agent

[← Back to main README](../README.md)

A complete, **GitOps + GitHub Actions** delivery example for a Microsoft Foundry **hosted
agent** — an FSI **Employee Benefits Concierge**. Every artefact that affects the agent
(prompt, config, tools, infra) is version-controlled, reviewed in a pull request, and
deployed by automation. No one deploys from their laptop.

> **Scope:** a **single-project (dev)** deploy pipeline, with **test/prod promotion
> documented as a reference**. Status: the code-deploy, rollback and hosted smoke paths are
> unit-tested offline, and a live run on 2026-12-15 (in an earlier workshop project, with a model
> older than the workshop's model floor) reached an active version, routed 100% of
> traffic to it and passed the hosted smoke test. On that run's host the SDK upload was reset, so the
> identical multipart request was sent with `curl`. A tool-free rerun with `gpt-6.1-sol` on the primary workshop project (same `curl` upload) passed the same steps later that day, and
> the GitHub workflows themselves were not run.

> Known issue (2026-12-15): GPT 6.2 models can return empty output through the Foundry project Responses route that hosted agents use ([azure-sdk-for-python #49169](https://github.com/Azure/azure-sdk-for-python/issues/49169)), so the interim default is `gpt-6.1-sol` (GA version 2026-09-29), read from `.env`.

## Why GitOps for agents?

Prompts drift, tools change, models get upgraded — each can alter behaviour silently.
Treating the agent definition as source code gives you review gates, automated validation,
traceable deployments, and a rollback path.

## Repository structure

```
AgentOps/
├── src/
│   ├── agents/      agent.py + agent_config.json   (entry point + versioned settings)
│   ├── prompts/     system.txt + instructions.txt  (prompts as reviewable files)
│   └── tools/       toolbox_config.py              (versioned Foundry Toolbox, "toolbox-as-code")
├── tests/           unit / integration / smoke
├── infra/           main.bicep + environments/{dev,test,prod}.parameters.json
├── scripts/         validate_agent.py + deploy_agent.py (code deploy / rollback) + smoke_test.py
├── .github/         workflows/{validate,build-deploy,rollback}.yml + CODEOWNERS
├── Dockerfile       (optional: local container run; CI uses code deploy)
└── docs/architecture.md
```

## Pipeline (commit → production)

1. **validate.yml** (on PR) — validate config + prompts, run unit tests.
2. **build-deploy.yml** (on merge) — publish the versioned toolbox, **code-deploy** the agent to **dev** with
   `scripts/deploy_agent.py deploy` (`agents.create_version_from_code(...)` with a `HostedAgentDefinition`:
   runtime `python_3_13`, remote build, protocol `responses` **2.0.0**), wait until the remote build reports the
   version **active**, route 100% of traffic to it with `agents.update_details(...)`, then run a **hosted** smoke
   test (`deploy_agent.py smoke` calls the agent's own endpoint). A failed build leaves routing unchanged. No image
   and no container registry.
3. Promotion to **test** then **prod** runs the same steps against each environment's project behind GitHub
   **Environment approval gates** (reference job in `build-deploy.yml`).
4. **rollback.yml** (manual) — `scripts/deploy_agent.py rollback --version <n>` routes all traffic back to an
   existing known-good version that is **active** (`update_details`). Versions are never deleted, so nothing is rebuilt.

> **Activating the workflows:** they live here for self-containment. GitHub Actions only runs
> workflows from the **repository root** `.github/workflows/`. To run this pipeline, either use
> `AgentOps/` as its own repository, or copy these workflows to the repo root and set the
> required secrets/variables below.

## Run locally

```bash
# from AgentOps/, with the workshop venv active
cp .env.example .env                  # once: sets TOOLBOX_NAME=benefits-concierge-tools (root .env names the advisor's Toolbox)
# edit .env: replace the placeholder FOUNDRY_PROJECT_ENDPOINT with your project endpoint
#            (it wins over the root .env, so the placeholder would otherwise be used)
python scripts/validate_agent.py     # config + prompt validation (offline)
pytest tests/unit -v                  # unit tests (offline)
python src/tools/toolbox_config.py    # publish the Toolbox named in TOOLBOX_NAME (skip for a tool-free run)
python scripts/smoke_test.py          # LOCAL: builds the agent in-process + one live model turn (needs az login)
python scripts/deploy_agent.py deploy # code-deploy a new version, wait for active, route 100% to it
python scripts/deploy_agent.py smoke  # HOSTED: one request to the deployed agent endpoint (needs az login)
```

Every entry point reads `AgentOps/.env` first and then the workshop root `.env` for anything still unset, so
the Toolbox you publish is the one the agent uses. `deploy_agent.py` prints the `TOOLBOX_NAME` it resolved.
The agent connects to the Toolbox named in `TOOLBOX_NAME` (the sample `.env.example` sets
`benefits-concierge-tools`), so publish it before `smoke_test.py` or a deploy. For a tool-free run, set an explicit empty value
(`TOOLBOX_NAME=`) in `AgentOps/.env`, clear any shell value, and skip the Toolbox publish: deleting the
line is not enough, because the root `.env` value (`benefits-advisor-tools`) would then be used.

The `infra/environments/*.parameters.json` files are placeholders: set `foundryAccountName` to your own
Foundry account, in a region that offers `gpt-6.1-sol` (the workshop uses eastus; `main.bicep` deploys version 2026-09-29 as DataZoneStandard).

Run the container locally: `pip install -r requirements.txt && python src/agents/agent.py`
(serves the Responses protocol on port 8088).

## Activate the pipeline (first time)

GitHub Actions only runs workflows from the **repository root** `.github/workflows/`, so these ship in `AgentOps/.github/workflows/` for self-containment and must be activated once:

```bash
# 1. Copy the workflows to the repo root so Actions picks them up
cp AgentOps/.github/workflows/*.yml .github/workflows/

# 2. Set up OIDC federated login (no stored passwords): create an Entra app +
#    federated credential for this repo. Guide:
#    https://learn.microsoft.com/azure/developer/github/connect-from-azure-openid-connect

# 3. Add repo secrets + variables: Settings -> Secrets and variables -> Actions (see table below)
# 4. Open a PR  -> validate.yml runs; merge -> build-deploy.yml deploys to dev;
#    approve the environment gate to promote test -> prod; rollback.yml is manual.
```

## Required CI secrets & variables (to activate the pipeline)

| Kind | Name | Purpose |
|------|------|---------|
| Secret | `AZURE_CLIENT_ID` / `AZURE_TENANT_ID` / `AZURE_SUBSCRIPTION_ID` | OIDC federated login (no stored passwords) |
| Variable | `FOUNDRY_PROJECT_ENDPOINT` (set per GitHub Environment: dev / test / prod) | Target Foundry project endpoint |
| Variable | `AZURE_AI_MODEL_DEPLOYMENT_NAME`, `TOOLBOX_NAME` (optional) | Model deployment and versioned toolbox name |

The deploying identity needs the **Azure AI User** role on the project.

The agent uses **managed identity / Entra** at runtime (no API keys). Secrets, if any, come from
**Azure Key Vault**.

## 🧭 Troubleshooting

| Issue | Solution |
|-------|----------|
| **401 / 403 on smoke test** | Role propagation — the **Foundry User** role takes **5–15 min**. Wait, then retry. See [setup-permissions](../README.md#step-6-required-azure-rbac-roles--storage-access). |
| **`az login` needed** | `python scripts/smoke_test.py` runs a live turn — sign in with `az login` first. |
| **Workflows don't trigger** | Actions only run from the **repo-root** `.github/workflows/`; copy them up (see above) and set the secrets/variables. |

## 📚 Learn more
- [OIDC from GitHub to Azure](https://learn.microsoft.com/azure/developer/github/connect-from-azure-openid-connect)
- [Deploy a hosted agent from code](https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent)
- [OpenGitOps principles](https://opengitops.dev/)
