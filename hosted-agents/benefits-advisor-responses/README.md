# Employee Benefits Advisor — Responses agent

A **Microsoft Foundry hosted agent** using the **Responses** protocol: multi-turn, streaming,
model-directed tools. Adds a **Foundry Toolbox** (web search + code interpreter) and **Foundry
Skills** (embedded `SKILL.md` guidance). Good for interactive advisory and research.

## Files
- `main.py` — builds the agent and serves it on `ResponsesHostServer` (Toolbox + Skills wired in)
- `provision_skills.py` — registers the Skills with the project (`project_client.skills`)
- `skills/<name>/SKILL.md` — cost-analysis + regulatory-guidance skills
- `azure.yaml` — unified azd project file: existing project, model deployment, agent definition (protocol 2.0.0, env, source deploy) and the Toolbox
- `requirements.txt` — local and Foundry remote-build dependencies
- `Dockerfile` — optional container-based deployment path (not used by the source-code steps below)
- `test_local.py` — build the agent and run one turn against your project

## Run locally
```bash
# from repo root, workshop venv active, after `az login`
python hosted-agents/benefits-advisor-responses/test_local.py
```
Optional tools/skills (repo-root `.env`): `TOOLBOX_NAME=benefits-advisor-tools`,
`SKILL_NAMES=cost-analysis-methodology,regulatory-guidance`. If unset, the agent still runs
(without tools/skills). Full host server: `pip install -r requirements.txt && python main.py` (port 8088).

## Deploy to Azure

Follow the shared [Microsoft Foundry source-code deployment prerequisites](../README.md#deploy-to-microsoft-foundry-azure). From the repository root, provision the Toolbox and managed Skills
first, then deploy the checked-in `benefits-advisor-responses` agent with Responses 2.0.0:

```powershell
# Load the repo-root .env into this shell so azd receives FOUNDRY_PROJECT_ENDPOINT
Get-Content (Join-Path (git rev-parse --show-toplevel) ".env") |
	Where-Object { $_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$' } |
	ForEach-Object { Set-Item "env:$($Matches[1])" $Matches[2].Trim().Trim('"') }
if (-not $env:FOUNDRY_PROJECT_ENDPOINT) { throw "Set FOUNDRY_PROJECT_ENDPOINT in the repo-root .env first." }

$env:TOOLBOX_NAME = "benefits-advisor-tools"
python AgentOps/src/tools/toolbox_config.py
python hosted-agents/benefits-advisor-responses/provision_skills.py

Push-Location hosted-agents/benefits-advisor-responses

# First deployment in this directory only. Skip these three lines when the azd environment exists.
azd env new benefits-advisor-responses --subscription $SubscriptionId --location <region>
azd env set FOUNDRY_PROJECT_ENDPOINT $env:FOUNDRY_PROJECT_ENDPOINT
azd env set AZURE_AI_MODEL_DEPLOYMENT_NAME gpt-6.1-sol
azd up

Pop-Location
```

Wait until the new version is **`active`** before testing. The source ZIP must contain `main.py`,
`requirements.txt`, and `skills/*/SKILL.md` at its root. The deployment environment must contain
`AZURE_AI_MODEL_DEPLOYMENT_NAME=gpt-6.1-sol`, `TOOLBOX_NAME=benefits-advisor-tools`, and
`SKILL_NAMES=cost-analysis-methodology,regulatory-guidance`.

## Test the Azure deployment

This is the **Responses** protocol: multi-turn, streaming, model-directed tools. Ask conversational questions; it computes/searches and replies with tables.

```powershell
# Load the repo-root .env into this shell (run from anywhere inside the repo)
Get-Content (Join-Path (git rev-parse --show-toplevel) ".env") |
	Where-Object { $_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$' } |
	ForEach-Object { Set-Item "env:$($Matches[1])" $Matches[2].Trim().Trim('"') }
$Endpoint = $env:FOUNDRY_PROJECT_ENDPOINT.TrimEnd("/")
$Token = az account get-access-token --resource https://ai.azure.com --query accessToken -o tsv
$Headers = @{ Authorization = "Bearer $Token"; "Content-Type" = "application/json" }
$Body = @{
	input = "Use code_interpreter to project the annual cost of 8 extra leave days for 250 staff at 8 hours/day and 60 CU/hour."
	stream = $false
} | ConvertTo-Json

Invoke-RestMethod -Method Post `
	-Uri "$Endpoint/agents/benefits-advisor-responses/endpoint/protocols/openai/responses?api-version=v1" `
	-Headers $Headers `
	-Body $Body `
	-ResponseHeadersVariable ResponseHeaders

$ResponseHeaders["x-agent-session-id"]
```

Success is HTTP 200. For the prompt above, inspect `output` for `function_call`,
`function_call_output`, and `message`, with tool name `code_interpreter` and result `960000`.
Run question 4 below and confirm a `web_search` call plus current source URLs to validate the other
Toolbox capability.

More sample questions to try:

| # | Question | Exercises |
|---|----------|-----------|
| 1 | `Compare adding dental+vision vs a wellness stipend for 500 employees — show a cost table.` | code_interpreter + tables |
| 2 | `Project the annual cost of raising leave from 12 to 20 days for 250 staff at 60 CU/hr.` | calculation + assumptions |
| 3 | `What is a P50 benefits cost benchmark and how do I move from P25 to P50?` | skills knowledge |
| 4 | `Find current 2026 market trends for parental-leave top-ups and summarize.` | web_search (needs Toolbox) |

Call from Python (OpenAI-compatible Responses endpoint; save as a `.py` file inside the repo so
`load_dotenv()` finds the repo-root `.env`):
```python
import os
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

load_dotenv()
c = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=DefaultAzureCredential(), allow_preview=True)
oai = c.get_openai_client(agent_name="benefits-advisor-responses")
print(oai.responses.create(input="Benchmark dental coverage cost for 300 staff.", model=os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"]).output_text)
```
Tool questions (#1, #4) need a Toolbox: redeploy with `TOOLBOX_NAME` set; without it the agent still answers from reasoning + skills.
