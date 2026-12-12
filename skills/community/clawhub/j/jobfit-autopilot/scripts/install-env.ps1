$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $PSScriptRoot
$Venv = Join-Path $Root '.runtime\venv'
$Python = Join-Path $Venv 'Scripts\python.exe'
$ReadyMarker = Join-Path $Venv '.jobfit-requirements-ready'
$RequirementsHash = (Get-FileHash (Join-Path $Root 'requirements.txt') -Algorithm SHA256).Hash

$uv = Get-Command uv -ErrorAction SilentlyContinue
$uvPath = if ($uv) { $uv.Source } else { Join-Path $env:USERPROFILE '.local\bin\uv.exe' }
if (-not (Test-Path $uvPath)) {
    Write-Output 'uv is required to create the isolated Python 3.11 environment. Install uv, then rerun scripts\run.ps1.'
    Write-Output 'Recommended: powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"'
    exit 1
}

if (-not (Test-Path $Python)) {
    & $uvPath python install 3.11
    & $uvPath venv --python 3.11 $Venv
}
& $uvPath pip install --python $Python -r (Join-Path $Root 'requirements.txt')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Set-Content -LiteralPath $ReadyMarker -Value $RequirementsHash -Encoding UTF8
