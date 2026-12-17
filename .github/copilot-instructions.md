# Copilot Instructions for Agentic AI Immersion Day

## Project Overview

This is a hands-on workshop repository for building AI agents for financial services with Microsoft Foundry. It has nine tracks (T0–T8): foundations, agents and tools, knowledge and memory, orchestration, evaluation and observability, security and governance, shipping and operating (hosted agents, AgentOps, M365), models and multimodal, and bring your own use case. Module metadata lives in `website/data/modules/*.json`; each module page in `website/docs/workshop-guide/` renders its header from that JSON.

### Repository Structure

```
foundations/                    # T0 readiness check notebook
azure-ai-agents/                # Foundry SDK agents (basics, tools, search, MCP, IQ, memory, routines, A2A, model router)
agent-framework/                # Microsoft Agent Framework (agents, context providers, skills, middleware, threads, workflows, observability)
knowledge-and-data/             # Content Understanding, Azure SQL / Cosmos DB hybrid search
observability-and-evaluations/  # Tracing, evaluation, red teaming, simulation, FinOps
security-and-governance/        # Guardrails, Entra agent ID, AI gateway, tool policy, audit
hosted-agents/                  # Hosted agents (Invocations / Responses protocols), egress control
AgentOps/                       # GitOps for agents: CI/CD with evaluation gates
agent-platform/                 # Sandboxes, durable agents, Functions MCP, SRE/ARM MCP
m365-and-teams/                 # Publish to Teams and Microsoft 365, Copilot Studio CLI
models-and-multimodal/          # Decision models, bake-off, RFT, voice
byouc/                          # Bring Your Own Use Case templates
scripts/                        # Readiness check, permissions, validation runner, datasheet
website/                        # Docusaurus hub site and workshop guide
```

### Key SDK Packages (Python)

| Package | Purpose |
|---------|---------|
| `azure-ai-projects[voice]` 2.12.0 | **Entry point** — `AIProjectClient`: agents (`project_client.agents.create_version` with `PromptAgentDefinition`), `get_openai_client(agent_name=...)`, evals, connections |
| `azure-ai-evaluation` 1.18.12 | Agent evaluation, red-teaming, quality metrics |
| `azure-search-documents` 12.1.0 | Azure AI Search SDK for vector/hybrid/agentic retrieval |
| `azure-identity` 1.27.1 | Entra ID credentials (`AzureCliCredential`, `DefaultAzureCredential`) |
| `agent-framework-core` 1.27.0 | Microsoft Agent Framework core (`Agent`, tools, middleware, sessions) |
| `agent-framework-foundry` 2.0.0 | `FoundryChatClient` for Foundry projects (`from agent_framework.foundry import FoundryChatClient`) |
| `agent-framework-orchestrations` 1.4.2 | Sequential, concurrent, magentic and handoff workflows |

Versions are pinned with hashes in `requirements.txt`; install with `pip install --require-hashes -r requirements.txt`. Never use `agent-framework` 1.26.1 or 1.26.2 (GHSA-764m-3ppc-5m73).

### Authentication Pattern

Entra ID only, never API keys. Pick the credential by where the code runs:

- **Notebooks** (run after `az login`): synchronous `AzureCliCredential`, with the tenant from `.env`. Load the repo-root `.env` first.
- **Hosted code** (hosted agents, AgentOps, Functions, durable workers): `DefaultAzureCredential` or `ManagedIdentityCredential`.

Notebook setup with the Foundry SDK (`azure-ai-agents/1-basics.ipynb`):

```python
import os

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import PromptAgentDefinition
from azure.identity import AzureCliCredential
from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv())

credential = AzureCliCredential(process_timeout=120, tenant_id=os.environ.get("AZURE_TENANT_ID"))
project_client = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=credential)

agent = project_client.agents.create_version(
    agent_name="contoso-advisor",
    definition=PromptAgentDefinition(
        model=os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"],
        instructions="You are a Contoso Bank advisor.",
    ),
)
openai_client = project_client.get_openai_client(agent_name=agent.name)
```

Notebook setup with Agent Framework (`agent-framework/agents/azure-ai-agents/1-azure-ai-basic.ipynb`):

```python
import os

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from azure.identity import AzureCliCredential
from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv())

credential = AzureCliCredential(process_timeout=90, tenant_id=os.environ.get("AZURE_TENANT_ID"))
client = FoundryChatClient(
    credential=credential,
    project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
    model=os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"],
)
agent = Agent(client=client, name="ContosoBankAdvisor", instructions="You are a Contoso Bank advisor.")
```

Other current patterns, each shown in a notebook:

