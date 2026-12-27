#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""type_shadow.py — A1 shadow 跑量分析（mod-v1.0.0）

在不改变任何线上行为的前提下，逐条模拟「type_map 会启用/剔除哪些引擎」，并核对
被剔除引擎在该 query 上的真实表现（来自基线 results.jsonl）：

  - 分类分布 / 低置信率
  - 保留比例（keep / actual）
  - 落空率（交集为空 → 回退全集）
  - 被剔除引擎频次
  - **误剔率**：被剔除引擎中「有产出（ok≥1 且 empty_rate≤0.5）」的占比

用法：
  python scripts/type_shadow.py --results <results.jsonl> --out <dir> [--benchmark <jsonl>]

无 --results 时退化为静态 shadow（只统计会剔除什么，不算误剔）。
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
    if not Path(p).exists():
        return rows
    with Path(p).open(encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except Exception:
                    continue
    return rows


def analyze(results: list, benchmark: list = None) -> dict:
    bmap = {r['id']: r for r in (benchmark or [])}
    stats = {
        'total': 0, 'low_conf': 0, 'fallback': 0,
        'by_type': defaultdict(lambda: {'n': 0, 'kept': 0, 'actual': 0,
                                        'drops': Counter(), 'misdrop': 0,
                                        'dropped_total': 0}),
        'engines_dropped': Counter(), 'engines_misdropped': Counter(),
    }
    for r in results:
        q = r.get('query', '')
        cls = tr.classify(q)
        typ = cls['type']
        allowed = tr.enabled_for_type(typ)
        excluded = tr.excluded_for_type(typ)
        perf = r.get('engine_stats') or {}
        actual = list(perf.keys())
        kept, dropped = [], []
        for e in actual:
            ce = tr._canon(e)
            ok = (ce in allowed or not allowed) and ce not in excluded
            (kept if ok else dropped).append(e)
        st = stats['by_type'][typ]
        st['n'] += 1
        st['kept'] += len(kept)
        st['actual'] += len(actual)
        if not kept:
            stats['fallback'] += 1
        if cls.get('low_confidence'):
            stats['low_conf'] += 1
        for e in dropped:
            st['drops'][e] += 1
            st['dropped_total'] += 1
            stats['engines_dropped'][e] += 1
            s = perf.get(e) or {}
            total = sum(int(s.get(k, 0)) for k in ('ok', 'empty', 'fail'))
            empty_rate = int(s.get('empty', 0)) / total if total else 1.0
            if int(s.get('ok', 0)) >= 1 and empty_rate <= 0.5:
                st['misdrop'] += 1
                stats['engines_misdropped'][e] += 1
        stats['total'] += 1

    total = stats['total'] or 1
    dropped_total = sum(stats['engines_dropped'].values())
    misdrop_total = sum(stats['engines_misdropped'].values())
    by_type = {}
    for t in TYPES:
        s = stats['by_type'].get(t)
        if not s:
            by_type[t] = {'n': 0}
            continue
        by_type[t] = {'n': s['n'],
                      'avg_keep_ratio': round(s['kept'] / s['actual'], 3) if s['actual'] else 0.0,
                      'fallback': 0,
                      'dropped_top': s['drops'].most_common(5),
                      'misdrop': s['misdrop'],
                      'dropped_total': s['dropped_total']}
    summary = {
        'total': stats['total'],
        'low_confidence_rate': round(stats['low_conf'] / total, 3),
        'fallback_rate': round(stats['fallback'] / total, 3),
        'dropped_total': dropped_total,
        'misdrop_total': misdrop_total,
        'misdrop_rate': round(misdrop_total / dropped_total, 3) if dropped_total else 0.0,
        'engines_dropped': dict(stats['engines_dropped'].most_common()),
        'engines_misdropped': dict(stats['engines_misdropped'].most_common()),
        'by_type': by_type,
    }
    # 建议：误剔率阈值（保守 0.2）
    summary['verdict'] = ('hold' if summary['misdrop_rate'] > 0.2
                          else ('shadow_ok' if summary['fallback_rate'] <= 0.2 else 'hold'))
    return summary


def render_md(s: dict) -> str:
    lines = ['# Type Shadow 跑量报告（A1）', '',
             f"> total: {s['total']} ｜ low_conf: {s['low_confidence_rate']:.1%} ｜ "
             f"fallback: {s['fallback_rate']:.1%} ｜ misdrop: {s['misdrop_rate']:.1%} ｜ "
             f"verdict: **{s['verdict']}**", '',
             '## 按类型', '',
             '| type | n | avg_keep | dropped | misdrop | top dropped |',
             '|---|---:|---:|---:|---:|---|']
    for t, v in s['by_type'].items():
        lines.append(f"| {t} | {v.get('n', 0)} | {v.get('avg_keep_ratio', 0)} | "
                     f"{v.get('dropped_total', 0)} | {v.get('misdrop', 0)} | "
                     f"{v.get('dropped_top', [])} |")
    lines += ['', '## 被剔除引擎', '', '| engine | dropped | misdrop |', '|---|---:|---:|']
    for e, n in s['engines_dropped'].items():
        lines.append(f"| {e} | {n} | {s['engines_misdropped'].get(e, 0)} |")
    return '\n'.join(lines) + '\n'


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', default=None)
    ap.add_argument('--benchmark', default=str(ROOT / 'references' / 'query-benchmark-v1.jsonl'))
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    bench = load_jsonl(Path(a.benchmark))
    if a.results:
        results = load_jsonl(Path(a.results))
        s = analyze(results, bench)
    else:
        # 静态 shadow：用基准集，actual = 全集清单（无法算误剔）
        results = [{'id': r.get('id'), 'query': r.get('query'), 'engine_stats': {}} for r in bench]
        s = analyze(results, bench)
    (out / 'type_shadow.json').write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'type_shadow.md').write_text(render_md(s), encoding='utf-8')
    print(json.dumps({k: s[k] for k in ('total', 'low_confidence_rate', 'fallback_rate',
                                         'misdrop_rate', 'verdict')}, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
