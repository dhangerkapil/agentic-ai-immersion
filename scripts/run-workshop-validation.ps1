<#
.SYNOPSIS
    Run workshop notebooks and tests using module readiness prerequisites.
.DESCRIPTION
    Run the readiness check first. Missing or non-PASS checks produce SKIP.
    Demo readiness cannot authorize execution. Notebooks execute to copies in
    a unique .validation-run folder. JSON and Markdown distinguish PASS, FAIL,
    SKIP and dry-run READY. Source notebooks and the committed validation report
    are not overwritten by default. Exit codes: 0 complete pass or valid plan,
    1 failures, 2 invalid input, 3 incomplete because items were skipped.
.PARAMETER Timeout
    Notebook execution limit per cell, in seconds (default 900). The entire
    notebook command also has a wall-clock bound of Timeout + StartupTimeout
    + 30 seconds (1110 seconds by default), including imports and all cells.
    Hosted tests and pytest have a whole-command bound of Timeout + 30 seconds.
.PARAMETER StartupTimeout
    Maximum notebook kernel startup time, in seconds (default 180). This is
    included in the whole-notebook bound; it is not an additional retry budget.
.EXAMPLE
    pwsh -NoProfile -File scripts/run-workshop-validation.ps1 -DryRun
.EXAMPLE
    pwsh -NoProfile -File scripts/run-workshop-validation.ps1 -Modules T1-01 -ReadinessPath .readiness/readiness.json
#>
[CmdletBinding()]
param(
    [ValidateRange(1, 86400)][int]$Timeout = 900,
    [ValidateRange(1, 3600)][int]$StartupTimeout = 180,
    [string[]]$Areas,
    [string[]]$Modules,
    [string]$PythonPath,
    [string]$KernelName = 'agentic-ai-immersion',
    [string]$RunDirectory,
    [string]$ReportPath,
    [string]$JsonReportPath,
    [string]$ReadinessPath,
    [ValidateRange(1, 720)][int]$ReadinessMaxAgeHours = 24,
    [switch]$DryRun,
    [switch]$SkipHostedTests,
    [switch]$SkipAgentOps
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$py = if ($PythonPath) { $PythonPath } elseif ($env:OS -eq 'Windows_NT') {
    Join-Path $root '.venv/Scripts/python.exe'
} else { Join-Path $root '.venv/bin/python' }
if (-not (Test-Path -LiteralPath $py -PathType Leaf)) {
    Write-Error 'Workshop Python not found. Set -PythonPath to an installed Python executable.' -ErrorAction Continue
    exit 2
}
$arguments = @((Join-Path $PSScriptRoot 'readiness/validation_runner.py'), '--repo-root', $root,
    '--timeout', "$Timeout", '--startup-timeout', "$StartupTimeout", '--kernel-name', $KernelName,
    '--readiness-max-age-hours', "$ReadinessMaxAgeHours")
if ($Areas) { $arguments += '--areas'; $arguments += $Areas }
if ($Modules) { $arguments += '--modules'; $arguments += $Modules }
if ($RunDirectory) { $arguments += @('--run-directory', $RunDirectory) }
if ($ReportPath) { $arguments += @('--report-path', $ReportPath) }
if ($JsonReportPath) { $arguments += @('--json-report-path', $JsonReportPath) }
if ($ReadinessPath) { $arguments += @('--readiness-json', $ReadinessPath) }
if ($DryRun) { $arguments += '--dry-run' }
if ($SkipHostedTests) { $arguments += '--skip-hosted-tests' }
if ($SkipAgentOps) { $arguments += '--skip-agentops' }
& $py @arguments
exit $LASTEXITCODE
