#!/usr/bin/env bash
# AI Ship Guard — 本地离线 Git pre-commit 拦截钩子模板
# 用法：
#   1. 将本文件复制到目标仓库的 .git/hooks/pre-commit
#   2. 修改下方 SHIP_GUARD_SCRIPT 为本机 ship_guard_scan.py 的实际路径
#   3. 执行 chmod +x .git/hooks/pre-commit
# 如确需人工紧急跳过（不推荐）：可执行 SHIP_GUARD_BYPASS=1 git commit ...

set -euo pipefail

if [[ "${SHIP_GUARD_BYPASS:-0}" == "1" ]]; then
  echo "[ai-ship-guard] 检测到 SHIP_GUARD_BYPASS=1，已由人工显式跳过本次 pre-commit 扫描。"
  exit 0
fi

# 请按实际安装位置设置环境变量 SHIP_GUARD_SCRIPT，或直接修改默认路径
SHIP_GUARD_SCRIPT="${SHIP_GUARD_SCRIPT:-./scripts/ship_guard_scan.py}"

if [[ ! -f "${SHIP_GUARD_SCRIPT}" ]]; then
  echo "[ai-ship-guard] 未找到扫描脚本：${SHIP_GUARD_SCRIPT}"
  echo "请设置环境变量 SHIP_GUARD_SCRIPT=/path/to/ai-ship-guard/scripts/ship_guard_scan.py"
  exit 1
fi

REPO_ROOT="$(git rev-parse --show-toplevel)"

echo "[ai-ship-guard] 正在离线检查本次暂存区变更（git diff --staged）..."
set +e
python3 "${SHIP_GUARD_SCRIPT}" \
  --repo "${REPO_ROOT}" \
  --git-diff --staged \
  --format markdown \
  --fail-on blocker
STATUS=$?
set -e

if [[ "${STATUS}" -ne 0 ]]; then
  echo ""
  echo "[ai-ship-guard] ❌ 检出红灯安全风险，已拦截本次提交。"
  echo "请按上方修复指令修复后重新 git add 并提交。"
  exit "${STATUS}"
fi

echo "[ai-ship-guard] ✅ 暂存区静态安全检查通过（0 红灯）。"
exit 0
