# Models and multimodal (track T7)

Notebooks for track T7 of the workshop: choosing and shaping the right model for a financial-services job. Each notebook uses synthetic data, signs in with Microsoft Entra ID (`az login`, no keys), and ends with a **Validate** cell and a **Cleanup** cell.

The module pages in the workshop guide explain why each module matters, the steps with expected output, and a facilitator runbook.

| Notebook | Module | Tier | Status | What you build |
|---|---|---|---|---|
| [`1-decision-models.ipynb`](1-decision-models.ipynb) | [T7-02 Decision models](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/models-and-multimodal/t7-02) | Core | GA | A card-payment alert gate with calibrated probabilities from Microsoft-Decision-1.1 |
| [`2-model-bake-off.ipynb`](2-model-bake-off.ipynb) | [T7-03 Model bake-off](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/models-and-multimodal/t7-03) | Elective | Mixed | A SAR-narrative bake-off across chat and partner models, judged by a checklist and Decision-1.1 |
| [`3-fine-tuning-rft.ipynb`](3-fine-tuning-rft.ipynb) | [T7-04 Reinforcement fine-tuning](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/models-and-multimodal/t7-04) | Elective | Preview | Data set, grader and baseline for a card-dispute classifier; training job only when you opt in (`RFT_SUBMIT=1`) |
| [`4-voice-and-speech.ipynb`](4-voice-and-speech.ipynb) | [T7-05 Voice and speech](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/models-and-multimodal/t7-05) | Elective | GA | A card-dispute voice agent on the managed `gpt-realtime` model with a client-side tool call, a WAV of its replies and a QA check on the stored transcript (needs `azure-ai-projects[voice]`) |

Two more T7 modules have pages but no notebook: Foundry Local (T7-06, a doc-only design walkthrough that runs on the learner's device) and open models on managed compute (T7-07, a presenter Demo); see the [track page](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/models-and-multimodal).

## Before you start

1. Run the readiness check (module T0-01) and fix the checks this track needs.
2. Fill the repo-root `.env` from `.env.example`. This track reads `FOUNDRY_PROJECT_ENDPOINT`, `AZURE_TENANT_ID` (or `TENANT_ID`), `AZURE_AI_MODEL_DEPLOYMENT_NAME`, `AZURE_AI_LIGHT_MODEL_DEPLOYMENT_NAME`, `AZURE_AI_AGENTIC_MODEL_DEPLOYMENT_NAME`, `CLAUDE_MODEL_DEPLOYMENT_NAME`, `CLAUDE_PROJECT_ENDPOINT`, and the variables under `# --- new in Ignite 2026 upgrade ---`.
3. Select the `agentic-ai-immersion` Jupyter kernel.

## Model deployments

| Notebook | Deployment | Notes |
|---|---|---|
| 1-decision-models | `Microsoft-Decision-1.1` | Required. Called at `POST {resource}/providers/microsoft/v1/systemone`. |
| 1-decision-models | none by default (`DECISIONS_API_DEPLOYMENT_NAME`) | Optional Decisions API. Learn lists only `gpt-6-luna`, below the workshop's GPT 6.1 floor, so the workshop doesn't deploy it and the notebook prints SKIP. |
| 1-decision-models | your light chat model (`AZURE_AI_LIGHT_MODEL_DEPLOYMENT_NAME`, else `AZURE_AI_MODEL_DEPLOYMENT_NAME`) | The generative comparison. |
| 2-model-bake-off | your chat deployments (`AZURE_AI_MODEL_DEPLOYMENT_NAME`, `AZURE_AI_LIGHT_MODEL_DEPLOYMENT_NAME`, `AZURE_AI_AGENTIC_MODEL_DEPLOYMENT_NAME`; all `gpt-6.1-sol` for now, see the note below the table) | The candidates. |
| 2-model-bake-off | optional partner model (`CLAUDE_MODEL_DEPLOYMENT_NAME` = `claude-sonnet-5-5`, or `BAKEOFF_PARTNER_DEPLOYMENT`) | Anthropic Messages API on the resource of `CLAUDE_PROJECT_ENDPOINT` (defaults to `FOUNDRY_PROJECT_ENDPOINT`); needs an eligible subscription. |
| 2-model-bake-off | `Microsoft-Decision-1.1` | The judge. |
| 3-fine-tuning-rft | your light chat model (`AZURE_AI_LIGHT_MODEL_DEPLOYMENT_NAME`, else `AZURE_AI_MODEL_DEPLOYMENT_NAME`) | The baseline. Training needs `RFT_BASE_MODEL` (no default): a GA RFT base from Learn's supported models table, in a supported region. On 2026-12-15 no GPT 6.1 or later model supports RFT; the GA OpenAI base listed is `o4-mini`. |
| 4-voice-and-speech | managed `gpt-realtime` (no deployment of your own; override with `FOUNDRY_VOICE_AGENT_MODEL`) | The voice agent model. |

**Known issue (2026-12-15):** since 2026-11-17, GPT 6.2 models can return empty output on the Foundry project route ([azure-sdk-for-python #49169](https://github.com/Azure/azure-sdk-for-python/issues/49169)), so every GPT role in `.env` uses `gpt-6.1-sol` until that is fixed.

## References

- [Decisions API how-to (Learn)](https://learn.microsoft.com/azure/foundry/openai/how-to/decisions)
- [Foundry Models sold directly by Azure (Learn)](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure)
- [MicroHack: Decision Models challenge](https://github.com/microsoft/MicroHack/tree/main/03-Azure/01-04-AI/14_Decision_Models_Retail_Marketplace) (MIT)
