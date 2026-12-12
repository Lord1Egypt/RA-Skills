param(
    [string]$BasePython,
    [switch]$Continue,
    [switch]$Offline
)

$ErrorActionPreference = 'Stop'
$installer = Join-Path $PSScriptRoot 'install-env.ps1'
& $installer -BasePython $BasePython -Continue:$Continue -Offline:$Offline
exit $LASTEXITCODE
