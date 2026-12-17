# Durable underwriting review

Contoso Bank's synthetic underwriting draft survives a worker restart. A separately supplied committee event approves or rejects it. The model does not authorize credit. Start with [the notebook](../2-durable-agents.ipynb) and the [module guide](../../website/docs/workshop-guide/06-ship-and-operate/T6-07.md).

This uses Agent Framework core 1.27.0, Foundry 2.0.0 and the GA durable extension 1.0.0. The [upstream human-review pattern](https://github.com/microsoft/agent-framework-durable-extension/tree/ec5c712f2a1652bd513d531bdf706bee12d5e159/python/samples/07_single_agent_orchestration_hitl) is MIT; see [the full notice](THIRD-PARTY-NOTICES.md).

## Isolated runtime

From this folder, create a Python 3.13 environment and install the checked-in lock:

```sh
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python --require-hashes -r requirements.txt
uv pip check --python .venv/bin/python
```

On Windows use `.venv\Scripts\python.exe`. This runtime is separate from the main kernel because the durable extension requires `python-dateutil<3`, while the main workshop pins 4.0.0. `constraints.txt` retains the other shared pins and records its source hash. Do not overwrite the main environment.

## Prepare an owned scheduler

Use a dedicated task hub named `aai-x6-<your-suffix>` in the [Durable Task Scheduler](https://learn.microsoft.com/azure/azure-functions/durable/durable-task-scheduler/durable-task-scheduler). Azure requires a TLS endpoint and [Durable Task Data Contributor](https://learn.microsoft.com/azure/azure-functions/durable/durable-task-scheduler/identity). The caller also needs the project's model invocation role. Local development may use the official scheduler emulator at `http://localhost:8080`; that loopback-only connection uses no cloud credentials or API keys.

To reproduce the **2026-12-16** restart test with Docker, use the [official scheduler emulator](https://github.com/microsoft/agent-framework-durable-extension/blob/ec5c712f2a1652bd513d531bdf706bee12d5e159/python/samples/README.md) with dynamic task hubs on loopback. The worker still calls your live Foundry model.

```sh
docker run --rm --name aai-x6-underwriting -p 127.0.0.1:8080:8080 -e DTS_USE_DYNAMIC_TASK_HUBS=true mcr.microsoft.com/dts/dts-emulator@sha256:e85c1dff91544917c64bba4c8084444106d62e842f190b5c1fa0f5ecfcf046a3
```

Keep this terminal open. Set `DTS_ENDPOINT=http://localhost:8080` for the emulator. After purging the orchestration, stop the container you started with Ctrl+C. The disposable container holds the agent session. The Azure scheduler test returned HTTP 403 before scheduling and remains unverified.

Add these values to the repo-root ignored `.env`:

```dotenv
DTS_ENDPOINT=<your-dedicated-scheduler-endpoint>
DTS_TASKHUB=aai-x6-underwriting
AZURE_TENANT_ID=<tenant-for-the-scheduler-and-project>
AZURE_TOKEN_CREDENTIALS=AzureCliCredential
X6_DURABLE_PYTHON=<absolute-path-to-this-runtime-python>
FOUNDRY_PROJECT_ENDPOINT=<your-workshop-project-endpoint>
AZURE_AI_MODEL_DEPLOYMENT_NAME=gpt-6.1-sol
```

GPT 6.1 Sol is the interim default while [GPT 6.2 project responses can be empty](https://github.com/Azure/azure-sdk-for-python/issues/49169). Use the public Azure scheduler's HTTPS endpoint under `durabletask.io`. For a local run, set the two identity variables above in the terminal running the notebook or worker. Both the scheduler and model clients use Azure CLI in the selected tenant. For a hosted model client, leave `AZURE_TOKEN_CREDENTIALS` unset so DefaultAzureCredential can use managed identity. The scheduler client in this sample requires Azure CLI for cloud runs.

Use a dedicated workshop resource group and record the resource IDs, ownership tags and cleanup steps. Keep shared schedulers and task hubs unchanged. The emulator has no Azure scheduler fee. Cloud hosting, operations and model tokens can incur charges. Before provisioning, estimate a 10-minute run using the selected region, SKU and [pricing](https://azure.microsoft.com/pricing/details/functions/). Delete the temporary resources immediately afterward.

## Run and review

In one terminal start `.venv/bin/python worker.py`. In a second:

```sh
.venv/bin/python client.py start
.venv/bin/python client.py status --instance <returned-aai-x6-id>
```

Wait for `awaiting_committee`, review the synthetic draft, stop only the worker process and run `status` again. The scheduler still returns the draft. Restart the worker, then deliberately submit one decision:

```sh
.venv/bin/python client.py approve --instance <returned-aai-x6-id>
# Or use reject instead of approve.
```

The exact expected result contains `application_id=SYN-LOAN-0042`, your decision and `reviewer=synthetic-reviewer-1`. The three-minute timeout returns `expired`. Unknown application IDs, string booleans and mismatched committee events fail. In production, authenticate the human event sender and restrict task-hub data access; a supplied reviewer string is an audit label, not proof of identity.

`validate_restart.py --approve-synthetic --output <ignored-output-directory>` automates this sequence, including stopping and replacing its own worker. It never claims a local fixture proves persistence. The notebook skips without a configured endpoint/runtime; configured service failures remain failures.

## Cleanup

Use `client.py terminate --instance <id>` and `client.py purge --instance <id>`. The automated runner does both in `finally` and closes its worker processes. Purge is refused for active or foreign instance IDs.

**Orchestration purge is not full session cleanup.** Delete the dedicated task hub through the scheduler's **Task hubs** blade to erase agent entity/session state. Delete the scheduler only if you created it exclusively for this exercise. For a local emulator, stop/remove only the owned container. Record teardown and confirm absence. Do not delete shared storage or the workshop resource group.

## Compare design choices

Sketch a second reviewer for missing documents using the [Agent Framework examples](https://github.com/microsoft/agent-framework/tree/main/python/samples). Draw the point where the two branches must join before the committee event. Choose where to host the workers, which partial updates to stream and what status an operator should see in the [scheduler dashboard](https://learn.microsoft.com/azure/durable-task/scheduler/durable-task-scheduler-dashboard). A useful answer distinguishes an interim draft from a recorded committee decision.

The tested path uses one Agent Framework agent. Pydantic validates its data. A Pydantic AI scheduler integration would require a separate adapter and its own restart test. The second reviewer, graph, streaming, dashboard and adapter are discussion topics only.
