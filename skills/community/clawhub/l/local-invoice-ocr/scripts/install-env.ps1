# install-env.ps1 — create/verify the Python env for this skill
$ErrorActionPreference = 'Stop'

$Root     = Split-Path -Parent $PSScriptRoot
$Bin      = Join-Path $Root 'bin'
$infoPath = Join-Path $Root 'info.json'
$reqPath  = Join-Path $Root 'requirements.txt'

$info   = Get-Content $infoPath -Raw -Encoding UTF8 | ConvertFrom-Json
$venv   = Join-Path $env:USERPROFILE ".openvino\venv\$($info.venv_name)"
$python = Join-Path $venv 'Scripts\python.exe'

$Mirror = 'https://mirrors.aliyun.com/pypi/simple/'
$env:UV_HTTP_TIMEOUT = '600'

# --- 1. Locate uv (PATH -> bin\uv.exe -> download) --------------------------
$uv = $null
$uvCmd = Get-Command uv -ErrorAction SilentlyContinue
if ($uvCmd) { $uv = $uvCmd.Source }
if (-not $uv) {
    $uvLocal = Join-Path $Bin 'uv.exe'
    if (Test-Path $uvLocal) { $uv = $uvLocal }
}
if (-not $uv) {
    Write-Output 'Downloading uv...'
    if (-not (Test-Path $Bin)) { New-Item -ItemType Directory -Path $Bin | Out-Null }
    $zip = Join-Path $Bin 'uv.zip'
    Invoke-WebRequest -Uri 'https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip' -OutFile $zip
    Expand-Archive -Path $zip -DestinationPath $Bin -Force
    Remove-Item $zip -Force
    $uv = Join-Path $Bin 'uv.exe'
}

# --- 2. Create venv if missing ----------------------------------------------
if (-not (Test-Path $python)) {
    Write-Output "Creating venv ($($info.python_version)) at $venv"
    & $uv venv --python $info.python_version $venv
    if ($LASTEXITCODE -ne 0) { Write-Output 'venv creation failed'; exit 1 }
}

# --- 3. Install requirements when changed (sha256 cache) --------------------
$reqHash  = (Get-FileHash $reqPath -Algorithm SHA256).Hash
$hashFile = Join-Path $venv '.req-sha256'
$oldHash  = ''
if (Test-Path $hashFile) { $oldHash = (Get-Content $hashFile -Raw).Trim() }

if ($reqHash -ne $oldHash) {
    Write-Output 'Installing Python dependencies (first run may take several minutes)...'
    & $uv pip install --python $python -i $Mirror -r $reqPath
    if ($LASTEXITCODE -ne 0) {
        Write-Output 'Mirror failed, falling back to public PyPI...'
        & $uv pip install --python $python -r $reqPath
        if ($LASTEXITCODE -ne 0) { Write-Output 'dependency install failed'; exit 1 }
    }
    Set-Content -Path $hashFile -Value $reqHash -Encoding ASCII
}

exit 0
