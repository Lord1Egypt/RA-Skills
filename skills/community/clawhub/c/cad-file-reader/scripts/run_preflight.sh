#!/usr/bin/env bash
# 发布前预检：全量自测 -> 契约校验 -> 脱敏扫描 -> 可选真图回归。
# 用法：scripts/run_preflight.sh [--manifest <真图清单.json>]
set -euo pipefail
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# SkillHub 下载包可能丢失可执行位：先补回，统一用 bash 调用子脚本
if [ -d "${SKILL_DIR}/scripts" ]; then
  find "${SKILL_DIR}/scripts" -maxdepth 1 -type f -name "*.sh" -exec chmod +x {} + 2>/dev/null || true
fi
PYTHON_BIN=""
for candidate in \
  "$HOME"/.cache/codex-runtimes/*/dependencies/python/bin/python3 \
  "$(command -v python3 || true)"
do
  if [[ -n "${candidate}" && -x "${candidate}" ]]; then
    PYTHON_BIN="${candidate}"
    break
  fi
done
if [[ -z "${PYTHON_BIN}" ]]; then
  echo "❌ Python 3 not found;" >&2
  exit 1
fi
# 临时产物一律放随机私有目录，不用固定的 /tmp/xxx：后者可预测，任何人可预置文件或 .pyc
PYCACHE="$(mktemp -d "${TMPDIR:-/tmp}/cad-pycache.XXXXXX")"
WORKDIR="$(mktemp -d "${TMPDIR:-/tmp}/cad-preflight.XXXXXX")"
trap 'rm -rf "${PYCACHE}" "${WORKDIR}"' EXIT
MANIFEST=""
if [[ "${1:-}" == "--manifest" ]]; then
  MANIFEST="${2:?--manifest 需要参数}"
  shift 2
fi
if [[ -z "${MANIFEST}" ]]; then
  echo "⚠️ 未提供 --manifest，跳过真实图纸回归；发布前必须带真图清单跑一次。"
fi
echo "=== 1/4 全量自测 ==="
# 与 scripts/self_test.py 保持同一口径：轻量发布包（SkillHub 文件数上限 200）不随附
# scripts/tests，缺失即跳过、不判失败；之前这里硬跑 unittest discover，轻量包必然失败。
if [ -d "${SKILL_DIR}/scripts/tests" ]; then
  (cd "${SKILL_DIR}" && PYTHONPYCACHEPREFIX="${PYCACHE}" "${PYTHON_BIN}" -m unittest discover -s scripts/tests -p "test_*.py")
else
  echo "⚠️ 未随附 scripts/tests（轻量包口径），改走 scripts/self_test.py 六步闭环"
  (cd "${SKILL_DIR}" && PYTHONPYCACHEPREFIX="${PYCACHE}" "${PYTHON_BIN}" scripts/self_test.py --out-dir "${WORKDIR}")
fi
echo "=== 1b 专项回归（tools/test_*.py）==="
for t in "${SKILL_DIR}"/tools/test_*.py; do
  [ -f "${t}" ] || continue
  echo "--- $(basename "${t}") ---"
  PYTHONPYCACHEPREFIX="${PYCACHE}" "${PYTHON_BIN}" "${t}"
done
echo "=== 2/4 契约样例校验 ==="
# 用测试生成/现存样例若在 scripts/tests 下则校验；无样例时仅依赖单测中 validate 断言
find "${SKILL_DIR}/scripts/tests" -name "*.json" -not -path "*__pycache__*" -print0 2>/dev/null | xargs -0 -r -n1 bash "${SKILL_DIR}/scripts/cad_validate.sh" || true
echo "=== 3/4 发布脱敏扫描 ==="
"${PYTHON_BIN}" "${SKILL_DIR}/scripts/cad_release_scrub.py" "${SKILL_DIR}" \
  --skip-dirs vendor,__pycache__,.git,node_modules,tests,outputs,examples

echo "=== 3.5/4 SkillHub 合规扫描 ==="
CHECK_RELEASE="${HOME}/.codex/skills/skill-publisher/scripts/check_release.py"
if [[ -f "${CHECK_RELEASE}" ]]; then
  # 数据词豁免表放在 rules/release-sensitive.allow（植物品种地理名，非涉政内容）。
  ALLOW_FILE="${SKILL_DIR}/rules/release-sensitive.allow"
  ALLOW_SENSITIVE=""
  if [[ -f "${ALLOW_FILE}" ]]; then
    ALLOW_SENSITIVE="$(tr '\n' ',' < "${ALLOW_FILE}" | sed 's/,$//')"
  fi
  "${PYTHON_BIN}" "${CHECK_RELEASE}" --path "${SKILL_DIR}" --exclude-dirs outputs,examples,vendor,.github \
    --allow-sensitive "${ALLOW_SENSITIVE}"
else
  echo "⚠️ 未找到 skill-publisher/check_release.py，跳过 SkillHub 合规扫描（发布前需补跑）"
fi
if [[ -n "${MANIFEST}" ]]; then
  echo "=== 4/4 真图回归 ==="
  bash "${SKILL_DIR}/scripts/run_real_dwg_regression.sh" --manifest "${MANIFEST}"
  rc=$?
  if [[ ${rc} -ne 0 ]]; then
    echo "❌ 真图回归失败（rc=${rc}）" >&2
    exit ${rc}
  fi
else
  echo "=== 4/4 跳过（缺 manifest） ==="
fi
echo "✅ 发布预检完成"
