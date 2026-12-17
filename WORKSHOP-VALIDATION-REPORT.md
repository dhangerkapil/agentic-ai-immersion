# Workshop validation report

**Incomplete · December 16, 2026 (US Eastern)**

The extended run recorded **22 passes, 78 skips and 0 failures** across 100 items. The runner returned code 3 because some items were skipped. Its job wrapper reported code 1. All 100 items have a result. Only 23 notebooks executed.

For a first live exercise, start with [readiness](website/docs/workshop-guide/00-foundations/T0-01.md) and the [Contoso Bank advisor](website/docs/workshop-guide/01-build-agents-and-tools/T1-01.md). The advisor answered five questions, retained the home price in a follow-up and passed its assertions. Cleanup deleted its conversation and agent version. Separate reads confirmed both were absent.

## What ran

The run started at 23:54 UTC on December 16 and ended at 00:24 UTC on December 17. It used the East US basic Foundry project, Entra authentication, GPT 6.1 Sol, Python 3.13.5 and the named workshop kernel. The sources at launch were [65593d3](https://github.com/dhangerkapil/agentic-ai-immersion/commit/65593d33754836ebfda02ce368c34bcfc8289efb). The saved code in all 23 executed copies matched the corresponding source. All 164 code cells ran without error. The private copies and logs remain outside version control.

| Outcome | Items | What the result covers |
|---|---:|---|
| Passed | 22 | The advisor, the harness, nine middleware notebooks, nine workflows and two foundations exercises. The roadmap used synthetic data. The automated workflows simulated human decisions. |
| Skipped on prerequisites | 67 | Includes both hosted tests and AgentOps. Preview access remained unknown for 51 items, storage access for 21 and telemetry access for 13. These counts overlap. |
| Planned | 5 | Five notebooks in modules still marked planned. |
| Manual | 5 | Five folders have no supported test entry point. |
| Skipped during execution | 1 | T7-02 checked six synthetic alerts and a generative baseline. The optional Decisions API had no configured deployment. Validation of the core path and client cleanup passed, but the runner kept the notebook at SKIP. |

The readiness input contained 13 passes, one failure, nine skips and nine unknowns. The router probe required two unused settings. After the correction it checked the light, default and agentic roles actually used by T7-01. A fresh read-only check returned **14 passes, zero failures, nine skips and nine unknowns**. A second dry run produced the same 23 eligible and 77 skipped paths. T7-01 still lacked confirmed preview access. The item table preserves the original input.

## Separate checks after the run

These focused checks ran the current notebook cells on the primary project. They do not change the 100-item result above.

| Module | Evidence and limits |
|---|---|
| T1-02 | The tools tour calculated USD 7,500 and deleted its temporary agent. OpenAPI, shell and image generation lacked optional configuration. The combined module still lacks complete Code Interpreter evidence. |
| T1-04 | The original run and an isolated retry each hit the deployment token limit on three questions. Spacing the calls and capping output yielded two cited answers. Reducing the search context and allowing one retry per rate-limited question yielded all three answers. The run used one retry, and all 22 citations had allowed hosts. Each run's agent version was confirmed absent. Web IQ preview was skipped. |
| T1-12 | The Copilot SDK used both read-only MCP tools and removed temporary state. Operating-system sandbox isolation was outside this exercise. |
| T2-03 | The isolated profile and retrieval notebooks passed. Cleanup removed the temporary knowledge base, knowledge source and index. |
| T3-01 | Two toolbox versions and three consumers returned the expected results. Cleanup removed the toolbox, agents and responses. |
| T3-05 | Registration, Entra export and a cloud query linking the two spans passed. The two local processes reconstructed an on-premises boundary. Cleanup removed the registration. |

## How to interpret coverage and dates

The [coverage inventory](website/data/ignite-coverage.json) accounts for 395 public announcement IDs, including 150 classified as CODE and 245 as PARTIAL. Of these, 364 map to modules and 31 have documented exclusions. The catalog and production build passed. The generated pages show the expected dates and readiness IDs on all 67 module headers.

- The 100 items cover 60 modules. T2-02, T2-05, T2-06, T2-09, T2-12, T7-06 and T7-07 are planned and have no runner entry. One skills notebook serves two modules.
- Eleven modules have fresh dates. The full run supports T0-01, T0-02, T1-01, T1-11, T3-06 and T5-09. Separate runs support T1-04, T1-12, T2-03, T3-01 and T3-05. The [module pages](website/docs/workshop-guide) explain the tested scope.
- Twenty-four modules retain earlier dates for their documented scope. Thirty-one remain undated. T7-05 is now undated because the earlier voice run predated transcript changes and the primary region does not support managed voice. A skip by itself never advances a date.
- **Guide pages still incomplete at this snapshot** include T1-06, T2-04, T3-02, T3-03, T3-04, T4-02, T4-07, T6-02, T7-01. Their notebooks have been upgraded. The pages still need facilitator instructions. Availability and a passing site build do not establish that a guide is complete.

## Known limits and prior results

- The original dependency baseline at `6901eb9` was **not executable**. The memory integration required a different version of its backing library. In the upgraded environment, 213 applicable versions matched the lock, `pip check` passed, 97 import checks passed and one Unix-only package was skipped. The readiness, runner and coverage tests passed 84 tests and 75 subtests.
- The August report listed 52 passes and seven failures across a smaller set of 59 items. Of those seven, workflow 8 passed here. Hosted skills, MCP tools, memory search, Agent Framework file search, Redis and AgentOps were skipped here. Separate earlier checks verified file search and a five-sample cloud evaluation on the new project. The previous project's storage restriction still applies there. No pass is inferred for a skipped item.
- T4-04 still has a **cleanup failure**. Two terminal generation records remained after HTTP 409. The output dataset was absent. No generation was repeated for this run.
- T2-07's stricter number parser and T5-07's corrected assertion were checked offline after their live runs. T5-06's first cleanup returned 409. A separate cleanup removed and verified the agent and policy. The audit trace was not observed. The full edited notebook was not rerun.
- T4-03 uses service-managed scoring in addition to the workshop-selected model. T6-01 and T6-04 have separate hosted receipts with upload limitations. T6-07 and T6-08 used local hosts. T8-01 covers planning artifacts and tracker behavior.
- Three workflow notebooks emitted a deprecation warning for `output_executors`. Their terminal-output assertions passed with the pinned SDK.

## Reproduce the checks

Follow the [setup instructions](README.md) first. Use the workshop environment and its Python kernel. The last command makes billable requests and may create temporary resources. Review the dry run before proceeding. Use a fresh run directory on each invocation.

```powershell
pwsh -File scripts/Test-WorkshopReadiness.ps1 -OutputDirectory .readiness -Timeout 150
pwsh -File scripts/run-workshop-validation.ps1 -DryRun -ReadinessPath .readiness/readiness.json
$env:WORKSHOP_NONINTERACTIVE = '1'
$env:WORKSHOP_READINESS_MODE = 'live'
$env:WORKSHOP_READINESS_MODULES = 'T1-01'
$env:WORKSHOP_KEEP_READINESS_REPORT = 'false'
pwsh -File scripts/run-workshop-validation.ps1 -ReadinessPath .readiness/readiness.json -KernelName agentic-ai-immersion -Timeout 900 -StartupTimeout 180
```

The readiness module selection above applies to the introductory notebook. The extended runner has no module or area filter. The runner writes to `.validation-run/`. Its exit codes are 0 for a complete pass or valid plan, 1 for failures, 2 for invalid input and 3 for incomplete coverage.

## Item results

<details>
<summary>Show results, timings and skip reasons for all 100 items</summary>

Times are in seconds for executed notebooks. A dash means the item did not run. Within the table, each prerequisite shows its recorded status.

| Module | Item | Result | Seconds | Evidence or reason |
|---|---|---|---:|---|
| T1-01 | `azure-ai-agents/1-basics.ipynb` | PASS | 222.78 | 8 code cells |
| T6-02 | `azure-ai-agents/10-hosted-agent-with-skills.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T3-04 | `azure-ai-agents/11-routines.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T2-04 | `azure-ai-agents/12-agent-memory.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T7-01 | `azure-ai-agents/13-model-router.ipynb` | SKIP | — | RC-MODEL-ROUTER=FAIL, RC-PREVIEW=UNKNOWN |
| T3-02 | `azure-ai-agents/14-agent-to-agent-a2a.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T1-06 | `azure-ai-agents/15-managed-mcp-connectors.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T1-02 | `azure-ai-agents/16-tools-tour.ipynb` | SKIP | — | Planned module |
| T1-07 | `azure-ai-agents/17-browser-automation.ipynb` | SKIP | — | Planned module |
| T1-08 | `azure-ai-agents/18-computer-use.ipynb` | SKIP | — | Planned module |
| T1-09 | `azure-ai-agents/19-copilot-harness-prompt-agent.ipynb` | SKIP | — | Planned module |
| T1-02 | `azure-ai-agents/2-code-interpreter.ipynb` | SKIP | — | Planned module |
| T3-01 | `azure-ai-agents/20-toolboxes.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T3-05 | `azure-ai-agents/21-external-agents.ipynb` | SKIP | — | RC-APP-INSIGHTS=UNKNOWN |
| T1-03 | `azure-ai-agents/3-file-search.ipynb` | SKIP | — | RC-STORAGE-NETWORK=UNKNOWN |
| T1-04 | `azure-ai-agents/4-web-search.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T1-05 | `azure-ai-agents/5-agents-aisearch.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T3-03 | `azure-ai-agents/6-multi-agent-solution-with-workflows.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T1-06 | `azure-ai-agents/7-mcp-tools.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T2-01 | `azure-ai-agents/8-foundry-IQ-agents.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN, RC-STORAGE-NETWORK=UNKNOWN |
| T2-04 | `azure-ai-agents/9-agent-memory-search.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T1-12 | `agent-framework/agents/10-copilot-sdk-agent.ipynb` | SKIP | — | RC-GITHUB-COPILOT=UNKNOWN, RC-PREVIEW=UNKNOWN |
| T1-10 | `agent-framework/agents/azure-ai-agents/1-azure-ai-basic.ipynb` | SKIP | — | RC-STORAGE-NETWORK=UNKNOWN |
| T1-10 | `agent-framework/agents/azure-ai-agents/2-azure-ai-with-explicit-settings.ipynb` | SKIP | — | RC-STORAGE-NETWORK=UNKNOWN |
| T1-10 | `agent-framework/agents/azure-ai-agents/3-azure-ai-with-existing-ai-agent.ipynb` | SKIP | — | RC-STORAGE-NETWORK=UNKNOWN |
| T1-10 | `agent-framework/agents/azure-ai-agents/4-azure-ai-with-function-tools.ipynb` | SKIP | — | RC-STORAGE-NETWORK=UNKNOWN |
| T1-10 | `agent-framework/agents/azure-ai-agents/5-azure-ai-with-code-interpreter.ipynb` | SKIP | — | RC-STORAGE-NETWORK=UNKNOWN |
| T1-10 | `agent-framework/agents/azure-ai-agents/6-azure-ai-with-file-search.ipynb` | SKIP | — | RC-STORAGE-NETWORK=UNKNOWN |
| T1-10 | `agent-framework/agents/azure-ai-agents/7-azure-ai-with-web-search.ipynb` | SKIP | — | RC-STORAGE-NETWORK=UNKNOWN |
| T1-10 | `agent-framework/agents/azure-ai-agents/8-azure-ai-with-hosted-mcp.ipynb` | SKIP | — | RC-STORAGE-NETWORK=UNKNOWN |
| T1-10 | `agent-framework/agents/azure-ai-agents/9-azure-ai-with-existing-multi-turn-thread.ipynb` | SKIP | — | RC-STORAGE-NETWORK=UNKNOWN |
| T2-03 | `agent-framework/context-providers/1-simple-context-provider.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T2-03 | `agent-framework/context-providers/2-azure-ai-search-context-agentic.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T1-11 | `agent-framework/harness/1-harness-agent.ipynb` | PASS | 153.76 | 5 code cells |
| T5-09 | `agent-framework/middleware/1-agent-and-run-level-middleware.ipynb` | PASS | 112.88 | 12 code cells |
| T5-02 | `agent-framework/middleware/10-policy-controls-hooks-and-assert.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T5-09 | `agent-framework/middleware/2-function-based-middleware.ipynb` | PASS | 59.53 | 7 code cells |
| T5-09 | `agent-framework/middleware/3-class-based-middleware.ipynb` | PASS | 58.39 | 7 code cells |
| T5-09 | `agent-framework/middleware/4-decorator-middleware.ipynb` | PASS | 54.69 | 7 code cells |
| T5-09 | `agent-framework/middleware/5-chat-middleware.ipynb` | PASS | 60.78 | 9 code cells |
| T5-09 | `agent-framework/middleware/6-exception-handling-with-middleware.ipynb` | PASS | 55.98 | 7 code cells |
| T5-09 | `agent-framework/middleware/7-middleware-termination.ipynb` | PASS | 64.37 | 8 code cells |
| T5-09 | `agent-framework/middleware/8-override-result-with-middleware.ipynb` | PASS | 85.72 | 8 code cells |
| T5-09 | `agent-framework/middleware/9-shared-state-middleware.ipynb` | PASS | 55.19 | 7 code cells |
| T4-01 | `agent-framework/observability/1-agent-with-foundry-tracing.ipynb` | SKIP | — | RC-APP-INSIGHTS=UNKNOWN, RC-PREVIEW=UNKNOWN |
| T4-01 | `agent-framework/observability/2-azure-ai-agent-observability.ipynb` | SKIP | — | RC-APP-INSIGHTS=UNKNOWN, RC-PREVIEW=UNKNOWN |
| T4-01 | `agent-framework/observability/3-workflow-observability.ipynb` | SKIP | — | RC-APP-INSIGHTS=UNKNOWN, RC-PREVIEW=UNKNOWN |
| T1-10, T6-02 | `agent-framework/skills/1-agent-with-skills.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN, RC-STORAGE-NETWORK=UNKNOWN |
| T2-11 | `agent-framework/threads/1-custom-chat-message-store-thread.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN, RC-REDIS=SKIP |
| T2-11 | `agent-framework/threads/2-redis-chat-message-store-thread.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN, RC-REDIS=SKIP |
| T2-11 | `agent-framework/threads/3-suspend-resume-thread.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN, RC-REDIS=SKIP |
| T3-06 | `agent-framework/workflows/1-azure-ai-agents-streaming.ipynb` | PASS | 70.67 | 4 code cells |
| T3-06 | `agent-framework/workflows/2-azure-chat-agents-streaming.ipynb` | PASS | 71.44 | 8 code cells |
| T3-06 | `agent-framework/workflows/3-sequential-agents-loan-application.ipynb` | PASS | 52.83 | 6 code cells |
| T3-06 | `agent-framework/workflows/4-sequential-custom-executors-compliance.ipynb` | PASS | 42.18 | 5 code cells |
| T3-06 | `agent-framework/workflows/5-credit-limit-with-human-input.ipynb` | PASS | 39.98 | 8 code cells |
| T3-06 | `agent-framework/workflows/6-workflow-as-agent-human-in-the-loop-transaction-review.ipynb` | PASS | 44.62 | 6 code cells |
| T3-06 | `agent-framework/workflows/7-magentic-compliance-review-with-human-input.ipynb` | PASS | 77.67 | 8 code cells |
| T3-06 | `agent-framework/workflows/8-magentic-investment-research.ipynb` | PASS | 107.35 | 9 code cells |
| T3-06 | `agent-framework/workflows/9-workflow-as-agent-reflection-pattern.ipynb` | PASS | 137.71 | 7 code cells |
| T4-01 | `observability-and-evaluations/1-telemetry.ipynb` | SKIP | — | RC-APP-INSIGHTS=UNKNOWN, RC-PREVIEW=UNKNOWN |
| T4-06 | `observability-and-evaluations/10-agent-insights-and-optimizer-loop.ipynb` | SKIP | — | RC-APP-INSIGHTS=UNKNOWN, RC-PREVIEW=UNKNOWN, RC-STORAGE-NETWORK=UNKNOWN |
| T6-05 | `observability-and-evaluations/11-finops.ipynb` | SKIP | — | RC-APP-INSIGHTS=UNKNOWN, RC-PREVIEW=UNKNOWN |
| T4-02 | `observability-and-evaluations/2-agent-evaluation.ipynb` | SKIP | — | RC-STORAGE-NETWORK=UNKNOWN |
| T4-02 | `observability-and-evaluations/3-agent-evaluation-with-function-tools.ipynb` | SKIP | — | RC-STORAGE-NETWORK=UNKNOWN |
| T4-02 | `observability-and-evaluations/4-tool-call-accuracy-evaluation.ipynb` | SKIP | — | RC-STORAGE-NETWORK=UNKNOWN |
| T4-07 | `observability-and-evaluations/5-red-team-security-testing.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN, RC-STORAGE-NETWORK=UNKNOWN |
| T4-01 | `observability-and-evaluations/6-external-agents-and-cross-runtime-tracing.ipynb` | SKIP | — | RC-APP-INSIGHTS=UNKNOWN, RC-PREVIEW=UNKNOWN |
| T4-03 | `observability-and-evaluations/7-evaluators-rubrics-decision-judge.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN, RC-STORAGE-NETWORK=UNKNOWN |
| T4-04 | `observability-and-evaluations/8-multi-turn-simulation-and-trace-to-dataset.ipynb` | SKIP | — | RC-APP-INSIGHTS=UNKNOWN, RC-PREVIEW=UNKNOWN, RC-STORAGE-NETWORK=UNKNOWN |
| T4-05 | `observability-and-evaluations/9-scheduled-evaluation-and-human-feedback.ipynb` | SKIP | — | RC-STORAGE-NETWORK=UNKNOWN |
| T0-01 | `foundations/0-readiness-check.ipynb` | PASS | 116.77 | 5 code cells |
| T0-02 | `foundations/1-zero-trust-for-ai-readiness.ipynb` | PASS | 22.18 | 5 code cells |
| T2-07 | `knowledge-and-data/4-content-understanding.ipynb` | SKIP | — | RC-CONTENT-UNDERSTANDING=SKIP, RC-PREVIEW=UNKNOWN |
| T2-08 | `knowledge-and-data/5-azure-sql-hybrid-search.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T2-10 | `knowledge-and-data/7-cosmos-db-rerank-and-mcp.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T7-02 | `models-and-multimodal/1-decision-models.ipynb` | SKIP | 44.34 | Optional Decisions API unconfigured |
| T7-03 | `models-and-multimodal/2-model-bake-off.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T7-04 | `models-and-multimodal/3-fine-tuning-rft.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN, RC-RFT=UNKNOWN |
| T7-05 | `models-and-multimodal/4-voice-and-speech.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN, RC-SPEECH=SKIP |
| T5-01 | `security-and-governance/1-guardrails-and-prompt-shields.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T5-03 | `security-and-governance/2-entra-agent-id.ipynb` | SKIP | — | RC-ENTRA-AGENT=UNKNOWN, RC-PREVIEW=UNKNOWN |
| T5-04 | `security-and-governance/3-ai-gateway.ipynb` | SKIP | — | RC-APIM=SKIP, RC-PREVIEW=UNKNOWN |
| T5-05 | `security-and-governance/4-control-plane-tool-policy.ipynb` | SKIP | — | RC-APIM=SKIP, RC-PREVIEW=UNKNOWN |
| T5-07 | `security-and-governance/5-agent-audit-forensics.ipynb` | SKIP | — | RC-APP-INSIGHTS=UNKNOWN, RC-PREVIEW=UNKNOWN |
| T5-08 | `security-and-governance/6-perception-soc-triage.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T5-06 | `security-and-governance/7-hosted-agent-egress.ipynb` | SKIP | — | RC-APP-INSIGHTS=UNKNOWN, RC-PREVIEW=UNKNOWN |
| T6-06 | `agent-platform/1-sandboxed-execution.ipynb` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T6-07 | `agent-platform/2-durable-agents.ipynb` | SKIP | — | RC-FUNCTIONS=SKIP |
| T6-08 | `agent-platform/3-functions-mcp-and-connectors.ipynb` | SKIP | — | RC-FUNCTIONS=SKIP, RC-PREVIEW=UNKNOWN |
| T6-09 | `agent-platform/4-sre-agent-and-arm-mcp.ipynb` | SKIP | — | RC-APP-INSIGHTS=UNKNOWN, RC-PREVIEW=UNKNOWN |
| T6-03 | `m365-and-teams/1-publish-to-teams-and-m365.ipynb` | SKIP | — | RC-M365-CONSENT=SKIP, RC-PREVIEW=UNKNOWN |
| T6-01 | `hosted-agents/benefits-advisor-responses/test_local.py` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T6-01 | `hosted-agents/benefits-review-invocations/test_local.py` | SKIP | — | RC-PREVIEW=UNKNOWN |
| T6-04 | `AgentOps` | SKIP | — | RC-APP-INSIGHTS=UNKNOWN, RC-PREVIEW=UNKNOWN, RC-STORAGE-NETWORK=UNKNOWN |
| T6-03 | `m365-and-teams/publish-to-teams-and-m365` | SKIP | — | Manual walkthrough |
| T6-06 | `agent-platform/sandboxes` | SKIP | — | Manual walkthrough |
| T6-10 | `hosted-agents/byo-aks` | SKIP | — | Manual walkthrough |
| T6-11 | `m365-and-teams/copilot-studio-cli` | SKIP | — | Manual walkthrough |
| T8-01 | `byouc` | SKIP | — | Manual walkthrough |

</details>
