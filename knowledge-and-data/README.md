# Knowledge and data (track T2)

Notebooks for track T2 of the workshop: getting an agent the right knowledge and data. Each notebook uses synthetic data, signs in with Microsoft Entra ID (`az login`, no keys), and ends with a **Validate** cell and a **Cleanup** cell.

The module pages in the workshop guide explain why each module matters, the steps with expected output, and a facilitator runbook. Other T2 modules reuse notebooks in `azure-ai-agents/` and `agent-framework/`; the [track page](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/knowledge-memory-context) lists them all.

| Notebook | Module | Tier | Status | What you build |
|---|---|---|---|---|
| [`4-content-understanding.ipynb`](4-content-understanding.ipynb) | [T2-07 Content understanding](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/knowledge-memory-context/t2-07) | Core | GA | Mortgage and KYC packet intake: Content Understanding `prebuilt-layout`, typed fields from your chat deployment, grounding checks and KYC routing rules |

Azure SQL hybrid search (T2-08) and Cosmos DB rerank (T2-10) are planned as notebooks here. Foundry IQ knowledge graphs (T2-02), Work IQ (T2-05), Fabric data agent (T2-06), Azure HorizonDB (T2-09) and Fabric Real-Time Intelligence (T2-12) are doc-only design walkthroughs: each needs a service or preview enrolment the workshop environment doesn't have, and its module page lists what to set up.

## Before you start

1. Run the readiness check (module T0-01) and fix the checks this track needs.
2. Fill the repo-root `.env` from `.env.example`. `4-content-understanding` reads `FOUNDRY_PROJECT_ENDPOINT`, `AZURE_TENANT_ID` (or `TENANT_ID`) and `AZURE_AI_LIGHT_MODEL_DEPLOYMENT_NAME` (falls back to `AZURE_AI_MODEL_DEPLOYMENT_NAME`).
3. Select the `agentic-ai-immersion` Jupyter kernel.

## Services and deployments

| Notebook | Needs | Notes |
|---|---|---|
| 4-content-understanding | Content Understanding on your Foundry resource; a chat deployment | Uses `prebuilt-layout`, which needs no model defaults. Changes no resource setting and creates no analyzer. Role: Cognitive Services User (or Foundry User). |

## References

- [Content Understanding overview (Learn)](https://learn.microsoft.com/azure/ai-services/content-understanding/overview)
