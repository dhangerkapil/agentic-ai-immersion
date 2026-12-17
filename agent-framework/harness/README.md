# Harness agent

[1-harness-agent.ipynb](1-harness-agent.ipynb) is T1-11: synthetic Contoso Bank wealth research with todo planning and publication approval. The [module guide](../../website/docs/workshop-guide/01-build-agents-and-tools/T1-11.md) covers prerequisites, output and facilitator steps.

Use the Python 3.13 agentic-ai-immersion kernel and root hash lock. Configure FOUNDRY_PROJECT_ENDPOINT and FOUNDRY_MODEL in the root .env and sign in with Azure CLI. No API key is used.

The live run requires a research call, an approval pause, one approved in-memory publication and an absent denied publication. Decisions are identified as scripted classroom policy. No external message, trade or remote agent is created. Run Validate then Cleanup.

Validation is pending. Compaction is configured but no trigger is claimed. Patterns follow the MIT-licensed [Agent Framework 1.27 samples](https://github.com/microsoft/agent-framework/tree/python-1.27.0/python/samples/02-agents/harness). All data is synthetic.
