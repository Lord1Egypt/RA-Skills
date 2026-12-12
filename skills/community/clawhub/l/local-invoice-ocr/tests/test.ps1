# test.ps1 — end-to-end test: synthetic samples -> run.ps1 -> Excel
$ErrorActionPreference = 'Stop'

$TestDir  = $PSScriptRoot
$Root     = Split-Path -Parent $TestDir
$RunPs1   = Join-Path $Root 'scripts\run.ps1'
$Samples  = Join-Path $TestDir 'samples'
$OutXlsx  = Join-Path $TestDir 'out\发票汇总_test.xlsx'

$info   = Get-Content (Join-Path $Root 'info.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$python = Join-Path $env:USERPROFILE ".openvino\venv\$($info.venv_name)\Scripts\python.exe"

Write-Output '=== [1/3] generating synthetic samples ==='
& $python -X utf8 (Join-Path $TestDir 'make_samples.py')
if ($LASTEXITCODE -ne 0) { Write-Output 'FAIL: sample generation'; exit 1 }

Write-Output '=== [2/3] running skill end-to-end ==='
if (Test-Path $OutXlsx) { Remove-Item $OutXlsx -Force }
& $RunPs1 $Samples -o $OutXlsx --json
$code = $LASTEXITCODE

if ($code -eq 3) {
    Write-Output 'Model still downloading. Re-run after: scripts\run.ps1 --continue'
    exit 3
}
if ($code -ne 0) { Write-Output "FAIL: run.ps1 exit code $code"; exit 1 }

Write-Output '=== [3/3] verifying output ==='
if (-not (Test-Path $OutXlsx)) { Write-Output 'FAIL: Excel not produced'; exit 1 }
Write-Output "PASS: $OutXlsx"
exit 0
