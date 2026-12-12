param(
    [string]$BasePython,
    [switch]$Continue,
    [switch]$Offline
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'

$root = Split-Path -Parent $PSScriptRoot
$runtimeDir = Join-Path $root '.runtime'
$venvDir = Join-Path $runtimeDir 'venv'
$venvPython = Join-Path $venvDir 'Scripts\python.exe'
$requirements = Join-Path $root 'requirements.txt'
$marker = Join-Path $runtimeDir 'requirements.sha256'

if ([string]::IsNullOrWhiteSpace($BasePython)) {
    $candidate = Get-Command python -ErrorAction SilentlyContinue
    if ($candidate) { $BasePython = $candidate.Source }
}
if ([string]::IsNullOrWhiteSpace($BasePython)) {
    throw 'Python 3.10-3.13 was not found. Install Python or pass -BasePython.'
}

$version = & $BasePython -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ($LASTEXITCODE -ne 0) { throw 'Unable to query the base Python version.' }
$parts = $version.Trim().Split('.')
$major = [int]$parts[0]
$minor = [int]$parts[1]
if ($major -ne 3 -or $minor -lt 10 -or $minor -gt 13) {
    throw "LocalShield requires Python 3.10-3.13; found $version."
}

New-Item -ItemType Directory -Path $runtimeDir -Force | Out-Null
if (-not (Test-Path -LiteralPath $venvPython)) {
    & $BasePython -m venv $venvDir
    if ($LASTEXITCODE -ne 0) { throw 'Failed to create the LocalShield virtual environment.' }
}

$requirementsHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $requirements).Hash
$installedHash = if (Test-Path -LiteralPath $marker) { (Get-Content -Raw -LiteralPath $marker).Trim() } else { '' }
$importsOk = $false
if ($installedHash -eq $requirementsHash -and -not $Continue) {
    & $venvPython -c "import openvino, numpy, pypdf, docx, fitz"
    $importsOk = $LASTEXITCODE -eq 0
}
if (-not $importsOk) {
    $pipArgs = @('-m','pip','install','--disable-pip-version-check','--requirement',$requirements)
    if ($Offline) {
        $wheelhouse = Join-Path $root 'wheels'
        if (-not (Test-Path -LiteralPath $wheelhouse)) {
            throw 'Offline first-time setup requires a populated wheels directory.'
        }
        $pipArgs += @('--no-index','--find-links',$wheelhouse)
    }
    & $venvPython @pipArgs
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
    Set-Content -LiteralPath $marker -Value $requirementsHash -Encoding ASCII
}

Write-Output $venvPython
