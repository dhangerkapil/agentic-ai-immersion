# Sessions and conversation history

These filenames retain “thread” for existing links, but the Agent Framework 1.27 API uses `AgentSession`. A session carries provider state and, when applicable, a service continuation identifier. See the [conversation samples](https://github.com/microsoft/agent-framework/tree/python-1.27.0/python/samples/02-agents/conversations).

| Notebook | Synthetic FSI scenario | What is verified |
|---|---|---|
| [1 · Custom history provider](1-custom-chat-message-store-thread.ipynb) | Compliance conversation trail | A custom `HistoryProvider` persists messages and isolates customer sessions. |
| [2 · Redis history](2-redis-chat-message-store-thread.ipynb) | Distributed banking support | The same `application_id`, `agent_id` and session ID restore messages through a new provider instance; a separate session is empty. |
| [3 · Suspend and resume](3-suspend-resume-thread.ipynb) | Insurance claim processing | `AgentSession.to_dict()` / `from_dict()` resume both service-managed and local histories. |

Use Python 3.13 with the pinned repository requirements and the `agentic-ai-immersion` kernel. Run `az login`. Configure `FOUNDRY_PROJECT_ENDPOINT` and `FOUNDRY_MODEL` in the root `.env`; credentials are Entra-only.

The [Redis provider](https://github.com/microsoft/agent-framework/blob/python-1.27.0/python/samples/02-agents/conversations/redis_history_provider.py) is Preview. It requires a running local Redis instance and optional `REDIS_URL` (default `redis://localhost:6379`). For a dedicated workshop instance:

```bash
docker run --rm -d --name aai-x2-redis -p 127.0.0.1:6379:6379 redis:7.4
```

If Docker or Redis is unavailable, record notebook 2 as **SKIPPED (environmental)**. The notebook prints SKIP and makes no model calls on that path. This is not a persistence pass. Do not reuse or stop someone else's container to free the port.

Cleanup removes only the unique Redis session key, the custom provider's synthetic in-memory records, and the exact stored Responses IDs created by the suspend/resume lesson. If you started the dedicated container, stop it afterward with `docker stop aai-x2-redis`. No persistent Foundry agent is created by these lessons.

A teaching history provider is not an immutable compliance archive. Real storage needs identity-based access, retention rules and concurrency controls. The [T2-11 guide](../../website/docs/workshop-guide/02-knowledge-memory-context/T2-11.md) separates the demonstrations from those production requirements.
