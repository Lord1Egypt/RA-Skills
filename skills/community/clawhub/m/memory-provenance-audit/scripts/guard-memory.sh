#!/bin/bash
# guard-memory.sh — 에이전트 기억 파일의 provenance 격리(untrusted) **감지** (읽기 전용)
#
# [왜 필요한가]
#   기억 파일(MEMORY.md / USER.md / memory/*.md)이 자동 컨텍스트에서 제외되는 경우가 있다.
#   원인: provenance 판정 레코드가 'untrusted' 로 남는 것.
#        (오너 턴이 아닌 턴에서 기억 파일을 편집하면 기록된다)
#
# [★ 이 스크립트는 아무것도 고치지 않는다 — 읽기 전용이다]
#   DB 를 열기만 하고 절대 쓰지 않는다. 파일도 만들지 않는다 (로그를 남기려면 --log 지정).
#   격리를 해제하거나 신뢰 상태를 바꾸는 기능은 이 스크립트에 없다.
#
# [사용법]
#   bash scripts/guard-memory.sh          # 감지 + 리포트
#   bash scripts/guard-memory.sh --json   # 기계용 JSON
#   bash scripts/guard-memory.sh --json --log out/guard.log   # (선택) 로그 파일 남기기
set -u
export PATH="/opt/homebrew/bin:/opt/homebrew/sbin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

OPENCLAW_HOME="${OPENCLAW_HOME:-$HOME/.openclaw}"

# 상태 DB 경로 탐색 — 환경변수 OPENCLAW_STATE_DIR 이 'state' 하위가 아니라
# openclaw 홈을 가리키는 경우가 있어(실측) 후보를 순서대로 확인한다.
_state_candidates() {
  for c in "${OPENCLAW_STATE_DIR:-$OPENCLAW_HOME}/state/openclaw.sqlite" \
           "${OPENCLAW_STATE_DIR:-$OPENCLAW_HOME}/openclaw.sqlite" \
           "$OPENCLAW_HOME/state/openclaw.sqlite" \
           "$HOME/.openclaw/state/openclaw.sqlite"; do
    [ -f "$c" ] && [ -s "$c" ] && { echo "$c"; return; }
  done
  echo "${OPENCLAW_STATE_DIR:-$OPENCLAW_HOME}/state/openclaw.sqlite"
}
STATE_DB="$(_state_candidates)"
AGENT_DB="${OPENCLAW_AGENT_DIR:-$OPENCLAW_HOME/agents/main/agent}/openclaw-agent.sqlite"
AS_JSON=0
[ "${1:-}" = "--json" ] && AS_JSON=1

LOG=""
if [ "${1:-}" = "--log" ]; then
  OUT_ROOT="${SELF_VERIFY_DIR:-$OPENCLAW_HOME/workspace/out/self-verify}"
  mkdir -p "$OUT_ROOT"
  LOG="$OUT_ROOT/guard-memory.log"
elif [ "${2:-}" = "--log" ]; then
  OUT_ROOT="${SELF_VERIFY_DIR:-$OPENCLAW_HOME/workspace/out/self-verify}"
  mkdir -p "$OUT_ROOT"
  LOG="$OUT_ROOT/guard-memory.log"
fi

python3 - "$STATE_DB" "$AGENT_DB" "$AS_JSON" "$LOG" <<'PY'
import sqlite3, json, sys, os, datetime
state_db, agent_db, as_json, log_path = sys.argv[1], sys.argv[2], sys.argv[3] == '1', sys.argv[4]

def ro(db):
    return sqlite3.connect('file:' + db + '?mode=ro', uri=True, timeout=8)

report = {'ts': datetime.datetime.now().isoformat(timespec='seconds'),
          'state_db': state_db, 'agent_db': agent_db,
          'file_records': [], 'chunk_untrusted_total': 0, 'memory_chunk_untrusted': 0}

# --- 1) 파일 레코드 (읽기 전용) ---
try:
    c = ro(state_db)
    for key, vj in c.execute("""select entry_key, value_json from plugin_state_entries
        where plugin_id='core:memory-artifact-provenance'"""):
        try: v = json.loads(vj)
        except Exception: continue
        if v.get('originClass') not in (None, 'agent'):
            report['file_records'].append({
                'relativePath': v.get('relativePath'),
                'originClass': v.get('originClass')})
    c.close()
except Exception as e:
    report['file_records_error'] = str(e)[:160]

# --- 2) 청크 레코드 (실제 주입 단위) ---
try:
    c = ro(agent_db)
    report['chunk_untrusted_total'] = c.execute(
        "select count(*) from memory_index_chunk_provenance where origin_class='untrusted'").fetchone()[0]
    report['memory_chunk_untrusted'] = c.execute("""select count(*) from memory_index_chunk_provenance pc
        join memory_index_chunks ch on ch.id=pc.chunk_id
        where pc.origin_class='untrusted'
          and (ch.path in ('MEMORY.md','USER.md') or ch.path like 'memory/%.md')""").fetchone()[0]
    c.close()
except Exception as e:
    report['chunk_error'] = str(e)[:160]

report['quarantined'] = bool(report['file_records']) or report['memory_chunk_untrusted'] > 0

if as_json:
    print(json.dumps(report, ensure_ascii=False, indent=1))
else:
    print('=== 기억 provenance 격리 점검 (읽기 전용) ===')
    print(' 시각      : %s' % report['ts'])
    print(' 파일 격리 : %d건' % len(report['file_records']))
    for r in report['file_records'][:10]:
        print('   - %s (originClass=%s)' % (r['relativePath'], r['originClass']))
    print(' 청크 격리 : 전체 %d건 / 기억파일 관련 %d건' % (report['chunk_untrusted_total'], report['memory_chunk_untrusted']))
    if report['quarantined']:
        print('')
        print(' ⚠ 격리 발견 — 조치 방법은 이 스킬에 포함되지 않습니다. 운영자가 직접 판단해 처리하세요.')
    else:
        print('')
        print(' ✓ 격리 없음 — 조치 불필요')
    print('')
    print(' (이 스크립트는 DB 를 열기만 하고 절대 쓰지 않습니다)')

if log_path:
    try:
        with open(log_path, 'a', encoding='utf-8') as f:
            f.write(json.dumps(report, ensure_ascii=False) + '\n')
    except Exception:
        pass
PY
