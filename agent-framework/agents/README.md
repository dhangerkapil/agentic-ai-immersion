# 🤖 Agents

These nine notebooks use Agent Framework core **1.27.0**, Foundry **2.0.0** and Python **3.13** to demonstrate synthetic financial-services scenarios. The committed notebooks use `Agent(client=FoundryChatClient(...))` and named Foundry agent versions where the lesson needs them. See [module T1-10](../../website/docs/workshop-guide/01-build-agents-and-tools/T1-10.md) for validation status and facilitator instructions.

## 🧠 What is the Agent Framework?

The **Microsoft Agent Framework** is an open-source SDK for building AI agents and multi-agent workflows. It combines ideas from Semantic Kernel and AutoGen into a unified foundation.

## 📓 Available Notebooks

All notebooks are in the `azure-ai-agents/` folder:

| # | Notebook | Description |
|---|----------|-------------|
| 1 | [`1-azure-ai-basic.ipynb`](azure-ai-agents/1-azure-ai-basic.ipynb) | Basic agent usage with automatic lifecycle management |
| 2 | [`2-azure-ai-with-explicit-settings.ipynb`](azure-ai-agents/2-azure-ai-with-explicit-settings.ipynb) | Creating agents with explicit configuration |
| 3 | [`3-azure-ai-with-existing-ai-agent.ipynb`](azure-ai-agents/3-azure-ai-with-existing-ai-agent.ipynb) | Reusing a named Foundry agent version |
| 4 | [`4-azure-ai-with-function-tools.ipynb`](azure-ai-agents/4-azure-ai-with-function-tools.ipynb) | Function tool integration patterns |
| 5 | [`5-azure-ai-with-code-interpreter.ipynb`](azure-ai-agents/5-azure-ai-with-code-interpreter.ipynb) | Python code execution capabilities |
| 6 | [`6-azure-ai-with-file-search.ipynb`](azure-ai-agents/6-azure-ai-with-file-search.ipynb) | Document-based question answering |
| 7 | [`7-azure-ai-with-web-search.ipynb`](azure-ai-agents/7-azure-ai-with-web-search.ipynb) | Web search through the public tool factory |
| 8 | [`8-azure-ai-with-hosted-mcp.ipynb`](azure-ai-agents/8-azure-ai-with-hosted-mcp.ipynb) | Remote MCP tools with explicit approval handling |
| 9 | [`9-azure-ai-with-existing-multi-turn-thread.ipynb`](azure-ai-agents/9-azure-ai-with-existing-multi-turn-thread.ipynb) | Managing multi-turn agent sessions |

## 🚀 Prerequisites

1. Install the repository-root hashed `requirements.txt` into Python 3.13 and select the `agentic-ai-immersion` kernel. Run the [readiness check](../../scripts/Test-WorkshopReadiness.ps1).

2. **Azure CLI Authentication** (Entra ID only):
   ```bash
   az login
   ```

3. **Environment Variables** (in root `.env` file):
   ```
   FOUNDRY_PROJECT_ENDPOINT=your-project-endpoint
   AZURE_AI_MODEL_DEPLOYMENT_NAME=gpt-6.1-sol
   FOUNDRY_MODEL=gpt-6.1-sol
   ```

4. Check the prerequisites in each tool notebook. A deployed model does not guarantee that every hosted tool is enabled for the selected project and region. Keep missing prerequisites and runtime failures visible rather than treating them as a successful run.

Use GPT 6.1 or later, with deployment names equal to model names and read from `.env`. Known issue (2026-12-15): GPT 6.2 can return empty output on the Foundry project route ([azure-sdk-for-python #49169](https://github.com/Azure/azure-sdk-for-python/issues/49169)), so all GPT roles currently default to `gpt-6.1-sol`. Keep the GPT 6.2 deployments and switch back only after a recorded live project-route probe returns nonempty output.

Run each notebook from a fresh kernel through **Validate** and **Cleanup**. Temporary agent versions, uploaded files and vector stores are removed by the notebook that creates them. Model calls consume tokens and quota; run one lesson at a time. Use only synthetic data.

## 🎓 Learning Path

| Level | Notebooks |
|-------|-----------|
| **Beginner** | 1 (Basic) → 2 (Explicit Settings) |
| **Intermediate** | 3 (Existing Agent) → 4 (Function Tools) |
| **Advanced** | 5 (Code Interpreter) → 6 (File Search) → 7 (Web Search) → 8 (MCP) → 9 (Multi-turn) |

## 📚 Related Resources

- [Agent Framework Documentation](https://learn.microsoft.com/en-us/agent-framework/overview/agent-framework-overview)
- [Agent Framework GitHub](https://github.com/microsoft/agent-framework)
- [Foundry integration 2.0.0](https://pypi.org/project/agent-framework-foundry/2.0.0/)
- [Public Foundry samples](https://github.com/microsoft/agent-framework/tree/python-1.27.0/python/samples/02-agents/providers/foundry)

