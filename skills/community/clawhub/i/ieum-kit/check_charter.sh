#!/usr/bin/env bash
# 헌장 확인: 헌장 파일의 지문(SHA-256)이 처음 새긴 지문과 같은지 본다.
# 처음 한 번 지문 새기기:  bash check_charter.sh --init CHARTER.md [지문파일]
# 평소 확인:               bash check_charter.sh CHARTER.md [지문파일]
# 지문 파일 기본 위치는 "<헌장>.sha256". 종료 코드: OK=0, CHANGED=1, MISSING=2
init=0
if [ "$1" = "--init" ]; then init=1; shift; fi
charter="$1"; proof="${2:-$1.sha256}"
if [ -z "$charter" ]; then echo "사용: bash check_charter.sh [--init] 헌장파일 [지문파일]"; exit 2; fi
hash_lf() {
  if command -v sha256sum >/dev/null 2>&1; then tr -d '\r' < "$1" | sha256sum | cut -d' ' -f1
  else tr -d '\r' < "$1" | shasum -a 256 | cut -d' ' -f1; fi
}
if [ ! -f "$charter" ]; then echo "MISSING  헌장 파일이 없음: $charter"; exit 2; fi
got=$(hash_lf "$charter")
if [ "$init" = 1 ]; then
  if [ -e "$proof" ]; then echo "REFUSED  지문 파일이 이미 있음. 덮어쓰지 않음: $proof"; exit 3; fi
  printf 'sha256_lf: %s\n' "$got" > "$proof"
  echo "STAMPED  지문을 새김 (${got:0:12}…) -> $proof"; exit 0
fi
if [ ! -f "$proof" ]; then echo "MISSING  지문 파일이 없음: $proof  (먼저 --init)"; exit 2; fi
want=$(grep '^sha256_lf:' "$proof" | head -1 | sed 's/^sha256_lf:[[:space:]]*//' | tr -d '[:space:]')
if [ "$got" = "$want" ]; then echo "OK       헌장 그대로 (sha256 ${want:0:12}…)"; exit 0; fi
echo "CHANGED  헌장이 바뀜! 지금 ${got:0:12}… / 처음 ${want:0:12}…"
echo "         함께하는 사람에게 먼저 알리고, 아무것도 고치지 말 것."
exit 1