| Pattern | Where |
|---------|-------|
| `FoundryAgent(project_endpoint=..., agent_name=...)` to use an existing Foundry agent from Agent Framework | `agent-framework/agents/azure-ai-agents/3-azure-ai-with-existing-ai-agent.ipynb` |
| `client.get_mcp_tool(name=..., url=...)` for hosted MCP (`mcp` 2.x is pinned) | `agent-framework/agents/azure-ai-agents/8-azure-ai-with-hosted-mcp.ipynb` |
| `FoundryToolbox(credential)` from `agent_framework_foundry_hosting` in hosted agents | `hosted-agents/benefits-advisor-responses/main.py`, `AgentOps/src/agents/agent.py` |
| `project_client.toolboxes.create_version(...)` with `MCPTool` | `azure-ai-agents/20-toolboxes.ipynb` |
| `project_client.skills.create(...)` (project skills) | `azure-ai-agents/19-copilot-harness-prompt-agent.ipynb` |
| `project_client.evaluators.create_version(...)` (custom evaluators) | `observability-and-evaluations/7-evaluators-rubrics-decision-judge.ipynb` |

Use `.beta.*` only where the SDK still has it.

### Environment Variables

All config is in `.env` at the repo root. Key variables:
- `FOUNDRY_PROJECT_ENDPOINT` — Foundry project endpoint
- `AZURE_AI_MODEL_DEPLOYMENT_NAME` / `FOUNDRY_MODEL` — default chat model (`gpt-6.1-sol`)
- `AZURE_AI_LIGHT_MODEL_DEPLOYMENT_NAME`, `AZURE_AI_AGENTIC_MODEL_DEPLOYMENT_NAME` — light and agentic roles (`gpt-6.1-sol`)
- `CLAUDE_PROJECT_ENDPOINT` / `CLAUDE_MODEL_DEPLOYMENT_NAME` — Claude role (`claude-sonnet-5-5`)
- `AZURE_AI_SEARCH_ENDPOINT` — AI Search config
- `FOUNDRY_MCP_CONNECTION_ID` — MCP server connection

