---
title: "What's new: Ignite 2026"
sidebar_label: "What's new: Ignite 2026"
sidebar_position: 4
slug: /workshop-guide/whats-new-ignite-2026
description: What changed in this workshop for Ignite 2026, which public SDK releases it moved to, and which modules teach each new capability.
---

# What's new: Ignite 2026

This release moves the workshop to the SDKs released around Ignite 2026 and adds modules for the new capabilities you can
use from code. Everything here comes from public sources, linked inline. For the full mapping of announcements to modules,
including what is left out and why, see [Ignite 2026 coverage](/docs/workshop-guide/ignite-2026-coverage).

:::note[Status labels]

Where the SDK changelog and the Learn documentation disagree about GA or preview, the module is labelled **Preview** until
both agree. Check the badge and the **Last validated** date on each module page.

:::

:::info[What is done and what is in progress]

The new site, the SDK pins and the lock file are in place. Module upgrades arrive in stages, so the capabilities by track
below describe the release as planned. A module teaches its new capability once its page shows a **Last validated** date;
until then, it may still teach the earlier version or not exist yet. The [tracker](/workshop) shows which modules are
available today.

:::

## A new site and structure

- **Hub, Plan, tracker and report.** The workshop now has a [hub](/), a [Plan](/plan), a browser-only
  [tracker](/workshop) with JSON export and a [report](/report) with a First / Then / Next roadmap. The structure follows the
  public [Zero Trust Workshop](https://microsoft.github.io/zerotrustassessment/docs/workshop-guidance/delivery-guide) pattern.
- **Nine tracks and stable module IDs** (T0 to T8), with Core, Elective and Demo tiers. See the
  [workshop guide](/docs/workshop-guide).
- **A readiness check** that maps each check to the modules that need it: [T0-01](/docs/workshop-guide/foundations/t0-01)
  (planned).
- **A delivery guide** with roles, an engagement model and three agendas: [delivery guide](/docs/workshop-guide/delivery-guide).

## SDK upgrades

| Package | Moved to | What it means for you | Source |
|---|---|---|---|
| `azure-ai-projects` | 2.12.0 | Toolboxes, hosted agents, evaluators and skills are on the main client; the agent-bound `get_openai_client(agent_name=...)` is the main invocation pattern. Requires `openai` 3.x. | [PyPI](https://pypi.org/project/azure-ai-projects/), [CHANGELOG](https://github.com/Azure/azure-sdk-for-python/blob/main/sdk/ai/azure-ai-projects/CHANGELOG.md) |
| Agent Framework (`agent-framework-core`) | 1.27.0 | MCP 2.x, `FoundryToolbox`, a redesigned hosting layer, and `MiddlewareTermination` replacing `context.terminate`. | [PyPI](https://pypi.org/project/agent-framework-core/), [CHANGELOG](https://github.com/microsoft/agent-framework/blob/main/python/CHANGELOG.md), [Learn: Python 2026 significant changes](https://learn.microsoft.com/agent-framework/support/upgrade/python-2026-significant-changes) |
| `agent-framework-foundry` | 2.0.0 | The Foundry chat client for Agent Framework. | [PyPI](https://pypi.org/project/agent-framework-foundry/) |
| `azure-search-documents` | 12.x | Breaking changes from 11.x; Foundry IQ knowledge bases live in this package. | [PyPI](https://pypi.org/project/azure-search-documents/) |
| `mcp` | 2.x | Required by Agent Framework MCP support and hosted agents. | [PyPI](https://pypi.org/project/mcp/) |
| `azure-ai-agents` (classic agents) | Removed from the pins | The pinned requirements no longer install it. Moving the three notebooks that still import it to the Foundry project client is in progress. | [PyPI](https://pypi.org/project/azure-ai-agents/) |

**Supply chain.** The lock file pins explicit packages with hashes. Never install `agent-framework` 1.26.1 or 1.26.2; see
advisory [GHSA-764m-3ppc-5m73](https://github.com/advisories/GHSA-764m-3ppc-5m73).

## New and upgraded capabilities, by track

Planned for this release; see the note at the top of this page for what is done.

### T1 Build agents and tools

- **Web search with Web IQ:** the web-search tool for prompt agents is powered by Web IQ
  ([Learn: web search tool](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/web-search)):
  [T1-04](/docs/workshop-guide/build-agents-and-tools/t1-04).
- **Shell, function, OpenAPI and image tools** in one tour: [T1-02](/docs/workshop-guide/build-agents-and-tools/t1-02)
  (shell tool is preview).
- **Browser automation and computer use** for systems with no API: [T1-07](/docs/workshop-guide/build-agents-and-tools/t1-07),
  [T1-08](/docs/workshop-guide/build-agents-and-tools/t1-08) (electives).
- **Harness agents** in Agent Framework: [T1-11](/docs/workshop-guide/build-agents-and-tools/t1-11).

### T2 Knowledge, memory and context

- **Foundry IQ** knowledge bases with agentic retrieval: [T2-01](/docs/workshop-guide/knowledge-memory-context/t2-01).
- **Agent memory** across sessions (preview): [T2-04](/docs/workshop-guide/knowledge-memory-context/t2-04).
- **Content Understanding** for document packets: [T2-07](/docs/workshop-guide/knowledge-memory-context/t2-07).
- Electives for knowledge graphs, Work IQ, Fabric data agents, Azure SQL hybrid search, HorizonDB and Cosmos DB.

### T3 Orchestrate and connect

- **Toolboxes:** one shared, versioned set of tools for several agents
  ([Learn: What is Toolbox](https://learn.microsoft.com/azure/foundry/agents/concepts/toolbox-overview)):
  [T3-01](/docs/workshop-guide/orchestrate-and-connect/t3-01).
- **Agent to agent (A2A)** delegation: [T3-02](/docs/workshop-guide/orchestrate-and-connect/t3-02).
- **Routines** for scheduled agent work (preview): [T3-04](/docs/workshop-guide/orchestrate-and-connect/t3-04).
- **External agents** registered and traced in Foundry: [T3-05](/docs/workshop-guide/orchestrate-and-connect/t3-05).

### T4 Evaluate, observe and improve

- **Evaluators, rubrics and a decision judge:** [T4-03](/docs/workshop-guide/evaluate-observe-improve/t4-03).
- **Simulation and trace-to-dataset:** [T4-04](/docs/workshop-guide/evaluate-observe-improve/t4-04).
- **Scheduled evaluation rules and human feedback:** [T4-05](/docs/workshop-guide/evaluate-observe-improve/t4-05).
- **Insights and the agent optimizer:** [T4-06](/docs/workshop-guide/evaluate-observe-improve/t4-06) (labelled mixed: some parts are preview).
- **Red teaming through the evaluations API:** [T4-07](/docs/workshop-guide/evaluate-observe-improve/t4-07).

### T5 Secure and govern

- **Guardrails and prompt shields:** [T5-01](/docs/workshop-guide/secure-and-govern/t5-01).
- **Policy controls, hooks and spec-driven tests:** [T5-02](/docs/workshop-guide/secure-and-govern/t5-02).
- **Egress control** for hosted agents
  ([Learn: network egress controls](https://learn.microsoft.com/azure/foundry/agents/how-to/add-hosted-agent-guardrails#network-egress-controls)):
  [T5-06](/docs/workshop-guide/secure-and-govern/t5-06).
- Electives for agent identity, an AI gateway, tool policy and audit.

### T6 Ship and operate

- **Hosted agents deployed from code**, with sessions: [T6-01](/docs/workshop-guide/ship-and-operate/t6-01).
- **Skills** for hosted agents (labelled mixed: some parts are preview): [T6-02](/docs/workshop-guide/ship-and-operate/t6-02).
- **AgentOps** with code deploy, a hosted smoke gate and version rollback: [T6-04](/docs/workshop-guide/ship-and-operate/t6-04).
  The workflow uploads source with `create_version_from_code`; no image and no container registry.
- **FinOps:** token cost and budgets per business line: [T6-05](/docs/workshop-guide/ship-and-operate/t6-05).

### T7 Models and multimodal

- **Model router** with cost comparison: [T7-01](/docs/workshop-guide/models-and-multimodal/t7-01).
- **Decision models** with calibrated confidence scores
  ([Microsoft-Decision-1.1 GA announcement](https://aka.ms/decision-model-ga)):
  [T7-02](/docs/workshop-guide/models-and-multimodal/t7-02).
- Electives for model bake-offs, reinforcement fine-tuning, voice and Foundry Local.

### T8 Bring your own use case

- The use-case module now ends with a **First / Then / Next** roadmap with owners, shown in the [report](/report):
  [T8-01](/docs/workshop-guide/bring-your-own-use-case/t8-01).

## Availability

Modules arrive in stages. The [tracker](/workshop) marks each module as available or planned, and each module page carries
its own status badge and **Last validated** date. Changes are listed in the
[version history](/docs/workshop-guide/version-history).
