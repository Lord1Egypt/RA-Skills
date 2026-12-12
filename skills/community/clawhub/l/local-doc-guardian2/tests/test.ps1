$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $PSScriptRoot
$Runtime = Join-Path $Root '.runtime'
$Cache = Join-Path $Runtime 'cache'
$env:TEMP = Join-Path $Cache 'tmp'
$env:TMP = $env:TEMP
$env:PYTHONUTF8 = '1'
New-Item -ItemType Directory -Force -Path $env:TEMP | Out-Null

$Python = Join-Path $Runtime 'venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python)) {
    $Python = (Get-Command python).Source
}

Push-Location $Root
try {
    & $Python -m unittest discover -s tests -p 'test_*.py' -v
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}

