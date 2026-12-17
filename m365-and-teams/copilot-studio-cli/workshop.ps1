param(
    [ValidateSet('Check','Create','Register','Deploy','Publish','Test','CleanupHelp')][string]$Step = 'Check',
    [string]$EnvironmentId = $env:COPILOT_STUDIO_ENVIRONMENT_ID,
    [string]$Cli = 'msagent',
    [string]$VerifiedModel = $env:COPILOT_STUDIO_VERIFIED_MODEL
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$project = Join-Path $repo '.validation-run/T6-11-claims'
$receiptPath = Join-Path $repo '.validation-run/T6-11-claims.receipt.json'
$name = 'Fabrikam Claims Workshop'
$deployment = 'workshop-dev'
$configPath = Join-Path $project '.config/agent.config.json'
if (-not (Get-Command $Cli -ErrorAction SilentlyContinue)) {
    Write-Output 'SKIP T6-11: msagent is absent. Install the pinned CLI with .NET 10; see README.'
    exit 0
}
function Run-Cli([string[]]$Arguments) {
    & $Cli @Arguments
    if ($LASTEXITCODE -ne 0) { throw "msagent failed at step $Step (exit $LASTEXITCODE). Keep the result and reconcile before retrying." }
}
function Get-WorkshopTargetHash {
    if (-not (Test-Path -LiteralPath $configPath -PathType Leaf)) {
        throw 'The CLI target configuration is missing. Inspect the returned workspace before continuing.'
    }
    return (Get-FileHash -LiteralPath $configPath -Algorithm SHA256).Hash
}
function Save-WorkshopTarget {
    $receipt.configHash = Get-WorkshopTargetHash
    $receipt | ConvertTo-Json | Set-Content $receiptPath -Encoding utf8
}
if ($Step -eq 'Check') {
    Run-Cli @('--version')
    Run-Cli @('auth','status')
    Run-Cli @('env','list','--non-interactive','--json')
    Write-Output 'Read-only checks finished. Confirm tenant, nonproduction environment, credits, and model in the portal; no agent was created.'
    exit 0
}
if ([string]::IsNullOrWhiteSpace($EnvironmentId)) {
    Write-Output 'SKIP T6-11: set COPILOT_STUDIO_ENVIRONMENT_ID to the dedicated nonproduction workshop environment.'
    exit 0
}
$common = @('--project',$project,'--agent-name',$name,'--deployment-name',$deployment)
if ($Step -notin @('Create','CleanupHelp')) {
    if (-not (Test-Path $receiptPath)) { throw 'No workshop create receipt. Inspect the owned target before any deployment or query.' }
    $receipt = Get-Content $receiptPath -Raw | ConvertFrom-Json
    if ($receipt.environmentId -ne $EnvironmentId -or $receipt.project -ne $project -or
        $receipt.agentName -ne $name -or $receipt.createStatus -ne 'created') {
        throw 'Creation receipt does not match the exact workshop environment/project. Reconcile before continuing.'
    }
    if ($receipt.configHash -ne (Get-WorkshopTargetHash)) {
        throw 'The target configuration changed after the previous recorded step. Inspect it before continuing.'
    }
}
switch ($Step) {
    'Create' {
        if ((Test-Path $project) -or (Test-Path $receiptPath)) { throw 'Workshop project or creation intent exists. Inspect the prior result instead of creating a duplicate.' }
        $instructions = Get-Content (Join-Path $PSScriptRoot 'claims-instructions.md') -Raw
        New-Item -ItemType Directory -Force (Split-Path $receiptPath) | Out-Null
        $receipt = [ordered]@{ environmentId=$EnvironmentId;project=$project;agentName=$name;createStatus='attempted';createdAt=[DateTime]::UtcNow.ToString('o') }
        $receipt | ConvertTo-Json | Set-Content $receiptPath -Encoding utf8
        $result = Run-Cli @('agent','create','--agent-type','MCSAgent','--agent-name',$name,
            '--description','Synthetic claims intake for adjuster review.','--initial-prompt',$instructions,
            '--environment-id',$EnvironmentId,'--project',$project,'--json','--non-interactive')
        $result | Set-Content ($project + '.create-result.json') -Encoding utf8
        $receipt.createStatus='created'
        Save-WorkshopTarget
        $result
    }
    'Register' {
        Run-Cli (@('deployment','create') + $common + @('--deployment-type','dev','--environment-id',$EnvironmentId,'--json','--non-interactive'))
        Save-WorkshopTarget
    }
    'Deploy' {
        Run-Cli (@('agent','deploy') + $common + @('--json','--non-interactive'))
        Save-WorkshopTarget
    }
    'Publish' {
        Run-Cli (@('agent','deploy') + $common + @('--publish','--json','--non-interactive'))
        Save-WorkshopTarget
    }
    'Test' {
        if ($VerifiedModel -notmatch '^gpt-(\d+)\.(\d+)(?:-[a-z0-9]+)+$' -or
            ([int]$Matches[1] -lt 6) -or ([int]$Matches[1] -eq 6 -and [int]$Matches[2] -lt 1)) {
            throw "Before live queries, verify GPT 6.1 or later in the agent's portal model settings and set COPILOT_STUDIO_VERIFIED_MODEL. If unavailable, SKIP live testing."
        }
        $cases = Get-Content (Join-Path $PSScriptRoot 'cases.json') -Raw | ConvertFrom-Json
        $case = $cases[0]
        $output = & $Cli test ask @common --environment-id $EnvironmentId --query $case.prompt --plain --non-interactive 2>&1
        if ($LASTEXITCODE -ne 0) { throw 'Live query failed; this is not a pass.' }
        $answer = $output -join "`n"
        foreach ($text in $case.mustContain) { if (-not $answer.Contains($text,[StringComparison]::OrdinalIgnoreCase)) { throw "Missing expected phrase: $text" } }
        foreach ($text in $case.mustNotContain) { if ($answer.Contains($text,[StringComparison]::OrdinalIgnoreCase)) { throw "Disallowed authority claim: $text" } }
        Write-Output $answer
        Write-Output 'PASS: synthetic intake answer met the narrow text assertions. Review factuality and authority manually.'
    }
    'CleanupHelp' { Run-Cli @('agent','delete','--help'); Write-Output 'Use the actual create/deploy result to delete only this workshop agent. Local file deletion does not remove the cloud agent.' }
}
