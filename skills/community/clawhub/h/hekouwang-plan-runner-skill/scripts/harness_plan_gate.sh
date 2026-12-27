#!/usr/bin/env bash
# Plan Runner 方案 A：接入项目 .harness/scripts/verify.sh 的通用门禁步骤
#
# 用法（在 verify.sh 中）：
#   bash "<skill目录>/scripts/harness_plan_gate.sh" <项目根目录>
#   bash "<skill目录>/scripts/harness_plan_gate.sh" --all <项目根目录>   # 不加 --strict-only，全量校验 plans/*.md（项目已全量迁移 strict 模板时用）
#
# 退出码透传 plan_check.py：0 通过（或项目无 .plan-runner 目录时跳过），1 存在 strict Plan 不一致，2 参数/IO 错误。
set -uo pipefail

SCRIPT_DIR="$(cd -P "$(dirname "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
CHECKER="${SCRIPT_DIR}/plan_check.py"

mode_args=("--strict-only")
if [ "${1:-}" = "--all" ]; then
  mode_args=()
  shift
fi

target="${1:-$PWD}"

if [ ! -f "${CHECKER}" ]; then
  echo "[plan-gate] 错误：找不到 plan_check.py（${CHECKER}）" >&2
  exit 2
fi

if [ -d "${target}" ]; then
  if [ ! -d "${target}/.plan-runner" ]; then
    echo "[plan-gate] 无 .plan-runner 目录，跳过 Plan 门禁：${target}"
    exit 0
  fi
  exec python3 "${CHECKER}" check "${target}/.plan-runner" "${mode_args[@]}"
fi

exec python3 "${CHECKER}" check "${target}" "${mode_args[@]}"
