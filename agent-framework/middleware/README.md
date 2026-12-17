# Agent Framework middleware

Use these nine notebooks to add request checks, tool-call auditing and response shaping to a synthetic Contoso Bank agent. The examples use **Agent Framework core 1.27.0**, **Foundry 2.0.0** and Python **3.13**, as pinned in the root requirements. They follow the [upstream middleware samples](https://github.com/microsoft/agent-framework/tree/python-1.27.0/python/samples/02-agents/middleware).

## Before you start

1. Install the root `requirements.txt` and select the `agentic-ai-immersion` kernel.
2. Run `az login` in the workshop tenant. Your identity must have scoped project and model-inference access.
3. Set `FOUNDRY_PROJECT_ENDPOINT` and `AZURE_AI_MODEL_DEPLOYMENT_NAME` in the repository-root `.env`.
4. Run the [workshop readiness check](../../scripts/Test-WorkshopReadiness.ps1). Resolve Python, package, authentication, project and model failures before proceeding.

Each notebook loads that `.env` with `load_dotenv(find_dotenv())`, constructs `Agent(client=FoundryChatClient(...))`, and uses synchronous `AzureCliCredential`. Agent and credential context managers close their clients. No notebook provisions an agent, index or file in Azure.

## Notebooks

| Notebook | Synthetic FSI scenario | What Validate checks |
|---|---|---|
| [1. Agent and run level](1-agent-and-run-level-middleware.ipynb) | Transaction compliance monitoring | Six responses, cached response equality and an explicit blocked response |
| [2. Function based](2-function-based-middleware.ipynb) | Trade execution logging | Three responses and a controlled screening rejection |
| [3. Class based](3-class-based-middleware.ipynb) | Credit assessment | Tool calls, stateful block count and the PII warning |
| [4. Decorators](4-decorator-middleware.ipynb) | Portfolio rebalancing | Allocation and rebalance tool calls |
| [5. Chat middleware](5-chat-middleware.ipynb) | Banking support | Sensitive-query rejection at agent and run level |
| [6. Exception handling](6-exception-handling-with-middleware.ipynb) | Market-data outage | The tool timeout actually reaches the fallback handler |
| [7. Termination](7-middleware-termination.ipynb) | Transaction screening | Prohibited-query response and the third-request rate limit |
| [8. Result override](8-override-result-with-middleware.ipynb) | Market-data disclaimer | Disclaimer in both normal and final streaming responses |
| [9. Shared state](9-shared-state-middleware.ipynb) | Transaction audit trail | Tool-call count equals audit-entry count |

Start with 1–3, then 4–6, then 7–9. Run each notebook from a fresh kernel through **Validate** and **Cleanup**. Model replies vary; the assertions check behavior rather than exact prose.

## Patterns in 1.27

- Use a zero-argument `await call_next()` callback. The current context is supplied by the pipeline.
- Use `raise MiddlewareTermination(result=...)` for a controlled early return. Assigning `context.terminate` does not stop the pipeline.
- For streaming response changes, register a result transform and finalize the stream with `await response_stream.get_final_response()`. Notebook 8 buffers updates so its transformed disclaimer appears in the released stream too.
- Use local state only for the lifetime demonstrated. A notebook's in-memory cache or counter is not a distributed production control.

See the [middleware guide](https://learn.microsoft.com/agent-framework/agents/middleware/) and the [1.27 termination sample](https://github.com/microsoft/agent-framework/blob/python-1.27.0/python/samples/02-agents/middleware/middleware_termination.py).

## Costs, limitations and cleanup

Model calls consume deployment tokens and quota. Run one notebook at a time. Tools use fictional accounts and generated values; no trades, transfers or credit decisions are performed. Keyword checks demonstrate interception and are not a production PII, fraud or compliance system. Never paste real customer data into the examples or logs.

If Validate fails, retain the error and identify the failed behavior. A missing permission, throttling or authentication timeout is not a successful validation. Cleanup clears local result buffers; restarting the kernel discards other synthetic state. There are no newly provisioned cloud resources to delete.

The facilitator instructions and validation status are on [module T5-09](../../website/docs/workshop-guide/05-secure-and-govern/T5-09.md).