Model floor: GPT 6.1 or later, Claude 5.5 or later. Never hardcode a model name; read it from `.env`. GPT 6.2 stays off the defaults until the empty-output issue on the project Responses route ([azure-sdk-for-python #49169](https://github.com/Azure/azure-sdk-for-python/issues/49169)) is fixed. See `.env.example` for every key.

## ⚠️ Fresh Information First

**Azure SDKs and Foundry APIs change constantly. Never work with stale knowledge.**

Before implementing anything with Azure/Foundry SDKs:

1. **Search official docs first** — Use the Microsoft Docs MCP (`microsoft-docs`) to get current API signatures, parameters, and patterns
2. **Verify SDK versions** — Check `pip show <package>` for installed versions; APIs differ between versions
3. **Don't trust cached knowledge** — Your training data is outdated. The SDK you "know" may have breaking changes.

**If you skip this step and use outdated patterns, you will produce broken code.**

---

## Core Principles

Apply these principles to every task.

### 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

- State assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them — don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

### 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- If you write 200 lines and it could be 50, rewrite it.

**The test:** Would a senior engineer say this is overcomplicated? If yes, simplify.

### 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it — don't delete it.
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

**The test:** Every changed line should trace directly to the user's request.

### 4. Goal-Driven Execution (TDD)

**Define success criteria. Loop until verified.**

| Instead of... | Transform to... |
|---------------|-----------------|
| "Add validation" | "Write tests for invalid inputs, then make them pass" |
| "Fix the bug" | "Write a test that reproduces it, then make it pass" |
| "Refactor X" | "Ensure tests pass before and after" |

---

## Installed Skills

Skills are domain-specific knowledge packages. Each has a `SKILL.md` with YAML frontmatter for discovery.

### Foundry Skills (`.github/plugins/azure-skills/skills/`)

| Skill | Purpose | Maps To |
|-------|---------|---------|
| `microsoft-foundry` | **Orchestrator** — routes intent to sub-skills | All Foundry notebooks |
| `foundry-hosted-agents` | Build/deploy containerized agents | `hosted-agents/` |
| `foundry-toolboxes` | Intent-based Toolboxes (MCP, AI Search, Code Interpreter) | Tool integration |
| `foundry-workflows` | Multi-agent orchestration & Connected Agents | `agent-framework/workflows/` |
| `foundry-iq-knowledge-bases` | Agentic retrieval pipelines | `azure-ai-agents/8-foundry-IQ-agents.ipynb` |
| `foundry-memory` | Long-term memory across sessions | `azure-ai-agents/9-agent-memory-search.ipynb` |
| `foundry-observability` | Tracing, eval-trace correlation, batch evals | `observability-and-evaluations/` |
| `foundry-governance` | RBAC, RAI policies, AI Gateway | Security & governance |
| `foundry-managed-skills` | SKILL.md as Foundry-side resource | Managed skills |
| `foundry-projects-resources` | Provision resources, connections, networking | Project setup |
| `foundry-models` | Model deployment, capacity, quota | Model management |

### Python SDK Skills (`.github/plugins/azure-sdk-python/skills/`)

| Skill | Purpose | Maps To |
|-------|---------|---------|
| `azure-ai-projects-py` | **Recommended** — AIProjectClient for agents, evals, connections | All notebooks |
| `agent-framework-azure-ai-py` | Agent Framework with AzureAIAgentsProvider | `agent-framework/` |
| `azure-search-documents-py` | AI Search SDK for vector/hybrid/agentic retrieval | `azure-ai-agents/5-agents-aisearch.ipynb` |
| `azure-identity-py` | Entra ID credentials (`AzureCliCredential` in notebooks) | All notebooks |

### Core Skills (`.github/skills/`)

| Skill | Purpose | Maps To |
|-------|---------|---------|
| `cloud-solution-architect` | Azure architecture design, WAF reviews, design patterns, technology choices | Architecture decisions |
| `mcp-builder` | Building MCP servers | `azure-ai-agents/7-mcp-tools.ipynb` |
| `skill-creator` | Creating new custom skills | Extending the repo |

### Skill Selection

Only load skills relevant to the current task. Loading all skills causes context rot.

---

## MCP Servers

Pre-configured Model Context Protocol servers in `.vscode/mcp.json`:

### Documentation & Search

| MCP | Purpose |
|-----|---------|
| `microsoft-docs` | **Search Microsoft Learn** — Official Azure/Foundry docs. Use this FIRST. |
| `context7` | Indexed documentation with semantic search |
| `deepwiki` | Ask questions about GitHub repositories |

### Development Tools

| MCP | Purpose |
|-----|---------|
| `github` | GitHub API operations |
| `playwright` | Browser automation and testing |

### Utilities

| MCP | Purpose |
|-----|---------|
| `sequentialthinking` | Step-by-step reasoning for complex problems |
| `markitdown` | Convert documents to markdown |
| `memory` | Persistent memory across sessions |

**Usage:** Use `microsoft-docs` to search official documentation before implementing Azure SDK code.

---

## SDK Quick Reference

| Package | Purpose | Install |
|---------|---------|---------|
| `azure-ai-projects[voice]` | Foundry project client, agents, evals, connections | pinned in `requirements.txt` |
| `agent-framework-foundry` | Agent Framework on Foundry | pinned in `requirements.txt` |
| `azure-search-documents` | Azure AI Search SDK | pinned in `requirements.txt` |
| `azure-identity` | Authentication | pinned in `requirements.txt` |

### Authentication Pattern

Notebooks use synchronous `AzureCliCredential` after `az login`; hosted code uses `DefaultAzureCredential` or `ManagedIdentityCredential`. See the runnable setup under [Authentication Pattern](#authentication-pattern) above.

### Environment Variables

```bash
FOUNDRY_PROJECT_ENDPOINT=https://<resource>.services.ai.azure.com/api/projects/<project>
AZURE_AI_MODEL_DEPLOYMENT_NAME=gpt-6.1-sol
```

---

## Conventions

### Code Style

- Prefer `async/await` for all Azure SDK I/O
- Use context managers: `with client:` or `async with client:`
- Close clients explicitly or use context managers
- Use `create_or_update_*` for idempotent operations
- Use type hints on all function signatures

### Git & GitHub

- Always use `gh` CLI for GitHub operations (PRs, issues, etc.) — never the MCP `github-create_pull_request` tool
- Use `gh pr create` for pull requests, `gh issue create` for issues

### Clean Code Checklist

Before completing any code change:

- [ ] Functions do one thing
- [ ] Names are descriptive and intention-revealing
- [ ] No magic numbers or strings (use constants)
- [ ] Error handling is explicit (no empty catch blocks)
- [ ] No commented-out code
- [ ] Tests cover the change

### Testing Patterns

```python
# Arrange
service = ProjectService()
expected = Project(id="123", name="test")

# Act  
result = await service.get_project("123")

# Assert
assert result == expected
```

---

## Creating New Skills

1. Create a new directory under `.github/skills/<skill-name>/`
   - Use language suffix: `-py`, `-dotnet`, `-ts`, `-java`
   - Core/cross-language skills have no suffix
   - Example: `azure-cosmos-db-py`, `azure-ai-inference-dotnet`, `mcp-builder`
2. Add a `SKILL.md` file with YAML frontmatter:
   ```yaml
   ---
   name: skill-name-py
   description: Brief description of what the skill does and when to use it
   ---
   ```
3. Add detailed instructions in the markdown body
4. Keep skills focused on a single domain
5. Reference official docs via `microsoft-docs` MCP for current API patterns

---

## Do's and Don'ts

### Do

- ✅ Use Entra ID auth: `AzureCliCredential` in notebooks, `DefaultAzureCredential` or `ManagedIdentityCredential` in hosted code
- ✅ Use async/await for all Azure SDK operations
- ✅ Write tests before or alongside implementation
- ✅ Keep functions small and focused
- ✅ Match existing patterns in the codebase
- ✅ Use `gh` CLI for all GitHub operations (PRs, issues, releases)

### Don't

- ❌ Hardcode credentials or endpoints
- ❌ Suppress type errors (`as any`, `@ts-ignore`, `# type: ignore`)
- ❌ Leave empty exception handlers
- ❌ Refactor unrelated code while fixing bugs
- ❌ Add dependencies without justification
- ❌ Use GitHub MCP tools for write operations (enterprise token restrictions)

---

## Success Indicators

These principles are working if you see:

- Fewer unnecessary changes in diffs
- Fewer rewrites due to overcomplication
- Clarifying questions come before implementation (not after mistakes)
- Clean, minimal PRs without drive-by refactoring
- Tests that document expected behavior
