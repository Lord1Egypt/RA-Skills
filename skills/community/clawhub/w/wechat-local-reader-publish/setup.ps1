# 微信本地管家 安装脚本（Windows PowerShell）
# 在 WorkBuddy PowerShell 或系统 PowerShell 中执行： .\setup.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

Write-Host "[1/2] 安装依赖 (click / pycryptodome / zstandard) ..."
try {
    & python -m pip install -r requirements.txt -q
} catch {
    Write-Host "尝试用 venv 安装 ..."
    & python -m venv .venv
    & .venv\Scripts\python.exe -m pip install -r requirements.txt -q
}

Write-Host ""
Write-Host "安装完成。在本目录内直接运行："
Write-Host "    python wechat-cli.py --help"
Write-Host "或： python -m wechat_cli --help"
