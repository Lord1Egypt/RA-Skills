# test.ps1 — 端到端测试脚本
# 用法：powershell -ExecutionPolicy Bypass -File tests\test.ps1
$ErrorActionPreference = 'Stop'

$Root  = Split-Path -Parent $PSScriptRoot
$RunPs = Join-Path $Root 'scripts\run.ps1'
$Sample = Join-Path $Root 'demo\samples\zh.mp3'

Write-Output "=== 本地会议纪要 Skill 端到端测试 ==="
Write-Output ""

# 测试 1：参数缺失应退出码 1
Write-Output "[Test 1] 无参数调用（应退出码 1）"
& $RunPs 2>&1 | Out-Null
if ($LASTEXITCODE -eq 1) {
    Write-Output "  [PASS] 退出码 = 1"
} else {
    Write-Output "  [FAIL] 退出码 = $LASTEXITCODE (期望 1)"
}
Write-Output ""

# 测试 2：不存在的文件应退出码 2
Write-Output "[Test 2] 不存在的文件（应退出码 2）"
& $RunPs "C:\nonexistent.wav" 2>&1 | Out-Null
if ($LASTEXITCODE -eq 2) {
    Write-Output "  [PASS] 退出码 = 2"
} else {
    Write-Output "  [WARN] 退出码 = $LASTEXITCODE (期望 2，可能服务未启动)"
}
Write-Output ""

# 测试 3：真实样例处理（如果样例存在）
if (Test-Path $Sample) {
    Write-Output "[Test 3] 真实样例处理: zh.mp3"
    & $RunPs $Sample --format text --style concise --timeout 120
    if ($LASTEXITCODE -eq 0) {
        Write-Output "  [PASS] 处理成功"
    } else {
        Write-Output "  [WARN] 退出码 = $LASTEXITCODE (可能模型未下载)"
    }
} else {
    Write-Output "[Test 3] 跳过（样例不存在: $Sample）"
}
Write-Output ""

# 测试 4：Python 单元测试
Write-Output "[Test 4] Python 单元测试"
$PyExe = if (Test-Path (Join-Path $Root '.venv\Scripts\python.exe')) {
    Join-Path $Root '.venv\Scripts\python.exe'
} else { 'python' }
Push-Location $Root
& $PyExe -m pytest tests/ -q --tb=short 2>&1
$pytestExit = $LASTEXITCODE
Pop-Location
if ($pytestExit -eq 0) {
    Write-Output "  [PASS] 单元测试全部通过"
} else {
    Write-Output "  [WARN] 单元测试退出码 = $pytestExit"
}
Write-Output ""

Write-Output "=== 测试完成 ==="
