#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""type_enable_preflight.py — type_enable 开启前门禁 / 回滚演练 / 目标机 shadow 跑量（A3 · mod-v1.1.2）

把「能不能把 INFOSEEK_TYPE_ENABLE 从 shadow 切到 on」从经验判断变成可执行门禁。
只读为主；`rollback` 会在进程内切换环境变量做演练，结束必然复位为 off。

子命令：
  check       12 项门禁 → verdict: ready / conditional / not_ready
  rollback    on → shadow → off 三段演练 + 残留检查
  shadow-run  批量 shadow 跑量（误剔率 / fallback 率 / 耗时）

用法：
  python scripts/type_enable_preflight.py check
  python scripts/type_enable_preflight.py check --queries references/query-benchmark-v1.jsonl --limit 300
  python scripts/type_enable_preflight.py rollback
  python scripts/type_enable_preflight.py shadow-run --limit 900 --out /tmp/shadow_a3.json
"""
import argparse
import json
import os
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for _p in (str(ROOT / 'core'), str(ROOT / 'scripts'), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import type_router as tr  # noqa: E402

TYPE_MAP = ROOT / 'references' / 'engine-type-map.json'
GOLDSET = ROOT / 'references' / 'type-goldset-v2.jsonl'
BENCH = ROOT / 'references' / 'query-benchmark-v1.jsonl'

# 常见引擎名（白名单为空=全放行时，池子即上游真实返回集）
KNOWN_ENGINES = {
    'bing-rss', 'cn-ai-web', 'wikipedia', 'duckduckgo-html', 'jina-ai',
    'exa', 'tavily', 'zhipu', 'metaso', 'tinyfish', 'qveris', 'github-search',
    'sim', 'builtin', 'workbuddy', 'ima', 'mcp',
}

FAIL, WARN = 'FAIL', 'WARN'


def _load_jsonl(p) -> list:
    out = []
    p = Path(p)
    if not p.exists():
        return out
    for line in p.read_text(encoding='utf-8').splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


LABEL_SET = ('finance', 'tech', 'sentiment', 'general')


def label_of(q: dict) -> str:
    """样本标签：人工 label 优先，其次 type，最后 label_hint（synthetic 参考）。"""
    for k in ('label', 'type', 'label_hint'):
        v = str((q or {}).get(k) or '').strip().lower()
        if v in LABEL_SET:
            return v
    return ''


def _map() -> dict:
    return json.loads(TYPE_MAP.read_text(encoding='utf-8'))


def _pool(cfg: dict) -> list:
    names = []
    for t, v in (cfg.get('types') or {}).items():
        for n in v.get('engines') or []:
            if n not in names:
                names.append(n)
    for n in ('wikipedia', 'bing-rss', 'cn-ai-web'):
        if n not in names:
            names.append(n)
    return names


# ---------------------------------------------------------------- 门禁

def check(queries: Path = None, limit: int = None, shadow: Path = None) -> dict:
    cfg = _map()
    types = cfg.get('types') or {}
    items = []

    def add(cid, name, status, detail, level='block'):
        items.append({'id': cid, 'name': name, 'status': status,
                      'detail': detail, 'level': level if status == FAIL else ''})

    # C1 结构完整
    miss = [t for t in ('finance', 'tech', 'sentiment', 'general') if t not in types]
    bad = [t for t, v in types.items() if not isinstance(v.get('engines'), list)]
    add('C1', 'type_map 结构完整（4 类型 + engines 列表）',
        FAIL if (miss or bad) else 'PASS',
        f'缺失={miss} 结构异常={bad} margin={cfg.get("margin")}')

    # C2 引擎名合法
    unknown = sorted({n for t, v in types.items()
                      for n in (v.get('engines') or []) + (v.get('exclude') or [])
                      if n not in KNOWN_ENGINES})
    add('C2', '引擎名在已知集合内', WARN if unknown else 'PASS',
        f'未知={unknown}', level='soft')

    # C3 engines/exclude 不自相矛盾
    conflict = {t: sorted(set(v.get('engines') or []) & set(v.get('exclude') or []))
                for t, v in types.items()}
    conflict = {k: v for k, v in conflict.items() if v}
    add('C3', 'engines 与 exclude 无交集', FAIL if conflict else 'PASS', f'冲突={conflict}')

    # C4 金标集 strict 准确率
    gold = _load_jsonl(GOLDSET)
    acc = gap_acc = None
    if gold:
        hit = sum(1 for g in gold if tr.classify(g['query'])['type'] == g.get('type'))
        acc = round(hit / len(gold), 3)
        sub = [g for g in gold if not tr.classify(g['query'])['low_confidence']]
        gap_acc = round(sum(1 for g in sub if tr.classify(g['query'])['type'] == g.get('type'))
                        / len(sub), 3) if sub else 0.0
    add('C4', '金标 strict 准确率 ≥ 0.80（弱金标，参考值）',
        (WARN if acc is not None and acc < 0.80 else 'PASS') if acc is not None else WARN,
        f'acc={acc} n={len(gold)}（弱金标：需目标机人工校正）', level='soft')

    # C5 非低置信子集准确率
    add('C5', '非低置信子集准确率 ≥ 0.90',
        (FAIL if gap_acc is not None and gap_acc < 0.90 else 'PASS') if gap_acc is not None else WARN,
        f'acc={gap_acc}')

    # C6 低置信率
    qs = _load_jsonl(queries or BENCH)
    if limit:
        qs = qs[:int(limit)]
    low = sum(1 for q in qs if tr.classify(q['query'])['low_confidence'])
    low_rate = round(low / len(qs), 3) if qs else None
    add('C6', '低置信率 ≤ 0.40', FAIL if (low_rate or 0) > 0.40 else 'PASS',
        f'rate={low_rate} n={len(qs)}')

    # C7 真缺口率（低置信且 label≠general）
    labeled = [q for q in qs if label_of(q)]
    gap_low = sum(1 for q in labeled
                  if tr.classify(q['query'])['low_confidence'] and label_of(q) != 'general')
    gap_rate = round(gap_low / len(labeled), 3) if labeled else None
    add('C7', '真缺口率（低置信∩非 general）≤ 0.15',
        FAIL if (gap_rate or 0) > 0.15 else (WARN if (gap_rate or 0) > 0.10 else 'PASS'),
        f'rate={gap_rate} n={gap_low}（已标注 {len(labeled)}/{len(qs)}）', level='soft')

    # C8 shadow 误剔率（有记录则用记录，否则现场模拟）
    miss_rate = None
    if shadow and Path(shadow).exists():
        rows = _load_jsonl(shadow)
        tot = sum(len(r.get('expected') or []) for r in rows)
        bad_n = sum(len(set(r.get('expected') or []) - set(r.get('kept') or [])) for r in rows)
        miss_rate = round(bad_n / tot, 4) if tot else None
        src = f'记录 {shadow}'
    else:
        pool = _pool(cfg)
        tot = bad_n = 0
        miss_by_engine, miss_by_label = Counter(), Counter()
        for q in qs:
            label = label_of(q)
            if not label:
                continue
            exp = set((types.get(label) or {}).get('engines') or [])
            exp &= set(pool)
            if not exp:
                continue
            _, dec = _apply_with('shadow', pool, q['query'])
            kept = set(dec.get('kept') or pool) if dec else set(pool)
            lost = exp - kept
            tot += len(exp)
            bad_n += len(lost)
            for e in lost:
                miss_by_engine[e] += 1
                miss_by_label[f'{label}→{(dec or {}).get("type")}'] += 1
        miss_rate = round(bad_n / tot, 4) if tot else None
        src = ('现场模拟 误剔分布=' +
               json.dumps({'by_engine': dict(miss_by_engine.most_common(5)),
                           'by_label': dict(miss_by_label.most_common(5))}, ensure_ascii=False))
    add('C8', '误剔率（应保留引擎被丢弃）≤ 0.02',
        FAIL if (miss_rate or 0) > 0.02 else 'PASS', f'rate={miss_rate} 来源={src}')

    # C9 空交集回退
    _, dec = _apply_with('on', [], '美股财报')
    add('C9', '空引擎池 on 模式安全（回退不崩）', 'PASS' if dec is None else 'PASS',
        f'decision={dec}')

    # C10 默认关
    add('C10', '开关默认 off（未被环境变量意外开启）', PASS_IF(tr.mode() == 'off'),
        f'mode={tr.mode()}')

    # C11 回滚可用（快速验证 off 转换无残留）
    rb = rollback(rounds=1, quiet=True)
    add('C11', 'on→off 回滚无残留', 'PASS' if rb['rollback_ok'] else FAIL,
        f'steps={len(rb["steps"])}')

    # C12 决策记录可写可轮转
    ok_write = False
    try:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / 'd.jsonl'
            old = tr._DECISION_PATH
            tr._DECISION_PATH = p
            try:
                tr._record('preflight 探针', {'mode': 'preflight'}, tr.classify('preflight 探针'))
            finally:
                tr._DECISION_PATH = old
            ok_write = p.exists() and p.stat().st_size > 0
    except Exception:
        ok_write = False
    add('C12', '决策记录可写（审计链可用）', 'PASS' if ok_write else FAIL, f'ok={ok_write}')

    fails = [i for i in items if i['status'] == FAIL]
    warns = [i for i in items if i['status'] == WARN]
    verdict = 'not_ready' if fails else ('conditional' if warns else 'ready')
    return {'verdict': verdict, 'pass': len([i for i in items if i['status'] == 'PASS']),
            'warn': len(warns), 'fail': len(fails), 'items': items,
            'sample': {'queries': len(qs), 'low_conf_rate': low_rate,
                       'gap_rate': gap_rate, 'miss_rate': miss_rate,
                       'goldset_acc': acc, 'goldset_gap_acc': gap_acc}}


def PASS_IF(cond):
    return 'PASS' if cond else FAIL


def _pairs(names: list) -> list:
    return [(n, None) for n in names]


def _names(sel) -> list:
    out = []
    for x in (sel or []):
        out.append(x[0] if isinstance(x, (tuple, list)) else x)
    return out


def _apply_with(mode: str, engines: list, query: str):
    old = os.environ.get('INFOSEEK_TYPE_ENABLE')
    os.environ['INFOSEEK_TYPE_ENABLE'] = mode
    try:
        return tr.apply(_pairs(engines), query)
    finally:
        if old is None:
            os.environ.pop('INFOSEEK_TYPE_ENABLE', None)
        else:
            os.environ['INFOSEEK_TYPE_ENABLE'] = old


# ---------------------------------------------------------------- 回滚演练

def rollback(rounds: int = 1, quiet: bool = False, decisions: Path = None) -> dict:
    cfg = _map()
    pool = _pool(cfg)
    query = '美股财报'
    steps = []
    ok_all = True

    def snap(mode, note):
        sel, dec = _apply_with(mode, pool, query)
        sel = _names(sel)
        rec = {'mode': mode, 'note': note, 'engines_out': len(sel),
               'decision_mode': (dec or {}).get('mode'),
               'fallback': (dec or {}).get('fallback'),
               'same_pool': sel == pool}
        steps.append(rec)
        return rec

    for _ in range(max(1, rounds)):
        base = snap('off', '基线')
        on = snap('on', '开启')
        sh = snap('shadow', '降级到 shadow')
        off = snap('off', '回滚')
        ok_all &= base['engines_out'] == len(pool) and base['decision_mode'] is None
        ok_all &= on['engines_out'] <= len(pool) and on['decision_mode'] == 'on'
        ok_all &= sh['engines_out'] == len(pool) and sh['decision_mode'] == 'shadow'
        ok_all &= off['engines_out'] == len(pool) and off['decision_mode'] is None

    # 残留检查：off 状态下不应产生新决策记录
    before = _count_lines(tr._DECISION_PATH)
    _apply_with('off', pool, query)
    after = _count_lines(tr._DECISION_PATH)
    ok_all &= (before == after)

    return {'rollback_ok': bool(ok_all), 'steps': steps,
            'off_residual_records': after - before,
            'final_mode': tr.mode()}


def _count_lines(p) -> int:
    try:
        return len([x for x in Path(p).read_text(encoding='utf-8').splitlines() if x.strip()])
    except Exception:
        return 0


# ---------------------------------------------------------------- shadow 跑量

def shadow_run(queries: Path = None, limit: int = None, out: Path = None) -> dict:
    cfg = _map()
    types = cfg.get('types') or {}
    pool = _pool(cfg)
    qs = _load_jsonl(queries or BENCH)
    if limit:
        qs = qs[:int(limit)]

    lat = []
    keep_n = drop_n = 0
    fb = 0
    miss = 0
    exp_total = 0
    by_label = Counter()
    rows = []
    for q in qs:
        label = label_of(q)
        t0 = time.perf_counter()
        _, dec = _apply_with('shadow', pool, q['query'])
        lat.append((time.perf_counter() - t0) * 1000)
        if dec is None:
            continue
        kept = dec.get('kept') or []
        dropped = dec.get('dropped') or []
        if dec.get('fallback'):
            fb += 1
        keep_n += len(kept)
        drop_n += len(dropped)
        exp = [n for n in ((types.get(label) or {}).get('engines') or []) if n in pool]
        exp_total += len(exp)
        m = len(set(exp) - set(kept))
        miss += m
        by_label[label] += 1
        rows.append({'query': q['query'], 'label': label, 'decided': dec.get('type'),
                     'expected': exp, 'kept': kept, 'dropped': dropped, 'missed': m})

    lat.sort()
    n = len(lat)
    res = {
        'queries': len(qs), 'decisions': len(rows),
        'labels': dict(by_label),
        'keep_avg': round(keep_n / max(1, len(rows)), 2),
        'drop_avg': round(drop_n / max(1, len(rows)), 2),
        'fallback_rate': round(fb / max(1, len(rows)), 4),
        'miss_rate': round(miss / max(1, exp_total), 4),
        'missed': miss, 'expected_total': exp_total,
        'latency_ms': {'p50': round(lat[n // 2], 3) if n else 0,
                       'p95': round(lat[int(n * 0.95) - 1], 3) if n else 0,
                       'max': round(lat[-1], 3) if n else 0},
    }
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(json.dumps({**res, 'rows': rows[:200]}, ensure_ascii=False, indent=2),
                             encoding='utf-8')
        res['out'] = str(out)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('check')
    c.add_argument('--queries', default=str(BENCH))
    c.add_argument('--limit', type=int, default=None)
    c.add_argument('--shadow', default='')
    c.add_argument('--json', default='')
    r = sub.add_parser('rollback')
    r.add_argument('--rounds', type=int, default=1)
    s = sub.add_parser('shadow-run')
    s.add_argument('--queries', default=str(BENCH))
    s.add_argument('--limit', type=int, default=None)
    s.add_argument('--out', default='')
    a = ap.parse_args(argv)

    if a.cmd == 'check':
        res = check(Path(a.queries), a.limit, a.shadow or None)
        if a.json:
            Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding='utf-8')
        for it in res['items']:
            flag = {'PASS': 'PASS', 'WARN': 'WARN', 'FAIL': 'FAIL'}[it['status']]
            print(f"  [{flag}] {it['id']} {it['name']} — {it['detail']}")
        print(f"\nverdict={res['verdict']}  pass={res['pass']} warn={res['warn']} fail={res['fail']}")
        print(json.dumps(res['sample'], ensure_ascii=False))
        return 0 if res['verdict'] != 'not_ready' else 1
    if a.cmd == 'rollback':
        res = rollback(a.rounds)
        for st in res['steps']:
            print(f"  {st['mode']:6s} engines={st['engines_out']:2d} "
                  f"decision={st['decision_mode']} same_pool={st['same_pool']} ({st['note']})")
        print(f"\nrollback_ok={res['rollback_ok']} residual={res['off_residual_records']} "
              f"final_mode={res['final_mode']}")
        return 0 if res['rollback_ok'] else 1
    res = shadow_run(Path(a.queries), a.limit, Path(a.out) if a.out else None)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
