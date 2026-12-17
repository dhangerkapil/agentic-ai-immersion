# Employee Benefits Review — Invocations agent

A minimal **Microsoft Foundry hosted agent** using the **Invocations** protocol: one structured
request → one structured response (fire-and-forget, no tools, deterministic). Good for batch jobs
and API-to-API pipelines.

## Files
- `main.py` — builds the agent (`FoundryChatClient` → `Agent`) and serves it on `InvocationsHostServer`
- `azure.yaml` — unified azd project file: existing project, model deployment, agent definition (protocol 2.0.0, env, source deploy)
- `requirements.txt` — local and Foundry remote-build dependencies
- `Dockerfile` — optional container-based deployment path (not used by the source-code steps below)
- `test_local.py` — build the agent and run one review against your project (no deploy needed)

## Run locally
```bash
# from repo root, workshop venv active, after `az login`
python hosted-agents/benefits-review-invocations/test_local.py
```
Reads the repo-root `.env` (needs `FOUNDRY_PROJECT_ENDPOINT` + `AZURE_AI_MODEL_DEPLOYMENT_NAME`).
Run the full host server with `pip install -r requirements.txt && python main.py` (port 8088).

## Deploy to Azure

Follow the shared [Microsoft Foundry source-code deployment prerequisites](../README.md#deploy-to-microsoft-foundry-azure), then run the following from the repository root. This deploys the
checked-in name `benefits-review-invocations` with Python 3.13 remote build and Invocations 2.0.0.

```powershell
# Load the repo-root .env into this shell so azd receives FOUNDRY_PROJECT_ENDPOINT
Get-Content (Join-Path (git rev-parse --show-toplevel) ".env") |
	Where-Object { $_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$' } |
	ForEach-Object { Set-Item "env:$($Matches[1])" $Matches[2].Trim().Trim('"') }
if (-not $env:FOUNDRY_PROJECT_ENDPOINT) { throw "Set FOUNDRY_PROJECT_ENDPOINT in the repo-root .env first." }

Push-Location hosted-agents/benefits-review-invocations

# First deployment in this directory only. Skip these three lines when the azd environment exists.
azd env new benefits-review-invocations --subscription $SubscriptionId --location <region>
azd env set FOUNDRY_PROJECT_ENDPOINT $env:FOUNDRY_PROJECT_ENDPOINT
azd env set AZURE_AI_MODEL_DEPLOYMENT_NAME gpt-6.1-sol
azd up

Pop-Location
```

Wait until the new version is **`active`** before testing. The remote-build ZIP must have
`main.py` and `requirements.txt` at its root; don't wrap them in another folder. A code or manifest
change creates a new version, so select the latest active version in the portal.

## Test the Azure deployment

This is the **Invocations** protocol: send one structured benefits program, get one Markdown review back. The payload must be **JSON with a `message` field** (malformed JSON, a non-object body or a missing/non-string `message` returns HTTP 400 — the `agent-framework-foundry-hosting` Invocations parser validates the body). The reply is JSON `{"response": "..."}`. The request format is defined by `agent-framework-foundry-hosting`, not by `azure-ai-agentserver-invocations`; this sample pins the current release, so keep `{"message": ...}` and re-test the request body whenever you bump the `agent-framework-foundry-hosting` pin.

```powershell
# Load the repo-root .env into this shell (run from anywhere inside the repo)
Get-Content (Join-Path (git rev-parse --show-toplevel) ".env") |
	Where-Object { $_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$' } |
	ForEach-Object { Set-Item "env:$($Matches[1])" $Matches[2].Trim().Trim('"') }
$Endpoint = $env:FOUNDRY_PROJECT_ENDPOINT.TrimEnd("/")
$Token = az account get-access-token --resource https://ai.azure.com --query accessToken -o tsv
$Headers = @{ Authorization = "Bearer $Token"; "Content-Type" = "application/json" }
$Body = @{ message = "Review this employee benefits program: 200-employee fintech; basic health (employee only), 5% match, 12 days leave, no life/dental/parental." } | ConvertTo-Json

Invoke-RestMethod -Method Post `
	-Uri "$Endpoint/agents/benefits-review-invocations/endpoint/protocols/invocations?api-version=v1" `
	-Headers $Headers `
	-Body $Body `
	-ResponseHeadersVariable ResponseHeaders

$ResponseHeaders["x-agent-session-id"]
```

Success is HTTP 200 with all five sections: **Summary**, **Strengths**, **Gaps**,
**Benchmark Positioning**, and **Recommendations**. Save the `x-agent-session-id` response header
when troubleshooting; it identifies the hosted container session.

More sample payloads to try:

| # | Payload (one structured request) | Expect |
|---|----------------------------------|--------|
| 1 | `Review: 1,000-employee manufacturer; full-family health, 8% pension match, 25 days leave, 2x life, income protection, no wellness budget.` | Strong P50–P75 positioning; gap = wellness |
| 2 | `Review: 30-person startup; stipend-only health, no retirement plan, unlimited leave, equity-heavy comp.` | Gaps in retirement + risk benefits; quick-win recs |
| 3 | `Review: 500-employee retailer; family health, 4% match, 15 days leave, dental, no parental, no income protection.` | Below-market match + parental gap |

Review output sections: **Summary → Strengths → Gaps → Benchmark Positioning (P25/P50/P75) → Recommendations**. It states assumptions and never asks follow-ups (deterministic, single-shot).
