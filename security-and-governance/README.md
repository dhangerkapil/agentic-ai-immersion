# Secure and govern (track T5)

Notebooks for track T5 of the workshop guide (`website/docs/workshop-guide/05-secure-and-govern/`). Every notebook uses Microsoft Entra ID only (`az login`), synthetic FSI data, and a Cleanup cell that deletes only what that run created.

| Module | Notebook | Tier | Status |
|---|---|---|---|
| T5-01 Guardrails and Prompt Shields | [`1-guardrails-and-prompt-shields.ipynb`](1-guardrails-and-prompt-shields.ipynb) | Core | Preview (agent guardrails) |
| T5-03 Entra agent ID | [`2-entra-agent-id.ipynb`](2-entra-agent-id.ipynb) | Elective | Graph beta, read-only for Entra (creates and deletes three agents) |
| T5-04 AI gateway | [`3-ai-gateway.ipynb`](3-ai-gateway.ipynb) and [`ai-gateway/`](ai-gateway/) policy files | Elective | Offline policy checks; live call only through your own gateway (`AI_GATEWAY_ENDPOINT`) |
| T5-05 Control-plane tool policy | [`4-control-plane-tool-policy.ipynb`](4-control-plane-tool-policy.ipynb) | Elective | Preview (creates and deletes a temporary project) |
| T5-06 Egress and network | [`7-hosted-agent-egress.ipynb`](7-hosted-agent-egress.ipynb), agent code in [`../hosted-agents/egress-and-network/`](../hosted-agents/egress-and-network/) | Core | Egress GA for hosted agents (creates and deletes one hosted agent and one RAI policy) |
| T5-07 Agent audit forensics | [`5-agent-audit-forensics.ipynb`](5-agent-audit-forensics.ipynb) | Elective | Partial (Purview Audit section untested) |
| T5-08 Perception SOC triage | [`6-perception-soc-triage.ipynb`](6-perception-soc-triage.ipynb) | Demo | Access needed: offline checks only; live section SKIP unless Perception is set up |

T5-02 lives in `agent-framework/middleware/`, T5-06 in `hosted-agents/`, and T5-09 in `agent-framework/middleware/`.

Configuration comes from the repo-root `.env` (see `.env.example`). Model names are never hard-coded: GPT roles read `AZURE_AI_MODEL_DEPLOYMENT_NAME` (workshop default `gpt-6.1-sol`).
