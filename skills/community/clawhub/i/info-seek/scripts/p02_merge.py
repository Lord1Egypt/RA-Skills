#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""p02_merge.py — P0-2 人工终审分片合并 / 回导 / 验收（mod-v1.0.0）

用法：
    python3 scripts/p02_merge.py --dir <分片目录> [--base <基础jsonl>] [--accept-a1]

行为：
  1. 读 p02_A1.csv / p02_A2.csv / p02_B.csv / p02_C.csv（按 seq 合并，后填覆盖先填）
  2. 只采纳填了 label 的行：label_status=confirmed、label_source=human
  3. 生成 real-queries-v7.jsonl（未填的行保持 pending）
  4. validate + stat + 分组进度

--accept-a1 需显式授权：把 A1 组按种子标签记为人工确认（等于你为这 294 条背书）。
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'core'))

import query_sample_kit as qsk  # noqa: E402

LABELS = {'finance', 'tech', 'sentiment', 'general'}
GROUPS = ('A1', 'A2', 'B', 'C1', 'C2')


def _norm(s) -> str:
    return str(s or '').strip().lower()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True)
    ap.add_argument('--base', default='/sandbox/workspace/infoseek_s0/sample/real-queries-v6.jsonl')
    ap.add_argument('--out', default='/sandbox/workspace/infoseek_s0/sample/real-queries-v7.jsonl')
    ap.add_argument('--accept-a1', action='store_true')
    a = ap.parse_args()

    d = Path(a.dir)
    base = [json.loads(x) for x in Path(a.base).read_text(encoding='utf-8').splitlines() if x.strip()]
    by_seq = {}
    for g in GROUPS:
        p = d / f'p02_{g}.csv'
        if not p.exists():
            print(f'[skip] 缺 {p.name}')
            continue
        n_fill = 0
        with p.open(encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                lab = _norm(r.get('label(待填)'))
                st = _norm(r.get('label_status(待填)'))
                if not lab:
                    continue
                if lab not in LABELS:
                    print(f'  [warn] seq={r.get("seq")} 非法 label={lab!r}，忽略')
                    continue
                if st not in ('confirmed', 'confirm', 'y', 'yes', '1'):
                    print(f'  [warn] seq={r.get("seq")} label 已填但 label_status={st!r}，按未确认处理')
                    continue
                by_seq[int(r['seq'])] = (lab, g)
                n_fill += 1
        print(f'{g}: 已填 {n_fill}')

    # 网页工作台导出的单文件（覆盖分片，优先采纳）
    rv = d / 'ALL_473_reviewed.csv'
    if rv.exists():
        n_rv = 0
        with rv.open(encoding='utf-8-sig', newline='') as f:
            for r in csv.DictReader(f):
                lab = _norm(r.get('label(待填)'))
                st = _norm(r.get('label_status(待填)'))
                if lab in LABELS and st in ('confirmed', 'confirm', 'y', 'yes', '1'):
                    by_seq[int(r['seq'])] = (lab, 'web')
                    n_rv += 1
        print(f'网页导出 {rv.name}: 采纳 {n_rv} 条')

    if a.accept_a1:
        n = 0
        for r in base:
            g = next((gg for gg in GROUPS if gg == 'A1'), None)
            if g and int(r.get('seq', 0)) not in by_seq and _norm(r.get('hint_source')) != 'human':
                pass
        # A1 分片文件为准：仅对 A1 组内未填且种子与分类器一致者批量接受
        pa = d / 'p02_A1.csv'
        if pa.exists():
            with pa.open(encoding='utf-8-sig', newline='') as f:
                for row in csv.DictReader(f):
                    sq = int(row['seq'])
                    if sq in by_seq:
                        continue
                    hint = _norm(row.get('hint(种子参考)'))
                    if hint in LABELS and _norm(row.get('agree')) == '1':
                        by_seq[sq] = (hint, 'A1*')
                        n += 1
        print(f'A1* 批量接受 {n} 条（label_source=human，由你显式授权）')

    out = []
    for r in base:
        sq = int(r.get('seq', 0))
        if sq in by_seq:
            lab, g = by_seq[sq]
            r = {**r, 'label': lab, 'label_status': 'confirmed', 'label_source': 'human',
                 'note': (r.get('note') or '') + f'｜P0-2 终审({g})'}
        else:
            r = {**r, 'label': '', 'label_status': 'pending', 'label_source': ''}
        out.append(r)

    op = Path(a.out)
    op.parent.mkdir(parents=True, exist_ok=True)
    op.write_text('\n'.join(json.dumps(x, ensure_ascii=False) for x in out) + '\n', encoding='utf-8')

    v = qsk.validate(op)
    st = qsk.stat(op)
    print(f"\n写入 {op}  共 {len(out)} 条")
    print(f"validate: ok={v['ok']} verdict={v['verdict']} confirmed={v['confirmed']}"
          f" ({v['confirmed']/max(1,v['rows']):.1%}) errors={len(v['errors'])} warnings={len(v['warnings'])}")
    print('label 分布:', st['label'])
    pending = [r['seq'] for r in out if r['label_status'] != 'confirmed']
    print(f'仍待审: {len(pending)} 条' + (f" 前 20: {pending[:20]}" if pending else '') )
    return 0 if v['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
