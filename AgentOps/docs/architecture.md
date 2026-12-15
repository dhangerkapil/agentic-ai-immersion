# AgentOps — Architecture & Runbook

## Reference architecture

```
+---------------------------+
|    GitHub Repository       |
|  /src  /tests  /infra      |
|  /.github/workflows        |   single source of truth
+------------+--------------+
             | PR / push to main
             v
+---------------------------+
|   GitHub Actions           |
|  validate -> toolbox ->    |
|  code deploy -> smoke      |
+------------+--------------+
             | create_version_from_code + update_details
             v
+---------------------------+        +---------------------------+
|  versioned agent (zip)     | -----> |   Foundry project (dev)    |
+---------------------------+        +------------+--------------+
                                                  | approval gate
                                                  v
                                     +---------------------------+
                                     |  Foundry test -> prod      |
                                     +------------+--------------+
                                                  v
                                     Azure Monitor / App Insights
```

Key decisions:

- The repository is the single source of truth for prompts, config, tools, and infra.
- The code is deployed **once per commit** with `create_version_from_code`; each deploy creates a new immutable agent version, and `update_details` routes traffic to it.
- Environment promotion requires a **GitHub Environment approval**.
- Identity is **managed identity / Entra (OIDC)** — no long-lived secrets.

## Runbook

| Situation | Action |
|-----------|--------|
| Prompt change | Edit `src/prompts/*.txt` in a PR; `validate.yml` runs; merge deploys to dev. |
| New tool | Update `src/tools/toolbox_config.py`; the toolbox version is published in CI; the stable endpoint means no agent redeploy. |
| Bad deploy | Run `rollback.yml` with the last known-good agent version; it routes 100% of traffic back with `update_details`. |
| Model upgrade | Bump `model`/`modelVersion` in `infra/environments/*.parameters.json` + `agent_config.json`; PR + evaluate before promotion. |

## Observability

Log the **agent version**, session id, tool called, and outcome. Alert on error
rate and latency. Correlate request traces with the deployed agent version for fast debugging.
