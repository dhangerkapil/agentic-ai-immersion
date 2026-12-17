# Context providers

Context providers add instructions or retrieved messages before an agent call and update session state afterward. These notebooks use the [`before_run` / `after_run` hooks](https://github.com/microsoft/agent-framework/blob/python-1.27.0/python/samples/02-agents/context_providers/simple_context_provider.py) in Agent Framework 1.27.

| Notebook | Synthetic FSI scenario | Validate |
|---|---|---|
| [1 · Custom provider](1-simple-context-provider.ipynb) | Contoso Bank KYC profile collection | Four profile fields survive session serialization; a new session has no profile. |
| [2 · Agentic Search provider](2-azure-ai-search-context-agentic.ipynb) | Contoso Bank underwriting research | Eight policies indexed, retrieval returns references, two answers cite policy IDs, and all created Search objects are removed. |

Use Python 3.13 and the `agentic-ai-immersion` kernel with the repository's pinned requirements. Run `az login`, then configure `FOUNDRY_PROJECT_ENDPOINT` and `FOUNDRY_MODEL` in the repository-root `.env`. Authentication uses the synchronous `AzureCliCredential`.

Notebook 2 also needs `AZURE_AI_SEARCH_ENDPOINT`, `AZURE_OPENAI_ENDPOINT`, and `EMBEDDING_MODEL_DEPLOYMENT_NAME`. The signed-in identity needs Search Service Contributor, Search Index Data Contributor, and model invocation permissions. The Search identity must already be allowed to use the embedding model. See [Search RBAC](https://learn.microsoft.com/azure/search/search-security-rbac) and [managed identity access](https://learn.microsoft.com/azure/search/search-how-to-managed-identities).

The Search notebook uses unique names and create-only calls for its index, knowledge source and knowledge base. It never deletes a pre-existing object. Its `finally` block removes only successful creations, and every caller-owned client is closed. Model, embedding and retrieval calls can incur charges.

The Agent Framework Search integration is Preview. This exercise uses [minimal, intent-based retrieval](https://github.com/microsoft/agent-framework/blob/python-1.27.0/python/samples/02-agents/context_providers/azure_ai_search/search_context_agentic.py) on Search 12.x. Low/medium multi-hop planning requires a preview SDK; this notebook does not claim to execute that path or an accuracy benchmark.

Run all cells in order. Do not count a generated answer alone as retrieval validation: use each notebook's **Validate** cell. The [T2-03 guide](../../website/docs/workshop-guide/02-knowledge-memory-context/T2-03.md) includes facilitator instructions and troubleshooting.
