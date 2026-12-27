#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""type_review.py — 低置信样本闭环（G1–G5 · mod-v1.0.0）

G1 export-lowconf  读 type-decisions.jsonl → 去重/频次 → type-lowconf.jsonl（保留已有审核状态）
G2 mark            标记 status（pending/reviewed/new_term/misclassified）+ term/type
G3 mine-terms      低置信 query 分词/共现 → 候选词 + 建议类型（**不自动改词典**）
G4 rotate          decisions 按日归档 + 保留 N 天
G5 cron            定期导出（--if-due 门控，状态文件记录上次执行）

用法：
  python scripts/type_review.py export-lowconf [--min-count 1] [--limit 200]
  python scripts/type_review.py mine-terms [--top 30]
  python scripts/type_review.py mark --query "财报 芯片" --status new_term --term 财报
  python scripts/type_review.py rotate --keep-days 30
  python scripts/type_review.py cron --if-due 604800
  python scripts/type_review.py report
"""
import argparse
import json
import os
import re
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).parent.parent
DATA_DIR = Path(os.environ.get('INFOSEEK_DATA_DIR') or (Path.home() / '.infoseek'))
DECISIONS = DATA_DIR / 'type-decisions.jsonl'
LOWCONF = DATA_DIR / 'type-lowconf.jsonl'
ARCHIVE_DIR = DATA_DIR / 'type-decisions-archive'
CRON_STATE = DATA_DIR / 'type-review-cron.json'
TYPE_MAP = ROOT / 'references' / 'engine-type-map.json'

STATUSES = ('pending', 'reviewed', 'new_term', 'misclassified')
STOPWORDS = {
    '什么', '怎么', '如何', '为什么', '多少', '哪个', '哪些', '是否', '可以', '需要',
    '最新', '现在', '今天', '今年', '去年', '以及', '关于', '相关', '进行', '一个',
    '我们', '他们', '这个', '那个', '还是', '或者', '而且', '但是', '因为', '所以',
    'the', 'and', 'for', 'with', 'from', 'that', 'this', 'what', 'how',
}
# 意图/操作/程序类高频词：即使高频也不该进类型词典（实测 900 条演练 top15 全是这类）
INTENT_WORDS = {
    '办理', '流程', '材料', '要求', '政策', '规定', '条件', '步骤', '指南', '方法',
    '攻略', '推荐', '对比', '区别', '案例', '数据', '情况', '问题', '原因', '影响',
    '分析', '趋势', '前景', '报告', '资讯', '新闻', '动态', '介绍', '说明', '标准',
    '申请', '审核', '查询', '下载', '入口', '官网', '时间', '费用', '价格', '名单',
    'analysis', 'application', 'process', 'requirement', 'requirements', 'procedure',
    'policy', 'coverage', 'common', 'mixed', 'latest', 'guide', 'how', 'what',
    'review', 'report', 'news', 'update', 'overview', 'comparison', 'difference',
    'status', 'check', 'list', 'tips', 'best', 'top', 'vs', 'using',
    'benchmark', 'performance', 'recommendation', 'recommendations', 'source',
    'sources', 'online', 'portal', 'eligibility', 'questions', 'answers',
    'tutorial', 'example', 'examples', 'definition', 'introduction', 'ranking',
    'explain', 'meaning', 'compare', 'choose', 'start', 'beginner', 'faq',
    '注意', '事项', '注意事', '意事项', '常见', '解答', '答疑', '门槛', '须知',
    '要点', '重点', '细节', '经验', '分享', '汇总', '大全', '一览', '详解',
    'mixed', 'analysis', 'answer', 'question', 'detail', 'details', 'summary',
    '清单', '线上', '意事', '解决', '处理', '准备', '获取', '查看', '了解', '掌握',
    '情况', '方向', '作用', '效果', '优势', '劣势', '优缺点', '注意事项',
}


def _norm(q) -> str:
    return ' '.join(str(q or '').lower().split())


def load_jsonl(p: Path) -> list:
    rows = []
    if not Path(p).exists():
        return rows
    with Path(p).open(encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except Exception:
                continue
    return rows


def _atomic_write(p: Path, rows) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(p.parent), prefix=f'.{p.stem}.', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp):
            try:
                os.unlink(tmp)
            except OSError:
                pass


def export_lowconf(decisions: Path = None, out: Path = None,
                   min_count: int = 1, limit: int = None) -> dict:
    """G1：聚合低置信样本；合并已有审核状态。"""
    decisions = Path(decisions or DECISIONS)
    out = Path(out or LOWCONF)
    prev = {_norm(r.get('query')): r for r in load_jsonl(out)}
    agg = {}
    for r in load_jsonl(decisions):
        if not r.get('low_confidence'):
            continue
        key = _norm(r.get('query'))
        if not key:
            continue
        e = agg.setdefault(key, {'query': r.get('query'), 'count': 0, 'types': Counter(),
                                 'raw_types': Counter(),
                                 'scores': [], 'margins': [], 'last_ts': ''})
        e['count'] += 1
        e['types'][r.get('classified', 'general')] += 1
        e['raw_types'][_raw_type(r) or 'general'] += 1
        if isinstance(r.get('score'), (int, float)):
            e['scores'].append(r['score'])
        if isinstance(r.get('margin'), (int, float)):
            e['margins'].append(r['margin'])
        e['last_ts'] = max(e['last_ts'], str(r.get('ts', '')))
    rows = []
    for key, e in agg.items():
        if e['count'] < min_count:
            continue
        p = prev.get(key, {})
        _non_gen = [(k, v) for k, v in e['raw_types'].items() if k != 'general']
        _raw = max(_non_gen, key=lambda kv: kv[1])[0] if _non_gen else ''
        rows.append({
            'query': e['query'], 'count': e['count'],
            'suggested_type': _raw or 'general',
            'raw_type': _raw,
            'raw_type_votes': dict(e['raw_types']),
            'type_votes': dict(e['types']),
            'avg_score': round(sum(e['scores']) / len(e['scores']), 2) if e['scores'] else 0,
            'avg_margin': round(sum(e['margins']) / len(e['margins']), 2) if e['margins'] else 0,
            'last_ts': e['last_ts'],
            'status': p.get('status', 'pending'),
            'term': p.get('term', ''),
            'type': p.get('type', ''),
        })
    rows.sort(key=lambda r: (-r['count'], r['query']))
    if limit:
        rows = rows[:int(limit)]
    _atomic_write(out, rows)
    return {'out': str(out), 'total': len(rows),
            'by_status': dict(Counter(r['status'] for r in rows))}


def mark(out: Path = None, query: str = '', status: str = 'reviewed',
         term: str = '', typ: str = '') -> dict:
    """G2：更新单条审核状态。"""
    if status not in STATUSES:
        raise ValueError(f'非法 status: {status}（合法: {STATUSES}）')
    out = Path(out or LOWCONF)
    rows = load_jsonl(out)
    key = _norm(query)
    hit = None
    for r in rows:
        if _norm(r.get('query')) == key:
            hit = r
            r['status'] = status
            if term:
                r['term'] = term
            if typ:
                r['type'] = typ
            break
    if hit is None:
        raise ValueError(f'低置信样本中不存在: {query}')
    _atomic_write(out, rows)
    return {'ok': True, 'query': hit['query'], 'status': status,
            'term': hit.get('term', ''), 'type': hit.get('type', '')}


# jieba 经 core/jieba_bridge 单源委托（全仓约束：仅 bridge 裸 import jieba）
_BRIDGE = {'loaded': False, 'mod': None}


def _lcut(seg: str) -> list:
    if not _BRIDGE['loaded']:
        _BRIDGE['loaded'] = True
        try:
            _root = Path(__file__).resolve().parent.parent
            for _p in (str(_root / 'core'), str(_root / 'scripts'), str(_root)):
                if _p not in sys.path:
                    sys.path.insert(0, _p)
            import jieba_bridge as _jb
            _BRIDGE['mod'] = _jb
        except Exception:
            _BRIDGE['mod'] = None
    if _BRIDGE['mod'] is None:
        return []
    try:
        return list(_BRIDGE['mod'].lcut(seg) or [])
    except Exception:
        return []


def _tokens(text: str) -> set:
    toks = set()
    words = [w.lower() for w in re.findall(r'[a-zA-Z][a-zA-Z0-9_\-]{1,}', text or '')]
    toks.update(words)
    # 英文相邻共现（bigram）→ "ev maker" / "ai chip"
    for i in range(len(words) - 1):
        a, b = words[i], words[i + 1]
        if (a not in STOPWORDS and b not in STOPWORDS
                and a not in INTENT_WORDS and b not in INTENT_WORDS
                and len(a) + len(b) <= 24):
            toks.add(f'{a} {b}')
    for seg in re.findall(r'[\u4e00-\u9fff]{2,}', text or ''):
        cut = [w for w in _lcut(seg) if len(w) >= 2]
        if cut:
            toks.update(cut)
            continue
        for n in (2, 3, 4):
            for i in range(len(seg) - n + 1):
                toks.add(seg[i:i + n])
    return {t for t in toks if t not in STOPWORDS and t not in INTENT_WORDS
            and len(t) >= 2 and not re.fullmatch(r'\d{4}', t)}


def _known_terms() -> set:
    try:
        d = json.loads(TYPE_MAP.read_text(encoding='utf-8'))
        out = set()
        for kws in (d.get('keywords') or {}).values():
            out.update(str(k).lower() for k in kws)
        return out
    except Exception:
        return set()


def _raw_type(rec: dict) -> str:
    """最可能类型：优先决策记录里的 raw_type，缺失则现场复算 classify。

    low_confidence 时 classify 把 type 强制回 general，classified 字段不携带信息；
    raw_type（最高分的类型）才是"若补词则可能归属"的方向。
    """
    if 'raw_type' in rec:
        return str(rec.get('raw_type') or '')
    try:
        import type_router
        c = type_router.classify(rec.get('query', ''))
        sc = c.get('scores') or {}
        ordered = sorted(sc.items(), key=lambda kv: kv[1], reverse=True)
        if not ordered or ordered[0][1] <= 0:
            return ''
        if len(ordered) > 1 and ordered[0][1] <= ordered[1][1]:
            return ''      # 并列不可判方向
        return ordered[0][0]
    except Exception:
        return ''


def mine_terms(lowconf: Path = None, top: int = 30, include_intent: bool = False,
               min_count: int = 2) -> list:
    """G3：低置信 query → 候选词 + 建议类型（不写词典）。

    投票用 raw_type（最可能类型）而非 classified（恒 general）；
    零命中样本不投票，其高频词多为通用意图词。
    """
    rows = load_jsonl(Path(lowconf or LOWCONF))
    known = _known_terms()
    freq = Counter()
    votes = defaultdict(Counter)
    samples = defaultdict(list)
    for r in rows:
        q = r.get('query', '')
        raw = _raw_type(r)
        for t in _tokens(q):
            freq[t] += 1
            if raw:
                votes[t][raw] += 1
            if len(samples[t]) < 3:
                samples[t].append(q)
    out = []
    for term, n in freq.most_common():
        if n < min_count or term in known:
            continue
        if not include_intent and term in INTENT_WORDS:
            continue
        tc = votes[term]
        major, mv = tc.most_common(1)[0] if tc else ('', 0)
        if not tc:
            kinds = 'no_signal'
        elif mv / n >= 0.6:
            kinds = 'candidate'
        else:
            kinds = 'weak'
        out.append({'term': term, 'count': n, 'suggested_type': major or '',
                    'purity': round(mv / n, 2) if n else 0.0,
                    'kinds': kinds, 'votes': dict(tc), 'samples': samples[term]})
    order = {'candidate': 0, 'weak': 1, 'no_signal': 2}
    out.sort(key=lambda x: (order.get(x['kinds'], 3), -x['count']))
    out = _dedupe_cjk(out)
    return out[:top]


def _dedupe_cjk(items: list) -> list:
    """中文无分词：同频次的短片段被更长的同源片段吸收（个税←个税专项扣除）。"""
    items = sorted(items, key=lambda x: (-len(x['term']), -x['count']))
    kept = []
    for it in items:
        t = it['term']
        if re.fullmatch(r'[\u4e00-\u9fff]+', t):
            if any(t != k['term'] and t in k['term'] and it['count'] == k['count']
                   and re.fullmatch(r'[\u4e00-\u9fff]+', k['term']) for k in kept):
                continue
        kept.append(it)
    kept.sort(key=lambda x: (order_of(x), -x['count']))
    return kept


def order_of(x):
    return {'candidate': 0, 'weak': 1, 'no_signal': 2}.get(x['kinds'], 3)


def analyze_lowconf(lowconf: Path = None, top: int = 15, min_count: int = 2) -> dict:
    """低置信结构诊断：区分「缺词（有最可能类型）」与「真 general（零命中）」。"""
    rows = load_jsonl(Path(lowconf or LOWCONF))
    zero = sum(1 for r in rows if not _raw_type(r))
    n = len(rows)
    return {'total': n, 'zero_hit': zero,
            'zero_hit_rate': round(zero / n, 3) if n else 0.0,
            'need_term': n - zero,
            'need_term_rate': round((n - zero) / n, 3) if n else 0.0,
            'top_terms': mine_terms(lowconf, top=top, min_count=min_count)}


def rotate(decisions: Path = None, keep_days: int = 30,
           archive_dir: Path = None) -> dict:
    """G4：按日归档并清空原文件；删除超期归档。"""
    decisions = Path(decisions or DECISIONS)
    archive_dir = Path(archive_dir or ARCHIVE_DIR)
    rows = load_jsonl(decisions)
    by_day = defaultdict(list)
    for r in rows:
        day = str(r.get('ts', ''))[:10] or time.strftime('%Y-%m-%d')
        by_day[day].append(r)
    archive_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for day, items in by_day.items():
        p = archive_dir / f'type-decisions-{day}.jsonl'
        # 追加：同一天可能有多个决策文件轮转，覆盖会丢数据
        archive_dir.mkdir(parents=True, exist_ok=True)
        with p.open('a', encoding='utf-8') as f:
            for r in items:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
        written.append(str(p))
    if rows:
        _atomic_write(decisions, [])
    cutoff = time.time() - keep_days * 86400
    removed = []
    for p in archive_dir.glob('type-decisions-*.jsonl'):
        try:
            if p.stat().st_mtime < cutoff:
                p.unlink()
                removed.append(p.name)
        except OSError:
            pass
    return {'archived_days': len(by_day), 'written': written,
            'removed': removed, 'cleared': bool(rows)}


def cron(if_due: int = 604800, decisions: Path = None, out: Path = None,
         keep_days: int = 30, archive_dir: Path = None) -> dict:
    """G5：定期导出（--if-due 门控）。"""
    now = int(time.time())
    state = {}
    if CRON_STATE.exists():
        try:
            state = json.loads(CRON_STATE.read_text(encoding='utf-8'))
        except Exception:
            state = {}
    last = int(state.get('last_run', 0))
    if if_due > 0 and now - last < if_due:
        return {'skipped': True, 'last_run': last, 'due_in': if_due - (now - last)}
    r = export_lowconf(decisions, out)
    an = analyze_lowconf(out, top=10)
    rot = rotate(decisions, keep_days=keep_days, archive_dir=archive_dir)
    CRON_STATE.parent.mkdir(parents=True, exist_ok=True)
    CRON_STATE.write_text(json.dumps({'last_run': now,
                                      'total': r['total'],
                                      'terms': len(an['top_terms'])}, ensure_ascii=False),
                          encoding='utf-8')
    return {'skipped': False, 'export': r, 'top_terms': an['top_terms'][:5],
            'analysis': {'zero_hit_rate': an['zero_hit_rate'],
                         'need_term_rate': an['need_term_rate']},
            'rotate': rot}


def report(lowconf: Path = None) -> dict:
    rows = load_jsonl(Path(lowconf or LOWCONF))
    return {'total': len(rows),
            'by_status': dict(Counter(r.get('status', 'pending') for r in rows)),
            'top': [{'query': r['query'], 'count': r['count'],
                     'suggested_type': r.get('suggested_type')} for r in rows[:10]],
            'decisions_exists': DECISIONS.exists(),
            'lowconf_exists': LOWCONF.exists()}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    e = sub.add_parser('export-lowconf')
    e.add_argument('--decisions', default=str(DECISIONS))
    e.add_argument('--out', default=str(LOWCONF))
    e.add_argument('--min-count', type=int, default=1)
    e.add_argument('--limit', type=int, default=None)
    m = sub.add_parser('mark')
    m.add_argument('--out', default=str(LOWCONF))
    m.add_argument('--query', required=True)
    m.add_argument('--status', default='reviewed', choices=STATUSES)
    m.add_argument('--term', default='')
    m.add_argument('--type', default='')
    t = sub.add_parser('mine-terms')
    t.add_argument('--lowconf', default=str(LOWCONF))
    t.add_argument('--top', type=int, default=30)
    t.add_argument('--include-intent', action='store_true')
    t.add_argument('--min-count', type=int, default=2)
    an = sub.add_parser('analyze')
    an.add_argument('--lowconf', default=str(LOWCONF))
    an.add_argument('--top', type=int, default=15)
    an.add_argument('--min-count', type=int, default=2)
    r = sub.add_parser('rotate')
    r.add_argument('--decisions', default=str(DECISIONS))
    r.add_argument('--keep-days', type=int, default=30)
    r.add_argument('--archive-dir', default='')
    c = sub.add_parser('cron')
    c.add_argument('--if-due', type=int, default=604800)
    c.add_argument('--decisions', default=str(DECISIONS))
    c.add_argument('--out', default=str(LOWCONF))
    c.add_argument('--keep-days', type=int, default=30)
    c.add_argument('--archive-dir', default='')
    sub.add_parser('report')
    a = ap.parse_args(argv)
    if a.cmd == 'export-lowconf':
        print(json.dumps(export_lowconf(Path(a.decisions), Path(a.out),
                                        a.min_count, a.limit), ensure_ascii=False, indent=2))
    elif a.cmd == 'mark':
        print(json.dumps(mark(Path(a.out), a.query, a.status, a.term, a.type),
                         ensure_ascii=False, indent=2))
    elif a.cmd == 'mine-terms':
        print(json.dumps(mine_terms(Path(a.lowconf), a.top, a.include_intent, a.min_count),
                         ensure_ascii=False, indent=2))
    elif a.cmd == 'analyze':
        print(json.dumps(analyze_lowconf(Path(a.lowconf), a.top, a.min_count),
                         ensure_ascii=False, indent=2))
    elif a.cmd == 'rotate':
        print(json.dumps(rotate(Path(a.decisions), a.keep_days,
                                Path(a.archive_dir) if a.archive_dir else None),
                         ensure_ascii=False, indent=2))
    elif a.cmd == 'cron':
        print(json.dumps(cron(a.if_due, Path(a.decisions), Path(a.out), a.keep_days,
                              Path(a.archive_dir) if a.archive_dir else None),
                         ensure_ascii=False, indent=2))
    else:
        print(json.dumps(report(), ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
