# =====================================================================
# DocGuard AI - 独立环境安装脚本（对齐 local-ai-skill-authoring 规范）
#
# 由 scripts/run.ps1 调用，读取 info.json 准备本地 Python venv + 依赖。
# 首次运行创建 .venv 并安装 requirements.txt（国内镜像优先，回退公网 PyPI）。
#
# 参数：
#   -WithConvert  同时安装 optimum-intel / nncf / torch / transformers 等转换依赖
#                 （仅当你要本地用 scripts/convert_model.py 重新转换 HF → OpenVINO IR 时需要；
#                  直接用 huggingface-cli 下载 OpenVINO 官方预转换的 IR 不需要这一组依赖。）
# =====================================================================
$ErrorActionPreference = 'Stop'
$PSDefaultParameterValues['*:Encoding'] = 'utf8'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONUTF8 = "1"

# 解析 -WithConvert 开关（保留透传：其它参数原样传给 client/server）
$WithConvert = $false
$rest = @()
foreach ($a in $args) {
    if ($a -ieq '-WithConvert' -or $a -ieq '--with-convert') { $WithConvert = $true }
    else { $rest += $a }
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$SkillDir  = Resolve-Path (Join-Path $ScriptDir '..')

# ---- 日志（对齐官方：%USERPROFILE%\.openvino\log\docguard-install-<ts>.log）----
$ts = Get-Date -Format "yyyyMMdd-HHmmss"
try {
    $logDir = Join-Path $env:USERPROFILE ".openvino\log"
    if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Force -Path $logDir | Out-Null }
} catch {
    $logDir = Join-Path $SkillDir "log"
    New-Item -ItemType Directory -Force -Path $logDir | Out-Null
}
$psLog = Join-Path $logDir "docguard-install-$ts.log"
function Write-DGLog($msg) {
    $line = "[$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')] [install pid=$PID] $msg"
    Write-Host $line
    Add-Content -Path $psLog -Value $line -Encoding UTF8
}

# 1) 读取 info.json 拿 python_version / venv_name
$infoPath = Join-Path $SkillDir 'info.json'
if (-not (Test-Path $infoPath)) {
    Write-DGLog "ERROR: 未找到 info.json ($infoPath)"
    exit 1
}
$info    = Get-Content $infoPath -Raw | ConvertFrom-Json
$pyVer   = if ($info.python_version) { [string]$info.python_version } else { "3.11" }
$venvName = if ($info.venv_name) { [string]$info.venv_name } else { "docguard" }

# 2) 选择 Python 解释器（用于创建 venv）
$venvPath = Join-Path $SkillDir '.venv'
$venvPy   = Join-Path $venvPath 'Scripts\python.exe'
$py = $null
if (Test-Path $venvPy) {
    $py = $venvPy
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $py = 'python'
} else {
    Write-DGLog "ERROR: 未找到 Python，请先安装 Python $pyVer+ 后再运行 DocGuard。"
    exit 1
}

# 3) 创建虚拟环境（仅首次）
if (-not (Test-Path $venvPy)) {
    Write-DGLog "首次运行：创建虚拟环境 ($venvName, py$pyVer) ..."
    & $py -m venv $venvPath
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

# 4) 安装依赖：国内镜像优先，回退公网 PyPI
$req     = Join-Path $SkillDir 'requirements.txt'
$index   = "https://pypi.tuna.tsinghua.edu.cn/simple"
$trusted = "pypi.tuna.tsinghua.edu.cn"
Write-DGLog "安装核心依赖 (镜像优先) ..."
& $venvPy -m pip install -r $req -i $index --trusted-host $trusted
if ($LASTEXITCODE -ne 0) {
    Write-DGLog "WARN: 镜像安装失败，回退公网 PyPI ..."
    & $venvPy -m pip install -r $req
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

# 5) 可选：装模型转换依赖（optimum-intel + nncf + torch + transformers）
#    仅当你要本地用 scripts/convert_model.py 把 HF 模型转 OpenVINO IR 时才需要。
#    若直接用 huggingface-cli 下载 OpenVINO 官方已转换的 -int4-ov 模型，可跳过本步。
if ($WithConvert) {
    Write-DGLog "安装模型转换依赖 (optimum-intel + nncf + transformers + torch) ..."
    & $venvPy -m pip install optimum-intel nncf transformers torch --extra-index-url https://download.pytorch.org/whl/cpu -i $index --trusted-host $trusted
    if ($LASTEXITCODE -ne 0) {
        Write-DGLog "WARN: 转换依赖镜像安装失败，回退公网 PyPI ..."
        & $venvPy -m pip install optimum-intel nncf transformers torch --extra-index-url https://download.pytorch.org/whl/cpu
        if ($LASTEXITCODE -ne 0) { exit 1 }
    }
}

Write-DGLog "环境就绪 ($venvName)。"
if (-not $WithConvert) {
    Write-DGLog ""
    Write-DGLog "需要本地转换 HF → OpenVINO IR 时，二选一："
    Write-DGLog "  A. 直下官方预转换 INT4（无需转换依赖，推荐）："
    Write-DGLog "       huggingface-cli download OpenVINO/Qwen2.5-7B-Instruct-int4-ov --local-dir .openvino/models/Qwen2.5-7B-Instruct-int4-ov"
    Write-DGLog "       # 然后把 model_config.yaml 的 model.path 改成上面这个目录即可"
    Write-DGLog "  B. 本地自转（首次装较大依赖）："
    Write-DGLog "       powershell -File scripts/install-env.ps1 -WithConvert"
    Write-DGLog "       python scripts/convert_model.py --model Qwen/Qwen2.5-7B-Instruct --out .openvino/models/Qwen2.5-7B-Instruct-int4-ov --int4 --device CPU"
    Write-DGLog ""
    Write-DGLog "提示：scripts/convert_model.py 需要带 --int4 才会输出 INT4；只传 --model/--out 会得到 FP16。"
}
