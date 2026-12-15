# Agent Framework observability

These lessons show what a synthetic banking agent or workflow actually did. They capture OpenTelemetry spans locally and keep that evidence separate from Azure Monitor ingestion. The patterns come from the MIT-licensed [Agent Framework 1.27 observability samples](https://github.com/microsoft/agent-framework/tree/python-1.27.0/python/samples/02-agents/observability).

| Notebook | Scenario | Validation |
|---|---|---|
| [1 · Manual Foundry tracing](1-agent-with-foundry-tracing.ipynb) | Simulated trade requests and prices | Two replies, synthetic tool invocations and a captured trade-session span |
| [2 · Foundry client tracing](2-azure-ai-agent-observability.ipynb) | Synthetic account inquiries and tickets | Three replies in one session, tool invocations and a captured customer-session span |
| [3 · Workflow tracing](3-workflow-observability.ipynb) | Two fixed local loan applications | Deterministic approve/deny outputs and an `invoke_workflow` span for each run |

No lesson sends a trade or files a real support ticket. Notebook 3 uses only local Python executors and requires no Azure account or model call.

## Validation

Validated on 2026-12-15: all three notebooks passed execution, including Validate and Cleanup. Lessons 1–2 used the configured Foundry model and asserted synthetic tool invocations, non-empty responses and locally exported agent/session spans. Lesson 3 ran locally and asserted both fixed loan decisions and `invoke_workflow` spans. Source hashes match those execution receipts. Azure Monitor portal ingestion was not verified; local span capture and exporter setup do not establish ingestion.

## Prerequisites

Use Python 3.13 and the repo's hashed requirements. Start each lesson in a fresh `agentic-ai-immersion` kernel: OpenTelemetry providers are configured once per process. Notebooks 1–2 require an Entra sign-in (`az login`), project/model RBAC and these repo-root `.env` settings:

```dotenv
FOUNDRY_PROJECT_ENDPOINT=https://<account>.services.ai.azure.com/api/projects/<project>
FOUNDRY_MODEL=<deployed-chat-model-name>
```

An existing Application Insights connection enables the Azure Monitor export path. The notebooks read that connection; they do not create or change project configuration. Export uses the signed-in Entra credential. If that connection is unavailable, the notebooks report the local-only fallback. [Azure Monitor supports Entra authentication](https://learn.microsoft.com/azure/azure-monitor/app/azure-ad-authentication).

## What to inspect

Run setup, the synthetic request cell, **Validate**, then **Cleanup**. `enable_instrumentation(enable_sensitive_data=False)` keeps prompt/response capture disabled; assertions inspect actual exported spans. The workflow API remains `workflow.run(...)`, while the 1.27 invocation span is `invoke_workflow {name}`. See the [observability implementation](https://github.com/microsoft/agent-framework/blob/python-1.27.0/python/packages/core/agent_framework/observability.py).

For the optional cloud path, use the printed trace ID in the connected Application Insights resource's transaction search. Allow for ingestion delay. A successful local export or flush does not prove the trace is visible in the portal. The notebooks make no automatic portal-ingestion claim. See [Foundry tracing setup](https://learn.microsoft.com/azure/foundry/observability/how-to/trace-agent-setup).

## Cleanup and troubleshooting

The cleanup cell flushes and shuts down exporters and clears the in-memory capture. Run it after inspecting the spans, including after a failed validation cell. Restart the kernel before repeating the lesson. Agent clients and Entra credentials close in their context managers. Model calls and Azure Monitor ingestion can incur charges; local notebook 3 makes neither request.

- No spans: use a fresh kernel and check that earlier code did not explicitly disable instrumentation.
- Local spans pass but the portal is empty: confirm the connection and Entra ingestion permissions, then search the correct time range and trace ID. Record this as an ingestion limitation until verified.
- Auth/403: check sign-in and project/model RBAC. Azure Monitor ingestion RBAC is separate.
- Keep sensitive-data capture disabled with customer data. All inputs here are synthetic; review exported attributes before sharing logs.

## References

- [Foundry client tracing sample](https://github.com/microsoft/agent-framework/blob/python-1.27.0/python/samples/02-agents/observability/foundry_tracing.py)
- [Manual local tracing sample](https://github.com/microsoft/agent-framework/blob/python-1.27.0/python/samples/02-agents/observability/advanced_manual_setup_console_output.py)
- [Workflow tracing sample](https://github.com/microsoft/agent-framework/blob/python-1.27.0/python/samples/02-agents/observability/workflow_observability.py)
- [Agent Framework observability](https://learn.microsoft.com/agent-framework/agents/observability)
- [Azure Monitor OpenTelemetry](https://learn.microsoft.com/azure/azure-monitor/app/opentelemetry-overview)
