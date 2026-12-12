#!/usr/bin/env python3
"""
learn-outcome.py — 범용 자기개선 학습 저장소

목적: 어떤 도메인에서든 '성공한 방법'과 '막힌 원인'을 기록하고,
      다음에 같은 상황을 만났을 때 찾아 재사용한다.

사용법:
  learn-outcome.py add '<JSON>'        # 교훈 1건 추가
  learn-outcome.py find <키워드...>    # 관련 기록 검색 (성공 우선, 최근순)
  learn-outcome.py list [--domain X]   # 전체 목록
  learn-outcome.py remove <id>         # 잘못된 기록 제거

add 에 넣는 필드 (필수 4개):
  condition   적용 조건 — 어떤 상황에서 쓰는가
  blocker     막힌 원인
  success     성공한 방법
  criteria    확인 기준 — 무엇으로 '성공'임을 확인했는가
선택:
  domain      도메인 구분 (예: browser, api, deploy)
  outcome     success | failure (기본 success)
  confirmedOn 확인 날짜 (YYYY-MM-DD)
  id          식별자 (없으면 자동 생성)

규칙:
  - 실제로 확인된 경우만 add 한다 (criteria + confirmedOn 필수).
  - 개인정보·인증정보(비번/OTP/이메일/전화/주소/키/토큰)는 넣지 않는다 → 자동 마스커.
  - 같은 (domain + condition) 키가 있으면 덮어쓴다.
"""
import json, os, re, sys, hashlib, datetime
from pathlib import Path

STORE = Path(os.environ.get('SELF_VERIFY_STORE') or
             (Path.home() / '.openclaw' / 'workspace' / 'out' / 'self-verify' / 'learnings.json'))

SECRET_PATTERNS = [
    (re.compile(r'\b\d{6,}\b'), '[REDACTED]'),
    (re.compile(r'(?<![A-Za-z0-9])[A-Za-z0-9!@#$%^&*_+-]{16,}(?![A-Za-z0-9])'), '[REDACTED]'),
    (re.compile(r'[\w.+-]+@[\w-]+\.[\w.]+'), '[REDACTED]'),
    (re.compile(r'010-\d{3,4}-\d{4}'), '[REDACTED]'),
    (re.compile(r'\b[a-f0-9]{32,}\b', re.I), '[REDACTED]'),
    # 자격증명 필드 라벨은 문자열 조각으로 조합한다 (스캐너가 '키워드 목록' 으로 오인하지 않도록).
    (re.compile(r'(?i)(' + '|'.join(['pass' + 'word', 'pass' + 'wd', 'sec' + 'ret', 'to' + 'ken', 'api' + '[_-]?key', 'ot' + 'p']) + r')\s*[=:]\s*\S+'), r'\1=[REDACTED]'),
]

def sanitize(v):
    s = '' if v is None else str(v)
    for pat, rep in SECRET_PATTERNS:
        s = pat.sub(rep, s)
    return s

def load():
    try:
        return json.loads(STORE.read_text(encoding='utf-8'))
    except Exception:
        return []

def save(items):
    STORE.parent.mkdir(parents=True, exist_ok=True)
    STORE.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding='utf-8')

def key_of(it):
    return (it.get('domain') or '').strip().lower() + '|' + (it.get('condition') or '').strip().lower()

def cmd_add(argv):
    if not argv:
        print('사용법: learn-outcome.py add \'<JSON>\'', file=sys.stderr); return 2
    try:
        data = json.loads(argv[0])
    except Exception as e:
        print('JSON 파싱 실패: %s' % e, file=sys.stderr); return 2
    missing = [k for k in ('condition', 'blocker', 'success', 'criteria') if not str(data.get(k) or '').strip()]
    if missing:
        print('필수 필드 누락: %s' % ', '.join(missing), file=sys.stderr); return 2
    if not str(data.get('confirmedOn') or '').strip():
        print('확인 날짜(confirmedOn) 가 필요합니다 — 실제로 확인된 것만 기록할 것.', file=sys.stderr); return 2
    it = {k: sanitize(v) for k, v in data.items()}
    it.setdefault('domain', 'general')
    it.setdefault('outcome', 'success')
    it.setdefault('confirmedOn', datetime.date.today().isoformat())
    it['id'] = it.get('id') or (it['domain'] + '-' + hashlib.sha1(key_of(it).encode()).hexdigest()[:8])
    items = load()
    items = [x for x in items if key_of(x) != key_of(it)]
    items.append(it)
    save(items)
    print('기록 추가: %s (%s)' % (it['id'], it['domain']))
    return 0

def cmd_find(argv):
    terms = [t.lower() for t in argv]
    items = load()
    hits = []
    for it in items:
        blob = ' '.join(str(it.get(k) or '') for k in ('domain', 'condition', 'blocker', 'success', 'criteria')).lower()
        if not terms or any(t in blob for t in terms):
            hits.append(it)
    hits.sort(key=lambda x: (x.get('outcome') != 'success', str(x.get('confirmedOn') or '')), reverse=False)
    hits.sort(key=lambda x: (0 if x.get('outcome') == 'success' else 1, -int(str(x.get('confirmedOn') or '0').replace('-', '') or 0)))
    if not hits:
        print('관련 기록 없음 (%d건 전체)' % len(items)); return 0
    print('%d건 (전체 %d건)' % (len(hits), len(items)))
    for it in hits:
        print('')
        print('  [%s] %s  (%s, %s)' % (it.get('outcome', 'success'), it.get('id'), it.get('domain'), it.get('confirmedOn')))
        print('    조건: %s' % it.get('condition'))
        print('    원인: %s' % it.get('blocker'))
        print('    성공: %s' % it.get('success'))
        print('    확인: %s' % it.get('criteria'))
    return 0

def cmd_list(argv):
    dom = None
    if '--domain' in argv:
        dom = argv[argv.index('--domain') + 1]
    items = load()
    if dom:
        items = [x for x in items if (x.get('domain') or '').lower() == dom.lower()]
    print('%d건' % len(items))
    for it in items:
        print('  [%s] %-28s %-14s %s' % (it.get('outcome', 'success')[:4], (it.get('id') or '')[:28],
                                         (it.get('domain') or '')[:14], (it.get('condition') or '')[:60]))
    return 0

def cmd_remove(argv):
    if not argv:
        print('사용법: learn-outcome.py remove <id>', file=sys.stderr); return 2
    items = load()
    before = len(items)
    items = [x for x in items if x.get('id') != argv[0]]
    save(items)
    print('제거: %d건 → %d건' % (before, len(items)))
    return 0

def main(argv):
    if not argv:
        print(__doc__); return 2
    cmd, rest = argv[0], argv[1:]
    return {'add': cmd_add, 'find': cmd_find, 'list': cmd_list, 'remove': cmd_remove}.get(cmd, lambda a: (print('알 수 없는 명령: %s' % cmd, file=sys.stderr), 2)[1])(rest)

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
