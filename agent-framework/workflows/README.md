# Agent Framework workflows

These nine lessons use synthetic banking and investment scenarios to make agent handoffs, review pauses and terminal outputs visible. They follow the MIT-licensed [Agent Framework 1.27 workflow samples](https://github.com/microsoft/agent-framework/tree/python-1.27.0/python/samples/03-workflows). No lesson makes a real credit decision, sends a payment or publishes a customer message.

## Lessons

| Notebook | Synthetic scenario | What its assertions check |
|---|---|---|
| [1 · Streaming agents](1-azure-ai-agents-streaming.ipynb) | Contoso Bank credit-card application | The selected underwriter emits non-empty output |
| [2 · Streaming portfolio review](2-azure-chat-agents-streaming.ipynb) | Caldova Financial portfolio concentration | The selected risk advisor emits non-empty output |
| [3 · Sequential agents](3-sequential-agents-loan-application.ipynb) | Contoso Bank auto-loan application | Both participants return completed responses |
| [4 · Custom executor](4-sequential-custom-executors-compliance.ipynb) | Loan advice with a workshop disclosure | A terminal AgentResponse includes the inserted disclosure |
| [5 · Human input](5-credit-limit-with-human-input.ipynb) | Synthetic credit-limit request | The typed proposal is in range and the review terminates |
| [6 · Workflow as agent](6-workflow-as-agent-human-in-the-loop-transaction-review.ipynb) | Woodgrove Bank transfer review | A request-info pause is correlated with its synthetic response |
| [7 · Magentic plan review](7-magentic-compliance-review-with-human-input.ipynb) | Two fictional sustainable funds | A plan-review request occurs and the resumed run returns output |
| [8 · Magentic research](8-magentic-investment-research.ipynb) | Fixed fictional portfolio | A bounded research run produces terminal output |
| [9 · Reflection](9-workflow-as-agent-reflection-pattern.ipynb) | Synthetic savings-product explanation | The bounded review cycle returns text or an escalation |

Non-empty model output establishes that the workflow ran; it does not establish factual accuracy, suitability or legal compliance. Notebook 4 checks insertion of a fixed disclosure string, not compliance with a regulation. Notebooks 7–8 use the supplied dataset and have no web-research tool.

## Prerequisites and running

Use Python 3.13 and the repo's hashed `requirements.txt`; do not install the `agent-framework` meta-package. Select the `agentic-ai-immersion` Jupyter kernel. Sign in with `az login` and set these values in the repo-root `.env`:

```dotenv
FOUNDRY_PROJECT_ENDPOINT=https://<account>.services.ai.azure.com/api/projects/<project>
FOUNDRY_MODEL=<deployed-chat-model-name>
```

The signed-in identity needs project and model access; see [Foundry RBAC](https://learn.microsoft.com/azure/ai-foundry/concepts/rbac-azure-ai-foundry). Each notebook loads the root environment with `load_dotenv(find_dotenv())` and uses synchronous `AzureCliCredential`. Readiness checks are listed in [module T3-06](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/orchestrate-and-connect/t3-06).

Run cells in order, then **Validate** and **Cleanup**. Use a fresh kernel per lesson. Each notebook creates local agent/workflow objects and consumes model tokens, without deploying an agent. Function-owned clients close in `finally`; notebooks with a shared client have an explicit cleanup cell that should also be run after an error.

Notebooks 5 and 7 request interactive review input. For automated validation, explicitly set `WORKSHOP_NONINTERACTIVE=1`: notebook 5 simulates a decline, and notebook 7 simulates plan approval. Both label this as a fixture, never a real human decision. Notebook 6 always uses a labeled synthetic manager response. These examples do not persist approval across a kernel restart; persistence is a separate [checkpointing pattern](https://learn.microsoft.com/agent-framework/workflows/checkpoints).

## Current API patterns

Construct `Agent(client=FoundryChatClient(...), ...)`, build graph edges with `WorkflowBuilder(start_executor=...).add_edge(...)`, and consume `WorkflowEvent` values from `workflow.run(..., stream=True)`. The API method `workflow.run` is distinct from the telemetry span name `invoke_workflow`. See the [streaming sample](https://github.com/microsoft/agent-framework/blob/python-1.27.0/python/samples/03-workflows/agents/azure_ai_agents_streaming.py).

`SequentialBuilder(participants=[...])` carries conversation context between participants. A terminal custom executor yields an `AgentResponse`; see [the custom executor contract](https://github.com/microsoft/agent-framework/blob/python-1.27.0/python/samples/03-workflows/orchestrations/sequential_custom_executors.py). Human input uses `ctx.request_info` and `@response_handler`; `MagenticBuilder(enable_plan_review=True, ...)` exposes plan review. Each notebook links its matching public sample under **References**.

## Troubleshooting

- Authentication or 403: repeat `az login` in the intended tenant and check project/model RBAC. Never substitute an API key.
- 404 model/endpoint: check the project endpoint and deployment name, not the model family name.
- 429: wait for the stated retry interval or use an approved deployment with quota. Magentic and reflection make several model calls.
- A review waits: answer the displayed input, or deliberately opt into the labeled automation fixture before starting.
- No output or a failed assertion: retain the error and rerun from a fresh kernel after fixing the cause. A printed progress line is not a pass.

## References

- [Agent Framework workflow samples (1.27)](https://github.com/microsoft/agent-framework/tree/python-1.27.0/python/samples/03-workflows)
- [Workflows overview](https://learn.microsoft.com/agent-framework/workflows/)
- [Sequential orchestration](https://learn.microsoft.com/agent-framework/workflows/orchestrations/sequential)
- [Human-in-the-loop](https://learn.microsoft.com/agent-framework/workflows/human-in-the-loop)
- [Magentic orchestration](https://learn.microsoft.com/agent-framework/workflows/orchestrations/magentic)
