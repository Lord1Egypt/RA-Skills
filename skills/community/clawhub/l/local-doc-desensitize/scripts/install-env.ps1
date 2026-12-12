$ErrorActionPreference = 'Stop'
# install-env.ps1 - create/repair the skill venv, then print the venv python
# path on stdout (Write-Output). All progress goes to Write-Host so callers
# capture exactly one line.
#
# Follows the AIPC local-skill authoring convention:
#   venv location  %USERPROFILE%\.openvino\venv\<venv_name>  (info.json)
#   uv preferred, python -m venv + pip fallback
#   mirror-first install with public PyPI fallback
# Override with $env:DESENSITIZE_VENV (venv dir) and $env:DESENSITIZE_PROFILE
# (openvino|onnx). Set $env:DESENSITIZE_NO_INSTALL=1 to reuse an existing
# environment without touching it (agents that manage deps themselves).

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$SkillRoot = Split-Path -Parent $ScriptDir

$Info = Get-Content (Join-Path $SkillRoot 'info.json') -Raw | ConvertFrom-Json
$VenvName = $Info.venv_name
if (-not $VenvName) { $VenvName = 'local-doc-desensitize' }

if ($env:DESENSITIZE_VENV) {
    $VenvDir = $env:DESENSITIZE_VENV
} else {
    $VenvDir = Join-Path (Join-Path $env:USERPROFILE '.openvino\venv') $VenvName
}
$VenvPython = Join-Path $VenvDir 'Scripts\python.exe'

# Prefer an existing venv; NO_INSTALL reuses it as-is.
if ((Test-Path $VenvPython) -and $env:DESENSITIZE_NO_INSTALL -eq '1') {
    Write-Output $VenvPython
    exit 0
}

# --- locate a base interpreter (platform gate: exit 1 when none exists) ---
$BasePython = $null
if (Get-Command python -ErrorAction SilentlyContinue) {
    $BasePython = (Get-Command python).Source
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $BasePython = 'py'
}
if (-not $BasePython) {
    Write-Host '[local-doc-desensitize] 未找到 python 或 py 启动器，无法创建运行环境。'
    Write-Host '请安装 Python 3.8+ (https://www.python.org/downloads/) 后重试。'
    exit 1
}

# --- create the venv when missing ---
if (-not (Test-Path $VenvPython)) {
    Write-Host "[local-doc-desensitize] 创建虚拟环境: $VenvDir"
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $VenvDir) | Out-Null
    $Uv = Get-Command uv -ErrorAction SilentlyContinue
    if ($Uv) {
        & $Uv.Source venv --python ($Info.python_version) $VenvDir
        if ($LASTEXITCODE -ne 0) {
            & $Uv.Source venv $VenvDir
        }
    }
    if (-not (Test-Path $VenvPython)) {
        if ($BasePython -eq 'py') {
            & py -3 -m venv $VenvDir
        } else {
            & $BasePython -m venv $VenvDir
        }
    }
    if (-not (Test-Path $VenvPython)) {
        Write-Host '[local-doc-desensitize] 虚拟环境创建失败。'
        exit 1
    }
}

if ($env:DESENSITIZE_NO_INSTALL -eq '1') {
    Write-Output $VenvPython
    exit 0
}

# --- install dependencies (marker file avoids repeat installs) ---
$Profile = $env:DESENSITIZE_PROFILE
if (-not $Profile) { $Profile = 'openvino' }
$Req = if ($Profile -eq 'onnx') {
    Join-Path $ScriptDir 'requirements.txt'
} else {
    Join-Path $ScriptDir 'requirements-openvino.txt'
}
$Marker = Join-Path $VenvDir (".deps-" + $Profile)
if (Test-Path $Marker) {
    Write-Output $VenvPython
    exit 0
}

$Mirror = 'https://pypi.tuna.tsinghua.edu.cn/simple'
function Install-Req([string]$RequirementFile) {
    $Uv = Get-Command uv -ErrorAction SilentlyContinue
    if ($Uv) {
        & $Uv.Source pip install --python $VenvPython -r $RequirementFile --index-url $Mirror -q
        if ($LASTEXITCODE -eq 0) { return $true }
        & $Uv.Source pip install --python $VenvPython -r $RequirementFile -q
        return ($LASTEXITCODE -eq 0)
    }
    & $VenvPython -m pip install -r $RequirementFile -q -i $Mirror
    if ($LASTEXITCODE -eq 0) { return $true }
    & $VenvPython -m pip install -r $RequirementFile -q
    return ($LASTEXITCODE -eq 0)
}

Write-Host "[local-doc-desensitize] 安装依赖（档位: $Profile，镜像优先，失败回退公网 PyPI）..."
$Ok = Install-Req $Req
if (-not $Ok -and $Profile -eq 'openvino') {
    Write-Host '[local-doc-desensitize] OpenVINO 档位安装失败，回退通用 CPU 档位 (requirements.txt)...'
    $Req = Join-Path $ScriptDir 'requirements.txt'
    $Ok = Install-Req $Req
    if ($Ok) { $Marker = Join-Path $VenvDir '.deps-onnx' }
}
if (-not $Ok) {
    Write-Host '[local-doc-desensitize] 依赖安装失败。请检查网络后重试，或设置 DESENSITIZE_NO_INSTALL=1 使用自管环境。'
    exit 1
}
Set-Content -Path $Marker -Value (Get-Date -Format 'yyyy-MM-ddTHH:mm:ss')
Write-Output $VenvPython
