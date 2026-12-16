#!/usr/bin/env bash
# 微信本地管家 安装脚本（macOS / Linux）
# 在 WorkBuddy Bash 或系统终端中执行： bash setup.sh
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "[1/2] 安装依赖 (click / pycryptodome / zstandard) ..."
python3 -m pip install -r requirements.txt -q || {
    echo "尝试用 venv 安装 ..."
    python3 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt -q
}

echo
echo "安装完成。在本目录内直接运行："
echo "    python wechat-cli.py --help"
echo "或： python -m wechat_cli --help"
