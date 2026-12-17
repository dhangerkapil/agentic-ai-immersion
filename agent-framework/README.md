# 🤖 Microsoft Agent Framework Samples

[← Back to main README](../README.md)

Practical notebooks for building agents, workflows, memory, middleware and observability with **synthetic financial-services scenarios**. Use the repository's pinned Agent Framework core **1.27.0**, Foundry **2.0.0** and Python **3.13** environment.

> 🧭 **New here?** Complete the [main README setup](../README.md#-getting-started) (venv, `az login`, repo-root `.env`, permissions) first — then come back.

## Table of Contents

1. [Overview](#overview)
2. [Prerequisites](#prerequisites)
3. [Environment Setup](#environment-setup)
4. [Running the Notebooks](#running-the-notebooks)
5. [Repository Guide](#repository-guide)
6. [Suggested Learning Path](#suggested-learning-path)
7. [Troubleshooting](#troubleshooting)
8. [Additional Resources](#additional-resources)

## Overview

The Microsoft Agent Framework is the next generation of tooling from the Semantic Kernel and AutoGen teams. It provides a unified programming model for building intelligent agents, multi-agent workflows, and connected tools in both Python and .NET. These samples showcase core scenarios ranging from single-agent chat to advanced orchestration with state management, custom memory, and telemetry.

All notebooks use fictional banking, lending, insurance or investment examples. Tools and generated data demonstrate the programming pattern; they do not make real transfers, trades or credit decisions.

Core and Foundry integrations have stable releases; some integrations and service features remain preview. Check each notebook and [module page](../website/docs/workshop-guide/) for its feature status. See the [core 1.27.0](https://pypi.org/project/agent-framework-core/1.27.0/) and [Foundry 2.0.0](https://pypi.org/project/agent-framework-foundry/2.0.0/) releases.

## Prerequisites

| Requirement | Details |
|-------------|---------|
| **Python** | 3.13 (use the repo-root virtual environment and `agentic-ai-immersion` kernel) |
| **Azure Subscription** | Access to Microsoft Foundry |
| **Azure CLI** | 2.60+ with active `az login` session |
| **Optional** | Redis (distributed threads), Application Insights (telemetry) |

## Environment Setup

1. **Install packages** — From the repository root, use `python -m pip install --require-hashes -r requirements.txt`. The lock installs explicit integration packages. Do not replace it with the roll-up package or change individual pins for a lesson.

2. **Configure environment variables** — the notebooks read `.env` from the **repository root** (one level up). Copy `../.env.example` to `../.env` and fill in your Azure resources — no per-folder `.env` is needed:
   - `FOUNDRY_PROJECT_ENDPOINT` — Your Microsoft Foundry project endpoint
   - `FOUNDRY_MODEL` — The deployed chat-model name used by Foundry examples
   - `AZURE_OPENAI_ENDPOINT` — Your Azure OpenAI endpoint
   - `AZURE_OPENAI_CHAT_DEPLOYMENT_NAME` — GPT 6.1 or later deployment; the interim default is `gpt-6.1-sol`
   - Additional variables as needed: `AZURE_AI_SEARCH_ENDPOINT`, Redis connection strings
   - These notebooks use Entra ID (`az login` and `AzureCliCredential`); do not add API keys

3. **Verify authentication** — Run `az account show` to confirm the intended tenant and subscription. Run the [readiness check](../scripts/Test-WorkshopReadiness.ps1) and resolve the checks named by your module.

Deployment names equal model names and come from the repo-root `.env`. All five GPT roles in `.env.example` use `gpt-6.1-sol`. Optional Claude lessons require Claude 5.5 or later (default `claude-sonnet-5-5`) and their own `CLAUDE_PROJECT_ENDPOINT` and `CLAUDE_MODEL_DEPLOYMENT_NAME` settings.

Known issue (2026-12-15): GPT 6.2 models can return empty output through the Foundry project Responses route ([azure-sdk-for-python #49169](https://github.com/Azure/azure-sdk-for-python/issues/49169)). Keep their deployments, and switch back only after a recorded live project-route probe returns nonempty output.

## Running the Notebooks

1. Activate your Python virtual environment.
2. Open the notebook you want to explore and execute the cells in order.
3. Run from a fresh kernel through **Validate** and **Cleanup**. Assertions check the lesson's behavior; printed model text alone is not a pass. Model requests consume deployment tokens and quota.
4. Preserve an explicit SKIP or failure when a required service is unavailable. Redis needs a reachable Redis instance; tracing needs the configured telemetry destination. Do not mark a skipped lesson as validated.

---

## Repository Guide

### 📁 `agents/`

Single-agent patterns for Azure AI. See [agents/README.md](agents/README.md) for details.

| # | Notebook | Description |
|---|----------|-------------|
| 1 | `1-azure-ai-basic.ipynb` | Basic agent usage with automatic lifecycle management |
| 2 | `2-azure-ai-with-explicit-settings.ipynb` | Creating agents with explicit configuration |
| 3 | `3-azure-ai-with-existing-ai-agent.ipynb` | Reusing a named Foundry agent version |
| 4 | `4-azure-ai-with-function-tools.ipynb` | Function tool integration patterns |
| 5 | `5-azure-ai-with-code-interpreter.ipynb` | Python code execution capabilities |
| 6 | `6-azure-ai-with-file-search.ipynb` | Document-based question answering |
| 7 | `7-azure-ai-with-web-search.ipynb` | Web search through the public tool factory |
| 8 | `8-azure-ai-with-hosted-mcp.ipynb` | Remote MCP tool and approval handling |
| 9 | `9-azure-ai-with-existing-multi-turn-thread.ipynb` | Managing multi-turn agent sessions |

**Learning Path**: 1 (Basic) → 2 (Explicit Settings) → 4 (Function Tools) → 5 (Code Interpreter) → 7 (Web Search) → 8 (MCP)

---

### 📁 `skills/`

Agent Skills demonstrate file-based and code-defined skill patterns. See the notebook for details.

| Notebook | Use Case | Key Concepts |
|----------|----------|--------------|
| `1-agent-with-skills.ipynb` | **FSI Credit Risk + Compliance** | File-based skills, code-defined skills, explicit SkillsProvider approvals |

---

### 📁 `context-providers/`

Memory and context management with business use cases. See [context-providers/README.md](context-providers/README.md) for details.

| Notebook | Use Case | Key Concepts |
|----------|----------|--------------|
| `1-simple-context-provider.ipynb` | **Customer Profile Collection** | Custom context provider, structured data extraction |
| `2-azure-ai-search-context-agentic.ipynb` | **Application Review** | Azure AI Search, RAG, multi-hop reasoning |

**Learning Path**: Simple Context Provider → Azure AI Search RAG

---

### 📁 `threads/`

Conversation threading and persistence with business use cases. See [threads/README.md](threads/README.md) for details.

| Notebook | Use Case | Key Concepts |
|----------|----------|--------------|
| `1-custom-chat-message-store-thread.ipynb` | **Compliance Audit Trail** | Custom HistoryProvider |
| `2-redis-chat-message-store-thread.ipynb` | **Distributed Customer Sessions** | Redis history scoped by application and session |
| `3-suspend-resume-thread.ipynb` | **Request Processing** | AgentSession serialization and resume |

**Learning Path**: Custom Store → Suspend/Resume → Redis Store

---

### 📁 `middleware/`

Interception patterns for agents and workflows with business use cases. See [middleware/README.md](middleware/README.md) for details.

| Notebook | Use Case |
|----------|----------|
| `1-agent-and-run-level-middleware.ipynb` | Agent-level vs run-level middleware |
| `2-function-based-middleware.ipynb` | Function-based patterns |
| `3-class-based-middleware.ipynb` | Class-based inheritance |
| `4-decorator-middleware.ipynb` | **Portfolio Rebalancing** |
| `5-chat-middleware.ipynb` | **Customer Service Filtering** |
| `6-exception-handling-with-middleware.ipynb` | **Data Recovery** |
| `7-middleware-termination.ipynb` | **Compliance Screening** |
| `8-override-result-with-middleware.ipynb` | **Data Enrichment** |
| `9-shared-state-middleware.ipynb` | **Audit Trail** |

**Learning Path**: Agent/Run Level → Function-based → Class-based → Decorators → Chat → Exception Handling → Termination → Result Override → Shared State

---

### 📁 `observability/`

Operational telemetry with business use cases. See [observability/README.md](observability/README.md) for details.

| Notebook | Use Case | Key Concepts |
|----------|----------|--------------|
| `1-agent-with-foundry-tracing.ipynb` | **Execution Monitoring** | Explicit telemetry setup and custom spans |
| `2-azure-ai-agent-observability.ipynb` | **Customer Service Monitoring** | FoundryChatClient with explicit instrumentation |
| `3-workflow-observability.ipynb` | **Processing Pipeline** | Multi-stage tracing with invoke_workflow spans |

**Learning Path**: Foundry Tracing → Agent Observability → Workflow Observability

---

### 📁 `workflows/`

Graph-based orchestration with business use cases. See [workflows/README.md](workflows/README.md) for details.

| # | Notebook | Use Case | Pattern |
|---|----------|----------|---------|
| 1 | `1-azure-ai-agents-streaming.ipynb` | **Real-time Data Updates** | Streaming |
| 2 | `2-azure-chat-agents-streaming.ipynb` | **Customer Support Chat** | Streaming |
| 3 | `3-sequential-agents-loan-application.ipynb` | **Application Processing** | Sequential pipeline |
| 4 | `4-sequential-custom-executors-compliance.ipynb` | **Advisory with Compliance** | Custom executors |
| 5 | `5-credit-limit-with-human-input.ipynb` | **Approval Workflow** | Human-in-the-loop |
| 6 | `6-workflow-as-agent-human-in-the-loop-transaction-review.ipynb` | **High-Value Authorization** | Workflow-as-agent + escalation |
| 7 | `7-magentic-compliance-review-with-human-input.ipynb` | **Plan Compliance Review** | Magentic + Human approval |
| 8 | `8-magentic-investment-research.ipynb` | **Multi-Agent Research** | Magentic multi-agent |
| 9 | `9-workflow-as-agent-reflection-pattern.ipynb` | **Communication Quality** | Reflection pattern |

**Learning Path**: Streaming → Sequential → Human-in-the-loop → Magentic → Reflection

---

## Suggested Learning Path

| Step | Focus | Notebooks |
|------|-------|-----------|
| 1 | **Foundations** | `agents/azure-ai-agents/1-azure-ai-basic.ipynb` → `2-azure-ai-with-explicit-settings.ipynb` |
| 2 | **Persistence** | `threads/` notebooks — message storage and resume patterns |
| 3 | **Memory** | `context-providers/` — profile collection and RAG with Azure AI Search |
| 4 | **Tooling** | `agents/azure-ai-agents/4-azure-ai-with-function-tools.ipynb` → 8 (MCP integration) |
| 5 | **Workflows** | `workflows/` — 1-2 (streaming) → 3-4 (sequential) → 5-7 (human-in-the-loop) → 8 (Magentic) → 9 (Reflection) |
| 6 | **Observability** | `observability/` — tracing with Azure Monitor and Application Insights |
| 7 | **Middleware** | `middleware/` — interception patterns for enterprise applications |

## Troubleshooting

| Issue | Solution |
|-------|----------|
| **401 / 403 (Unauthorized / Forbidden)** | Check the tenant, endpoint, selected identity and scoped role assignments. A permission or network-policy failure needs its own diagnosis; it is not proof of delayed RBAC propagation. |
| **Authentication failures** | Re-run `az login` and confirm Azure AI permissions |
| **Missing environment variables** | Verify the **repo-root** `.env` mirrors the keys called out in notebook setup cells |
| **Package import errors** | Install the hashed root lock in the same Python 3.13 interpreter as the selected Jupyter kernel |
| **Redis connectivity** | Update connection string and confirm service is reachable |
| **Application Insights delay** | Telemetry can take a few minutes; use Live Metrics Stream for real-time debugging |

## Additional Resources

- [Agent Framework Documentation](https://learn.microsoft.com/en-us/agent-framework/overview/agent-framework-overview)
- [Agent Framework GitHub](https://github.com/microsoft/agent-framework)
- [Azure AI Services](https://learn.microsoft.com/azure/ai-services/)
- [Azure Monitor OpenTelemetry](https://learn.microsoft.com/en-us/azure/azure-monitor/app/opentelemetry-overview)

Keep the lock and notebooks together when updating versions. Clear notebook outputs before contributing changes; never commit credentials or real customer data.
