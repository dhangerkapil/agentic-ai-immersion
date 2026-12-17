# Agentic AI Immersion

[![Python](https://img.shields.io/badge/Python-3.13-3b6ea5?style=flat-square)](https://www.python.org)
[![azure-ai-projects](https://img.shields.io/badge/azure--ai--projects-2.12.0-3b6ea5?style=flat-square)](https://pypi.org/project/azure-ai-projects/)
[![Agent Framework](https://img.shields.io/badge/agent--framework--core-1.27.0-6b5b95?style=flat-square)](https://github.com/microsoft/agent-framework)
[![License](https://img.shields.io/badge/License-MIT-6c757d?style=flat-square)](LICENSE)

A hands-on workshop where you build, evaluate, secure and ship AI agents for financial services on Microsoft Foundry, with the Foundry SDK and Microsoft Agent Framework.

> Community workshop. Not an official Microsoft product. The companies, customers and data in every scenario are fictional.

## Start here

The workshop has two parts, like other hub-and-guide workshops: a **hub site** where you plan and track your progress, and a **workshop guide** with one page per module. This repository holds the notebooks and code that each module page walks you through.

| You want to | Go to |
|---|---|
| See what the workshop covers and choose a path | [Hub site](https://dhangerkapil.github.io/agentic-ai-immersion/) |
| Prepare, run the day, and build your roadmap | [Plan](https://dhangerkapil.github.io/agentic-ai-immersion/plan) |
| Check your environment before day one | [Readiness check (T0-01)](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/foundations/t0-01) |
| Track module status and notes in your browser | [Workshop tracker](https://dhangerkapil.github.io/agentic-ai-immersion/workshop) |
| Follow the steps, run the notebooks, facilitate | [Workshop guide](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide) |
| See which Ignite 2026 announcements map to which module | [Ignite 2026 coverage](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/ignite-2026-coverage) |
| Get answers | [FAQ](https://dhangerkapil.github.io/agentic-ai-immersion/docs/faq/general) |

The site is built from [`website/`](website/README.md) and published to GitHub Pages from `main`. To preview it locally (for example while editing a page): `cd website; npm ci; npm start`, then open `http://localhost:3000/agentic-ai-immersion/`. The guide pages are also readable as Markdown under [`website/docs/workshop-guide/`](website/docs/workshop-guide/).

## Quick start

1. **Get the code and a Python 3.13 environment.** The fastest route is the dev container: open the repo in VS Code and choose **Dev Containers: Reopen in Container** ([`.devcontainer/`](.devcontainer/)). For a local setup:

   ```powershell
   git clone https://github.com/dhangerkapil/agentic-ai-immersion.git
   cd agentic-ai-immersion
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate
   pip install --require-hashes -r requirements.txt
   ```

   The lock file pins every package with hashes. Do not install `agent-framework` 1.26.1 or 1.26.2 ([GHSA-764m-3ppc-5m73](https://github.com/advisories/GHSA-764m-3ppc-5m73)).

2. **Sign in with Entra ID.** `az login --tenant <your-tenant-id>`. Notebooks use your `az login` session through `AzureCliCredential`; hosted code uses a managed identity. The workshop uses no API keys.

3. **Configure.** Copy [`.env.example`](.env.example) to `.env` and fill in the required sections (identity, Foundry project, model roles). Optional keys left blank make their lesson print SKIP instead of failing.

4. **Run the readiness check.** It reports which modules your environment can run, and what to fix.

   ```powershell
   pwsh -File scripts/Test-WorkshopReadiness.ps1            # live, read-only checks
   pwsh -File scripts/Test-WorkshopReadiness.ps1 -Offline   # configuration only
   pwsh -File scripts/Test-WorkshopReadiness.ps1 -Demo      # synthetic sample report
   ```

   Or open [`foundations/0-readiness-check.ipynb`](foundations/0-readiness-check.ipynb). Copy unresolved items into the tracker.

5. **Start the first module.** Open [T1-01 Basics](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/build-agents-and-tools/t1-01) and its notebook [`azure-ai-agents/1-basics.ipynb`](azure-ai-agents/1-basics.ipynb).

## Prerequisites

- **Azure:** a subscription where you can create or use a Microsoft Foundry account and project, with model deployments for the roles below. Electives need extra resources (Azure AI Search, Azure SQL, Cosmos DB, Application Insights); each module page lists what it needs under **Requires**, and the readiness check verifies it.
- **Tools:** Python 3.13, Azure CLI, Git, VS Code with the Jupyter extension, PowerShell 7 (`pwsh`). Node.js 20 or later only if you build the site. Some T6 modules need extra CLIs; their pages say which.
- **Roles (Entra RBAC).** [`scripts/setup-permissions.ps1`](scripts/setup-permissions.ps1) assigns the core set idempotently. Foundry roles use the `Microsoft.CognitiveServices/accounts/<account>` scope.

  | Role | Assignee | Resource | Why |
  |---|---|---|---|
  | Foundry User | You **and** the project managed identity | Foundry account | Build agents. SDK- or CLI-created projects don't grant it to the project identity automatically, the most common cause of `ProjectMIUnauthorized`. |
  | Cognitive Services OpenAI User | You, project identity, Search identity | Foundry account | Call chat and embedding deployments |
  | Cognitive Services User | Project identity and Search identity | Foundry account | Foundry IQ agentic retrieval |
  | Storage Blob Data Contributor | You | Project storage account (standard setup) | File search uploads |
  | Search Index Data Contributor, Search Index Data Reader, Search Service Contributor | You | Azure AI Search | Create and query indexes and knowledge bases |
  | Search Index Data Reader | Project identity | Azure AI Search | Agent runtime access to knowledge bases |

## Models

Every chat or reasoning model in this workshop is **GPT 6.1 or later** or **Claude 5.5 or later**. Deployment names equal model names, and code reads them from `.env`:

| Role | `.env` key | Default |
|---|---|---|
| Default chat | `AZURE_AI_MODEL_DEPLOYMENT_NAME` (and `FOUNDRY_MODEL` for Agent Framework) | `gpt-6.1-sol` |
| Lighter tasks | `AZURE_AI_LIGHT_MODEL_DEPLOYMENT_NAME` | `gpt-6.1-sol` |
| Coding and agentic | `AZURE_AI_AGENTIC_MODEL_DEPLOYMENT_NAME` | `gpt-6.1-sol` |
| Claude | `CLAUDE_MODEL_DEPLOYMENT_NAME` on `CLAUDE_PROJECT_ENDPOINT` | `claude-sonnet-5-5` |
| Embeddings | `EMBEDDING_MODEL_DEPLOYMENT_NAME` | `text-embedding-3-large` |

> **Known issue (2026-12-15):** GPT 6.2 Sol and Astra can return empty output through the Foundry project Responses route that agents use ([azure-sdk-for-python #49169](https://github.com/Azure/azure-sdk-for-python/issues/49169)). Until a project-route test of 6.2 returns output, every GPT role defaults to `gpt-6.1-sol`. Then the default becomes `gpt-6.2-sol` and the agentic role `gpt-6.2-astra`.

## Tracks

Nine tracks, T0 to T8. Counts and hours cover available modules and come from [`website/data/`](website/data/); planned modules are listed in the guide but have no lesson yet. Each module page shows its tier (Core, Elective or Demo), status (GA or Preview), level, time and the date it was last validated.

| Track | What you do | Modules (available / planned) | Core · Elective · Demo | Hours |
|---|---|---|---|---|
| [T0 · Foundations and readiness](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/foundations) | Check the environment, the pins and the permissions before day one. | 2 / 0 | 1 · 1 · 0 | 1.0 |
| [T1 · Build agents and tools](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/build-agents-and-tools) | Create agents with the Foundry SDK and Agent Framework, and give them tools: code, files, web, search and MCP. | 8 / 4 | 7 · 1 · 0 | 5.7 |
| [T2 · Knowledge, memory and context](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/knowledge-memory-context) | Ground agents in cited knowledge, memory and enterprise data without leaking customer data. | 7 / 5 | 5 · 2 · 0 | 4.2 |
| [T3 · Orchestrate and connect](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/orchestrate-and-connect) | Combine agents with toolboxes, A2A, workflows, routines and external agents. | 6 / 0 | 5 · 1 · 0 | 4.3 |
| [T4 · Evaluate, observe and improve](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/evaluate-observe-improve) | Trace, evaluate, red-team and optimize agents before a risk committee signs them off. | 7 / 0 | 7 · 0 · 0 | 4.3 |
| [T5 · Secure and govern](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/secure-and-govern) | Guardrails, agent identity, gateways, tool policy, egress control and audit for regulated workloads. | 9 / 0 | 4 · 4 · 1 | 5.7 |
| [T6 · Ship and operate](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/ship-and-operate) | Deploy hosted agents, run CI/CD with evaluation gates, control cost and operate in production. | 11 / 0 | 4 · 6 · 1 | 5.3 |
| [T7 · Models and multimodal](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/models-and-multimodal) | Pick, route, fine-tune and run models, including voice and local models. | 5 / 2 | 2 · 3 · 0 | 2.5 |
| [T8 · Bring your own use case](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/bring-your-own-use-case) | Turn what you learned into a First / Then / Next roadmap for your own FSI use case. | 1 / 0 | 1 · 0 · 0 | 0.5 |
| **Total** | | **56 / 11** | | **33.5** |

New to the workshop? Run the **Core** modules of T0, T1 and T4 first, then pick electives by role. The [Plan page](https://dhangerkapil.github.io/agentic-ai-immersion/plan) suggests 1-day, 2-day and 3-to-4-day paths.

## Repository layout

| Folder | What's in it | Main tracks |
|---|---|---|
| [`foundations/`](foundations/) | Readiness check notebook, setup | T0 |
| [`azure-ai-agents/`](azure-ai-agents/) | Foundry SDK agents: basics, tools, file and web search, AI Search, MCP, Foundry IQ, memory, routines, A2A, model router | T1, T2, T3, T7 |
| [`agent-framework/`](agent-framework/) | Microsoft Agent Framework: agents, context providers, skills, middleware, threads, workflows, observability | T1, T2, T3, T5 |
| [`knowledge-and-data/`](knowledge-and-data/) | Content Understanding, Azure SQL and Cosmos DB hybrid search | T2 |
| [`observability-and-evaluations/`](observability-and-evaluations/) | Tracing, evaluation, red teaming, simulation, scheduled evaluation, insights, FinOps | T4 |
| [`security-and-governance/`](security-and-governance/) | Guardrails, Entra agent ID, AI gateway, tool policy, audit | T5 |
| [`hosted-agents/`](hosted-agents/) | Hosted agents (Invocations and Responses protocols), egress control, BYO AKS readiness | T6, T5 |
| [`AgentOps/`](AgentOps/) | GitOps for agents: CI/CD with evaluation gates, Bicep, tests | T6 |
| [`agent-platform/`](agent-platform/) | Sandboxes, durable agents, Functions MCP and connectors, SRE and ARM MCP | T6 |
| [`m365-and-teams/`](m365-and-teams/) | Publish to Teams and Microsoft 365, Copilot Studio CLI | T6 |
| [`models-and-multimodal/`](models-and-multimodal/) | Decision models, model bake-off, reinforcement fine-tuning, voice | T7 |
| [`byouc/`](byouc/) | Bring your own use case: spec template and prompts | T8 |
| [`scripts/`](scripts/) | Readiness check, permissions, validation runner, coverage check, datasheet | All |
| [`website/`](website/) | Hub site and workshop guide (Docusaurus) | All |

## Bring your own use case

T8 turns what you learned into a **First / Then / Next** roadmap for your own FSI use case. Fill in [`byouc/Agentic_UseCase_Spec.md`](byouc/Agentic_UseCase_Spec.md), follow [`byouc/README.md`](byouc/README.md), and use the tracker's report page to export your roadmap. [`USE-CASES.md`](USE-CASES.md) maps sample FSI use cases to modules.

## Troubleshooting

| Symptom | Fix |
|---|---|
| A module fails on a missing setting or role | Run the readiness check for that module: `pwsh -File scripts/Test-WorkshopReadiness.ps1 -Modules <module ID>`. |
| `ProjectMIUnauthorized` | Grant **Foundry User** to the project managed identity (see Prerequisites). |
| Token for the wrong tenant | Set `AZURE_TENANT_ID` in `.env` and run `az login --tenant <id>`. |
| Kernel not found in VS Code | `python -m ipykernel install --user --name agentic-ai-immersion`, then reload VS Code. |
| A lesson prints SKIP | An optional prerequisite is blank in `.env`. The module page's **Before you start** says what to set. |

Each module page has its own **Troubleshooting & cleanup** section, with cost and quota notes. See also the [FAQ](https://dhangerkapil.github.io/agentic-ai-immersion/docs/faq/general) and the [instructor FAQ](https://dhangerkapil.github.io/agentic-ai-immersion/docs/faq/instructor).

## Contributing, changes and license

- [`CONTRIBUTING.md`](CONTRIBUTING.md): how to add a module with the scaffold script, and the checks to run.
- [`CHANGELOG.md`](CHANGELOG.md): release notes, including known limitations.
- [`WORKSHOP-VALIDATION-REPORT.md`](WORKSHOP-VALIDATION-REPORT.md): the latest validation run.
- [MIT License](LICENSE).
