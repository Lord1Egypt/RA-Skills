param(
    [string]$InputPath,
    [string]$Text,
    [ValidateSet('audit','upload','publish','share','send','commit','summarize')]
    [string]$Action = 'audit',
    [ValidateSet('local','internal','external_cloud','external_partner','public_web','public_repo','unknown')]
    [string]$Destination = 'unknown',
    [ValidateSet('audit','sanitize','gate')]
    [string]$Mode = 'gate',
    [ValidateSet('workbuddy','generic','qoder','trae')]
    [string]$HostProfile = 'workbuddy',
    [string]$Policy = 'workbuddy_contract_policy',
    [ValidateSet('AUTO','CPU','GPU','NPU')]
    [string]$Device = 'AUTO',
    [string]$PolicyPath,
    [string]$ModelPath,
    [string]$OutputDir,
    [switch]$IncludeModelTrace,
    [switch]$NoSanitizedCopy,
    [switch]$NoStartServer,
    [switch]$Compact,
    [switch]$RenderHtml,
    [string]$HtmlOutput,
    [switch]$Continue,
    [switch]$OfflineSetup,
    [switch]$SkipEnvironmentInstall
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'

if ([string]::IsNullOrWhiteSpace($InputPath) -and [string]::IsNullOrWhiteSpace($Text)) {
    throw 'Provide -InputPath or -Text.'
}
if (-not [string]::IsNullOrWhiteSpace($InputPath) -and -not [string]::IsNullOrWhiteSpace($Text)) {
    throw 'Choose only one of InputPath or Text.'
}

$python = $env:LOCALSHIELD_PYTHON
if ([string]::IsNullOrWhiteSpace($python)) {
    $root = Split-Path -Parent $PSScriptRoot
    $runtimePython = Join-Path $root '.runtime\venv\Scripts\python.exe'
    if (Test-Path -LiteralPath $runtimePython) {
        $python = $runtimePython
    } elseif (-not $SkipEnvironmentInstall) {
        $installer = Join-Path $PSScriptRoot 'install-env.ps1'
        $python = (& $installer -Continue:$Continue -Offline:$OfflineSetup | Select-Object -Last 1).Trim()
    } else {
        $candidate = Get-Command python -ErrorAction SilentlyContinue
        if ($candidate) { $python = $candidate.Source }
    }
}
if ([string]::IsNullOrWhiteSpace($python)) {
    throw 'Python was not found. Set LOCALSHIELD_PYTHON or install Python 3.10+.'
}

$client = Join-Path $PSScriptRoot 'client.py'
$argsList = @($client, '--action', $Action, '--destination', $Destination, '--mode', $Mode, '--host', $HostProfile, '--policy', $Policy, '--device', $Device)
if (-not [string]::IsNullOrWhiteSpace($InputPath)) { $argsList += @('--input', $InputPath) }
if (-not [string]::IsNullOrWhiteSpace($Text)) { $argsList += @('--text', $Text) }
if (-not [string]::IsNullOrWhiteSpace($PolicyPath)) { $argsList += @('--policy-path', $PolicyPath) }
if (-not [string]::IsNullOrWhiteSpace($ModelPath)) { $argsList += @('--model-path', $ModelPath) }
if (-not [string]::IsNullOrWhiteSpace($OutputDir)) { $argsList += @('--output-dir', $OutputDir) }
if ($IncludeModelTrace) { $argsList += '--include-model-trace' }
if ($NoSanitizedCopy) { $argsList += '--no-sanitized-copy' }
if ($NoStartServer) { $argsList += '--no-start-server' }
if ($Compact) { $argsList += '--compact' }
if ($RenderHtml) { $argsList += '--render-html' }
if (-not [string]::IsNullOrWhiteSpace($HtmlOutput)) { $argsList += @('--html-output', $HtmlOutput) }

& $python @argsList
exit $LASTEXITCODE
