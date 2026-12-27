#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""type_map_agent.py — P1 离线诊断工具（mod-v1.0.1）

Agent 辅助的离线环节：只产出报告/建议，**不直接修改** engine-type-map.json。

子命令：
  gen-goldset   从 benchmark 采样生成待人工校正的金标集（source=seed）
  diagnose      用金标集评测 type_router.classify（准确率/混淆矩阵/低置信率）
  mine-errors   输出误判样例
  propose-map   用基线 results.jsonl 统计各类型引擎表现，提出映射调整建议

用法：
  python scripts/type_map_agent.py gen-goldset --benchmark references/query-benchmark-v1.jsonl \
      --out references/type-goldset-v2.jsonl --per-type 50
  python scripts/type_map_agent.py diagnose --goldset references/type-goldset-v2.jsonl
  python scripts/type_map_agent.py propose-map --results ~/.infoseek/baseline/results.jsonl
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import type_router as tr  # noqa: E402

TYPES = ('finance', 'tech', 'sentiment', 'general')


def load_jsonl(p: Path) -> list:
    rows = []
    with p.open(encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except Exception:
                    continue
    return rows


def cmd_gen_goldset(a) -> int:
    rows = load_jsonl(Path(a.benchmark))
    buckets = defaultdict(list)
    for r in rows:
        buckets[r.get('type')].append(r)
    out = []
    for t in TYPES:
        for r in buckets.get(t, [])[:a.per_type]:
            out.append({'id': r['id'], 'query': r['query'], 'type': t,
                        'lang': r.get('lang'), 'source': 'seed',
                        'note': '弱金标：需人工校正 type 后再用于评测'})
    p = Path(a.out)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('w', encoding='utf-8') as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    print(f'[OK] {len(out)} 条 → {p}')
    return 0


def _eval(rows) -> dict:
    conf = {t: Counter() for t in TYPES}
    correct = 0
    low = 0
    errors = []
    for r in rows:
        pred = tr.classify(r.get('query', ''))
        true = r.get('type', 'general')
        conf.setdefault(true, Counter())[pred['type']] += 1
        if pred['type'] == true:
            correct += 1
        else:
            errors.append({'id': r.get('id'), 'query': r.get('query'),
                           'true': true, 'pred': pred['type'],
                           'scores': pred.get('scores'), 'margin': pred.get('margin')})
        if pred.get('low_confidence'):
            low += 1
    n = len(rows) or 1
    per_type = {}
    for t in TYPES:
        tp = conf.get(t, Counter()).get(t, 0)
        total_t = sum(conf.get(t, Counter()).values())
        per_type[t] = {'n': total_t, 'recall': round(tp / total_t, 3) if total_t else 0.0}
    return {'n': len(rows), 'accuracy': round(correct / n, 3),
            'low_confidence_rate': round(low / n, 3),
            'confusion': {t: dict(c) for t, c in conf.items()},
            'per_type': per_type, 'errors': errors}


def cmd_diagnose(a) -> int:
    rows = load_jsonl(Path(a.goldset))
    r = _eval(rows)
    print(json.dumps({k: r[k] for k in ('n', 'accuracy', 'low_confidence_rate', 'per_type')},
                     ensure_ascii=False, indent=2))
    print('混淆矩阵:', json.dumps(r['confusion'], ensure_ascii=False))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f'[OK] 报告 → {a.out}')
    return 0


def cmd_mine_errors(a) -> int:
    r = _eval(load_jsonl(Path(a.goldset)))
    print(json.dumps(r['errors'][:a.limit], ensure_ascii=False, indent=2))
    return 0


def cmd_propose_map(a) -> int:
    rows = load_jsonl(Path(a.results))
    stats = {t: defaultdict(lambda: {'ok': 0, 'empty': 0, 'fail': 0}) for t in TYPES}
    for r in rows:
        t = r.get('type', 'general')
        for eng, st in (r.get('engine_stats') or {}).items():
            for k in ('ok', 'empty', 'fail'):
                stats.setdefault(t, defaultdict(lambda: {'ok': 0, 'empty': 0, 'fail': 0}))[eng][k] += int(st.get(k, 0))
    advice = {}
    for t in TYPES:
        items = []
        for eng, s in stats.get(t, {}).items():
            total = s['ok'] + s['empty'] + s['fail']
            if not total:
                continue
            items.append({'engine': eng, 'ok': s['ok'], 'empty': s['empty'], 'fail': s['fail'],
                          'empty_rate': round(s['empty'] / total, 3),
                          'fail_rate': round(s['fail'] / total, 3),
                          'suggest': ('drop' if s['empty'] / total >= 0.5
                                      else ('isolate' if s['fail'] / total >= 0.5 else 'keep'))})
        advice[t] = sorted(items, key=lambda x: -x['empty_rate'])
    print(json.dumps(advice, ensure_ascii=False, indent=2))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(advice, ensure_ascii=False, indent=2), encoding='utf-8')
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    g = sub.add_parser('gen-goldset')
    g.add_argument('--benchmark', default=str(ROOT / 'references' / 'query-benchmark-v1.jsonl'))
    g.add_argument('--out', default=str(ROOT / 'references' / 'type-goldset-v2.jsonl'))
    g.add_argument('--per-type', type=int, default=50)
    d = sub.add_parser('diagnose')
    d.add_argument('--goldset', default=str(ROOT / 'references' / 'type-goldset-v2.jsonl'))
    d.add_argument('--out', default=None)
    m = sub.add_parser('mine-errors')
    m.add_argument('--goldset', default=str(ROOT / 'references' / 'type-goldset-v2.jsonl'))
    m.add_argument('--limit', type=int, default=50)
    p = sub.add_parser('propose-map')
    p.add_argument('--results', required=True)
    p.add_argument('--out', default=None)
    a = ap.parse_args(argv)
    return {'gen-goldset': cmd_gen_goldset, 'diagnose': cmd_diagnose,
            'mine-errors': cmd_mine_errors, 'propose-map': cmd_propose_map}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
