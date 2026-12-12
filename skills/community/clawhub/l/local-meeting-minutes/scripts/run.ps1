# run.ps1 — 固定入口脚本（永不重命名）
# 本地会议纪要智能提取 Skill 的唯一入口
$ErrorActionPreference = 'Stop'

$Root  = Split-Path -Parent $PSScriptRoot          # skill 根目录
$Venv  = Join-Path $Root '.venv'                    # 本地 venv（优先）
$PyExe = $null

# --- 1. 解析 Python 可执行文件 ------------------------------------------------
# 优先用 .venv，其次用系统 python
if (Test-Path (Join-Path $Venv 'Scripts\python.exe')) {
    $PyExe = Join-Path $Venv 'Scripts\python.exe'
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $PyExe = 'python'
} else {
    Write-Output '[ERROR] 未找到 Python，请先安装 Python 3.10+。'
    exit 1
}

# --- 2. 硬件检测（OpenVINO 设备探测）-----------------------------------------
# 不强制要求 Intel AIPC，只要 OpenVINO 能检测到任意设备即可
$deviceCheck = & $PyExe -c "import openvino; c=openvino.Core(); print(','.join(c.available_devices))" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Output '[ERROR] OpenVINO 未安装或不可用。请运行: pip install openvino'
    exit 1
}
if ([string]::IsNullOrWhiteSpace($deviceCheck)) {
    Write-Output '[ERROR] 未检测到任何 OpenVINO 兼容设备（CPU/GPU/NPU）。'
    exit 1
}

# --- 3. 确保环境（首次运行安装依赖）-------------------------------------------
$ReqPath = Join-Path $Root 'requirements.txt'
$Marker  = Join-Path $Venv '.deps-installed'
if (-not (Test-Path $Marker)) {
    Write-Output '[INFO] 首次运行，正在安装依赖...'
    & $PyExe -m pip install -r $ReqPath --quiet
    if ($LASTEXITCODE -ne 0) {
        Write-Output '[ERROR] 依赖安装失败，请手动运行: pip install -r requirements.txt'
        exit 1
    }
    if (-not (Test-Path $Venv)) { New-Item -ItemType Directory -Path $Venv -Force | Out-Null }
    New-Item -ItemType File -Path $Marker -Force | Out-Null
}

# --- 4. 启动客户端（转发所有参数）---------------------------------------------
& $PyExe (Join-Path $PSScriptRoot 'client.py') @args
exit $LASTEXITCODE
