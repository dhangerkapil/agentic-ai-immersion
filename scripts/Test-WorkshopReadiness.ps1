<#
.SYNOPSIS
Runs the same read-only readiness engine as the Python entry point.
.EXAMPLE
pwsh -File scripts/Test-WorkshopReadiness.ps1 -Demo
#>
[CmdletBinding()]
param(
    [switch]$Demo,
    [switch]$Offline,
    [string]$PythonPath,
    [string]$OutputDirectory,
    [string]$EnvFile,
    [string[]]$Modules,
    [ValidateRange(1,300)][int]$Timeout = 90
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if ($Demo -and $Offline) { throw 'Choose either Demo or Offline.' }
if (-not $PythonPath) {
    $candidate = if ($env:OS -eq 'Windows_NT') { Join-Path $root '.venv/Scripts/python.exe' } else { Join-Path $root '.venv/bin/python' }
    $PythonPath = if (Test-Path -LiteralPath $candidate) { $candidate } else { 'python' }
}
$arguments = @((Join-Path $PSScriptRoot 'readiness/check_readiness.py'), '--timeout', "$Timeout")
if ($Demo) { $arguments += '--demo' }
if ($Offline) { $arguments += '--offline' }
if ($OutputDirectory) { $arguments += @('--output-dir', $OutputDirectory) }
if ($EnvFile) { $arguments += @('--env-file', $EnvFile) }
if ($Modules) { $arguments += '--modules'; $arguments += $Modules }
& $PythonPath @arguments
exit $LASTEXITCODE
