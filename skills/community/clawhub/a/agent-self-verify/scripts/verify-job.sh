#!/bin/bash
# verify-job.sh — 잡(automation)의 '자기보고'를 **증거 기반 판정**으로 바꾸는 공통 헬퍼
#
# [왜 필요한가]
#   잡이 status=ok 인데 실제로는 오래 죽어 있는 경우가 있다.
#   원인은 잡이 '기동 성공'까지만 확인하고 '작업이 실제로 완료됐는지'를 검증하지 않았기 때문.
#   조용한 실패(silent failure)가 가장 위험하다 — '조용히 안 끝난 것'을 반드시 남겨야 한다.
#
# [사용법]
#   source verify-job.sh                       # sourcing 으로 함수만 가져온다
#   verify_begin "잡 이름" "예상 소요초"        # 시작
#   ...작업...
#   verify_end [산출물경로 ...]                 # 판정 → out/self-verify/verdicts/<날짜>.jsonl 에 append
#   verify_fail "사유"                         # 즉시 실패 기록
#
# [상태 어휘]
#   ok        : 예상 시간 내 끝났고 산출물이 확인됨
#   failed    : 오류로 종료됨
#   skipped   : 선점/동시제한 등으로 시작 자체를 못 함
#   timeout   : 예상 소요시간 초과
#   unverified: 끝났지만 산출물 증거를 확인 못 함 (자기보고만 있고 증거 없음)
#
# [환경변수]
#   SELF_VERIFY_DIR   판정/기록 저장 루트 (기본 ~/.openclaw/workspace/out/self-verify)
set -u

SV_DIR="${SELF_VERIFY_DIR:-${HOME}/.openclaw/workspace/out/self-verify}"
SV_VERDICT_DIR="$SV_DIR/verdicts"

verify_begin() {
  SV_NAME="${1:-unknown}"
  SV_EXPECT="${2:-0}"
  SV_START_MS=$(python3 -c 'import time; print(int(time.time()*1000))')
  SV_OUT=""
}

# 사용: verify_end [산출물경로 ...]   (인자 없으면 산출물 검증 불가 → unverified)
verify_end() {
  local now_ms dur status="ok" evidence="" missing=""
  now_ms=$(python3 -c 'import time; print(int(time.time()*1000))')
  dur=$(( (now_ms - ${SV_START_MS:-0}) / 1000 ))
  if [ "${SV_EXPECT:-0}" -gt 0 ] && [ "$dur" -gt "$SV_EXPECT" ]; then
    status="timeout"
  fi
  for f in "$@"; do
    if [ -e "$f" ]; then
      evidence="$evidence $f"
    else
      missing="$missing $f"
      [ "$status" = "ok" ] && status="unverified"
    fi
  done
  if [ "$#" -eq 0 ] && [ "$status" = "ok" ]; then
    status="unverified"
    missing=" (산출물 미지정)"
  fi
  mkdir -p "$SV_VERDICT_DIR"
  SV_LINE=$(python3 - "$SV_NAME" "$status" "$dur" "$SV_EXPECT" "$evidence" "$missing" <<'PY'
import json,sys,datetime
name,status,dur,expect,evidence,missing=sys.argv[1:7]
print(json.dumps({
  "ts": datetime.datetime.now().isoformat(timespec="seconds"),
  "job": name,
  "status": status,
  "durationSec": int(dur),
  "expectedSec": int(expect or 0),
  "evidence": evidence.strip(),
  "missing": missing.strip(),
}, ensure_ascii=False))
PY
)
  printf '%s\n' "$SV_LINE" >> "$SV_VERDICT_DIR/$(date +%F).jsonl"
  # 실패/타임아웃/미검증만 stdout(잡이 전달). 정상은 조용히 통과.
  case "$status" in
    ok) : ;;
    *) echo "$SV_LINE" ;;
  esac
  return 0
}

verify_fail() {
  local reason="${1:-unknown}"
  local now_ms dur
  now_ms=$(python3 -c 'import time; print(int(time.time()*1000))')
  dur=$(( (now_ms - ${SV_START_MS:-0}) / 1000 ))
  mkdir -p "$SV_VERDICT_DIR"
  printf '{"ts":"%s","job":"%s","status":"failed","durationSec":%s,"reason":"%s"}\n' \
    "$(date -Iseconds)" "${SV_NAME:-unknown}" "$dur" "$reason" >> "$SV_VERDICT_DIR/$(date +%F).jsonl"
  printf '{"job":"%s","status":"failed","reason":"%s"}\n' "${SV_NAME:-unknown}" "$reason"
  return 1
}

verify_skip() {
  local reason="${1:-skipped}"
  mkdir -p "$SV_VERDICT_DIR"
  printf '{"ts":"%s","job":"%s","status":"skipped","reason":"%s"}\n' \
    "$(date -Iseconds)" "${SV_NAME:-unknown}" "$reason" >> "$SV_VERDICT_DIR/$(date +%F).jsonl"
  printf '{"job":"%s","status":"skipped","reason":"%s"}\n' "${SV_NAME:-unknown}" "$reason"
  return 0
}
