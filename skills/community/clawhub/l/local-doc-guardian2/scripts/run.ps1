$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $PSScriptRoot
$Runtime = Join-Path $Root '.runtime'
$Cache = Join-Path $Runtime 'cache'

$env:DOC_GUARDIAN_RUNTIME = $Runtime
$env:UV_CACHE_DIR = Join-Path $Cache 'uv'
$env:UV_PYTHON_INSTALL_DIR = Join-Path $Runtime 'python'
$env:PIP_CACHE_DIR = Join-Path $Cache 'pip'
$env:HF_HOME = Join-Path $Cache 'huggingface'
$env:MODELSCOPE_CACHE = Join-Path $Cache 'modelscope'
$env:XDG_CACHE_HOME = Join-Path $Cache 'xdg'
$env:TMP = Join-Path $Cache 'tmp'
$env:TEMP = $env:TMP
$env:PYTHONUTF8 = '1'

New-Item -ItemType Directory -Force -Path $Runtime, $Cache, $env:TMP | Out-Null

& (Join-Path $PSScriptRoot 'install-env.ps1')
if ($LASTEXITCODE -ne 0) { exit 1 }

$Python = Join-Path $Runtime 'venv\Scripts\python.exe'
& $Python (Join-Path $PSScriptRoot 'client.py') @args
exit $LASTEXITCODE

