$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Runtime = Join-Path $Root ".runtime"
$Cache = Join-Path $Runtime "cache"
$Venv = Join-Path $Runtime "venv"
$Python = Join-Path $Venv "Scripts\python.exe"
$Stamp = Join-Path $Runtime "requirements.sha256"
$RequirementsPath = Join-Path $Root "requirements.txt"

New-Item -ItemType Directory -Force -Path $Runtime, $Cache | Out-Null

$env:UV_CACHE_DIR = Join-Path $Cache "uv"
$env:UV_PYTHON_INSTALL_DIR = Join-Path $Runtime "python"
$env:PIP_CACHE_DIR = Join-Path $Cache "pip"
$env:TMP = Join-Path $Cache "tmp"
$env:TEMP = $env:TMP
New-Item -ItemType Directory -Force -Path $env:UV_CACHE_DIR, $env:UV_PYTHON_INSTALL_DIR, $env:PIP_CACHE_DIR, $env:TMP | Out-Null

$UvCommand = Get-Command "uv" -ErrorAction SilentlyContinue
if (-not $UvCommand) {
    Write-Error "uv was not found. Install uv and keep its runtime cache on the current project drive."
    exit 1
}

$Info = Get-Content (Join-Path $Root "info.json") -Raw -Encoding UTF8 | ConvertFrom-Json
if (-not (Test-Path -LiteralPath $Python)) {
    & $UvCommand.Source venv --python $Info.python_version $Venv
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

$RequirementFiles = @($RequirementsPath)
$WheelDir = Join-Path $Root "wheels"
$WheelFiles = @(Get-ChildItem -LiteralPath $WheelDir -Filter "*.whl" -File -ErrorAction SilentlyContinue)
$HashInput = foreach ($File in $RequirementFiles) {
    (Get-FileHash -Algorithm SHA256 -LiteralPath $File).Hash
}
$HashInput += foreach ($Wheel in $WheelFiles) {
    (Get-FileHash -Algorithm SHA256 -LiteralPath $Wheel.FullName).Hash
}
$Sha256 = [System.Security.Cryptography.SHA256]::Create()
try {
    $CurrentHashBytes = $Sha256.ComputeHash(
        [System.Text.Encoding]::UTF8.GetBytes(($HashInput -join [Environment]::NewLine))
    )
}
finally {
    $Sha256.Dispose()
}
$CurrentHash = [System.BitConverter]::ToString($CurrentHashBytes).Replace([string][char]45, [string]::Empty).ToLowerInvariant()
$InstalledHash = if (Test-Path -LiteralPath $Stamp) { (Get-Content -Raw -LiteralPath $Stamp).Trim() } else { $null }

if ($CurrentHash -ne $InstalledHash) {
    & $UvCommand.Source pip install --python $Python -r $RequirementsPath
    if ($LASTEXITCODE -ne 0) { exit 1 }
    foreach ($Wheel in $WheelFiles) {
        & $UvCommand.Source pip install --python $Python --no-deps $Wheel.FullName
        if ($LASTEXITCODE -ne 0) { exit 1 }
    }
    Set-Content -LiteralPath $Stamp -Value $CurrentHash -Encoding UTF8
}

exit 0
