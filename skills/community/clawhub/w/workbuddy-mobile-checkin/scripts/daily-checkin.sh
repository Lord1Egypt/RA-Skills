#!/usr/bin/env bash
# WorkBuddy 每日签到 v1.4.0 —— 技能目录内副本（防沙箱重置，随技能一起保留）
# 用法: daily-checkin.sh [all|checkin|travel]   默认 all（签到+旅行+桌面检测）
# 幂等；退出码 0=OK/SKIP、1=FAIL/PARTIAL、2=AUTH_ERROR
# v1.3.0: 失败时先跑 doctor.py 做根因分类，汇报直接带病因，不用每次人工排查。
# v1.4.0: 新增 travel 动作与 all 统一入口（双通道：移动主/桌面辅）。
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY=python3
command -v "$PY" >/dev/null 2>&1 || PY=python

ACTION="${1:-all}"

run_action() {
  case "$ACTION" in
    all)     "$PY" "$HERE/all-in-one.py" ;;
    checkin) "$PY" "$HERE/checkin.py" --no-notify ;;
    travel)  "$PY" "$HERE/travel.py" ;;
    *)       echo "未知动作: $ACTION（支持 all|checkin|travel）"; return 64 ;;
  esac
}

OUT="$(run_action 2>&1)"
RC=$?
echo "$OUT"

attempt=1
while [ "$RC" -eq 1 ] && [ "$attempt" -lt 3 ]; do
  sleep 5
  echo "RETRY attempt=$((attempt + 1))"
  OUT="$(run_action 2>&1)"
  RC=$?
  echo "$OUT"
  attempt=$((attempt + 1))
done

# 失败后置诊断：输出根因分类（只读，不影响退出码）
if [ "$RC" -ne 0 ]; then
  echo "---- doctor 根因诊断 ----"
  "$PY" "$HERE/doctor.py" 2>&1 | tail -n 10
fi
exit "$RC"
