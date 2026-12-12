$ErrorActionPreference = 'Stop'

# WorkBuddy can host this script from a legacy Windows console.  Set both the
# PowerShell and Python sides to UTF-8 so JSON containing Chinese text survives
# the process boundary unchanged.
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = $OutputEncoding
$env:PYTHONUTF8 = '1'

$Root = Split-Path -Parent $PSScriptRoot
& (Join-Path $PSScriptRoot 'install-env.ps1')
if ($LASTEXITCODE -ne 0) { exit 1 }
$Python = Join-Path $Root '.runtime\venv\Scripts\python.exe'
& $Python (Join-Path $Root 'client\client.py') @args
exit $LASTEXITCODE
