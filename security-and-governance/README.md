# Secure and govern (track T5)

Notebooks for track T5 of the workshop guide (`website/docs/workshop-guide/05-secure-and-govern/`). Every notebook uses Microsoft Entra ID only (`az login`), synthetic FSI data, and a Cleanup cell that deletes only what that run created.

| Module | Notebook | Tier | Status |
|---|---|---|---|
| T5-01 Guardrails and Prompt Shields | [`1-guardrails-and-prompt-shields.ipynb`](1-guardrails-and-prompt-shields.ipynb) | Core | Preview (agent guardrails) |

More T5 notebooks (Entra Agent ID, AI Gateway, control-plane tool policy, audit forensics, Perception SOC triage) are being added under task C7. T5-02 lives in `agent-framework/middleware/`, T5-06 in `hosted-agents/`, and T5-09 in `agent-framework/middleware/`.

Configuration comes from the repo-root `.env` (see `.env.example`). Model names are never hard-coded: GPT roles read `AZURE_AI_MODEL_DEPLOYMENT_NAME` (workshop default `gpt-6.1-sol`).
