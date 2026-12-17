# Knowledge and data (track T2)

Notebooks for track T2 of the workshop: getting an agent the right knowledge and data. Each notebook uses synthetic data, signs in with Microsoft Entra ID (`az login`, no keys), and ends with a **Validate** cell and a **Cleanup** cell.

The module pages in the workshop guide explain why each module matters, the steps with expected output, and a facilitator runbook. Other T2 modules reuse notebooks in `azure-ai-agents/` and `agent-framework/`; the [track page](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/knowledge-memory-context) lists them all.

| Notebook | Module | Tier | Status | What you build |
|---|---|---|---|---|
| [`4-content-understanding.ipynb`](4-content-understanding.ipynb) | [T2-07 Content understanding](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/knowledge-memory-context/t2-07) | Core | GA | Mortgage and KYC packet intake: Content Understanding `prebuilt-layout`, typed fields from your chat deployment, grounding checks and KYC routing rules |
| [`5-azure-sql-hybrid-search.ipynb`](5-azure-sql-hybrid-search.ipynb) | [T2-08 Azure SQL hybrid search](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/knowledge-memory-context/t2-08) | Elective | GA (live run pending) | Claims case-notes search in Azure SQL: `VECTOR(1536)` + full-text, hybrid RRF in one T-SQL query, grounded answer with checked citations |
| [`7-cosmos-db-rerank-and-mcp.ipynb`](7-cosmos-db-rerank-and-mcp.ipynb) | [T2-10 Cosmos DB rerank and MCP](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/knowledge-memory-context/t2-10) | Elective | Mixed (live run pending) | Card-dispute knowledge base in Cosmos DB for NoSQL: vector, full-text and hybrid RRF queries, chat-deployment rerank; MCP as a design walkthrough |

Foundry IQ knowledge graphs (T2-02), Work IQ (T2-05), Fabric data agent (T2-06), Azure HorizonDB (T2-09) and Fabric Real-Time Intelligence (T2-12) are doc-only design walkthroughs: each needs a service or preview enrolment the workshop environment doesn't have, and its module page lists what to set up.

## Before you start

1. Run the readiness check (module T0-01) and fix the checks this track needs.
2. Fill the repo-root `.env` from `.env.example`. `4-content-understanding` reads `FOUNDRY_PROJECT_ENDPOINT`, `AZURE_TENANT_ID` (or `TENANT_ID`) and `AZURE_AI_LIGHT_MODEL_DEPLOYMENT_NAME` (falls back to `AZURE_AI_MODEL_DEPLOYMENT_NAME`).
3. Select the `agentic-ai-immersion` Jupyter kernel.
4. The electives need their own data service: `5-azure-sql-hybrid-search` reads `AZURE_SQL_SERVER` (server FQDN) and `AZURE_SQL_DATABASE`; `7-cosmos-db-rerank-and-mcp` reads `COSMOS_ENDPOINT`, `COSMOS_RESOURCE_GROUP` and `AZURE_SUBSCRIPTION_ID`. Both also read `EMBEDDING_MODEL_DEPLOYMENT_NAME` and `AZURE_AI_MODEL_DEPLOYMENT_NAME`, and print SKIP when their service isn't set.

## Services and deployments

| Notebook | Needs | Notes |
|---|---|---|
| 4-content-understanding | Content Understanding on your Foundry resource; a chat deployment | Uses `prebuilt-layout`, which needs no model defaults. Changes no resource setting and creates no analyzer. Role: Cognitive Services User (or Foundry User). |
| 5-azure-sql-hybrid-search | Azure SQL Database with Entra-only auth and full-text search; an embeddings and a chat deployment | Your account is the Entra admin or a `db_owner` user; the firewall allows your IP. Creates and drops a run-suffixed table and full-text catalog. Serverless database: cents per hour while active. |
| 7-cosmos-db-rerank-and-mcp | Cosmos DB for NoSQL with local auth off and vector + full-text search on; an embeddings and a chat deployment | Roles: Cosmos DB Built-in Data Contributor (data plane) and DocumentDB Account Contributor (to create and delete the run's database through Resource Manager). Reads account settings, never changes them. |

## References

- [Content Understanding overview (Learn)](https://learn.microsoft.com/azure/ai-services/content-understanding/overview)
- [Vectors in the SQL Database Engine (Learn)](https://learn.microsoft.com/sql/relational-databases/vectors/vectors-sql-server)
- [Hybrid search in Azure Cosmos DB for NoSQL (Learn)](https://learn.microsoft.com/azure/cosmos-db/gen-ai/hybrid-search)
