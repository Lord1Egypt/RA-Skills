#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""compensation_probe.py — 用基线结果回放 P2 补偿判定（mod-v1.0.0）

读取 baseline_runner 的 results.jsonl，逐条回放覆盖/隔离判定，输出：
  - need 比例与原因分布
  - 隔离引擎
  - 若需补充，候选池前 N 清单（dry-run，不执行）

用法：
  python scripts/compensation_probe.py --results ~/.infoseek/baseline/results.jsonl \
      --out ~/.infoseek/baseline/compensation_probe
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import compensation as cp  # noqa: E402


def load(p: Path) -> list:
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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--results', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--reset-state', action='store_true')
    a = ap.parse_args(argv)
    rows = load(Path(a.results))
    if a.reset_state:
        cp.reset_state()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    reasons = Counter()
    need = 0
    details = []
    for r in rows:
        res = cp.observe(r.get('query', ''), int(r.get('result_count') or 0),
                         int(r.get('engines_called') or 0), r.get('engine_stats') or {})
        if res.get('need'):
            need += 1
            reasons.update(res.get('reasons') or [])
            details.append({'id': r.get('id'), 'query': r.get('query'),
                            'reasons': res.get('reasons'),
                            'plan': res.get('plan')})
    summary = {'total': len(rows), 'need': need,
               'need_rate': round(need / len(rows), 3) if rows else 0.0,
               'reasons': dict(reasons), 'report': cp.report()}
    (out / 'compensation_probe.json').write_text(
        json.dumps({'summary': summary, 'details': details[:200]},
                   ensure_ascii=False, indent=2), encoding='utf-8')
    md = ['# Compensation Probe (dry-run)', '',
          f"> total: {summary['total']} ｜ need: {summary['need']} ｜ "
          f"need_rate: {summary['need_rate']:.1%}", '',
          '## 原因分布', '', '| reason | count |', '|---|---:|']
    for k, v in reasons.most_common():
        md.append(f'| {k} | {v} |')
    (out / 'compensation_probe.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
