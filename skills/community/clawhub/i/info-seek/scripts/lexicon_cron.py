#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lexicon_cron.py — L2 词典自适应定期复核入口（mod-v1.0.0）

设计红线：**只自动挖掘 + 评估，绝不自动晋升**。
  promote 必须经人工审批 + --confirm（见 lexicon_auto_adapt.py），cron 不越权。

三段流程：
  ① export-lowconf：从 type-decisions.jsonl 刷新低置信样本（复用 type_review）
  ② mine --write：从人工终审错判样本挖候选词 → 写入影子词典
  ③ evaluate：影子词典 holdout 评估（G1-G5 门禁），只报告不晋级

cron 友好：--if-due TTL 门控（默认 86400）、--dry-run 只预览、--no-export 跳过导出。
所有动作写 lexicon-autoadapt-log.jsonl 审计。

用法：
    python scripts/lexicon_cron.py                       # 默认 TTL 86400
    python scripts/lexicon_cron.py --if-due 3600         # 每小时档
    python scripts/lexicon_cron.py --dry-run             # 只预览不落盘
    python scripts/lexicon_cron.py --samples <jsonl>     # 指定样本源（跳过 export）

crontab 示例：
    0 4 * * * cd /path/to/infoseek && python scripts/lexicon_cron.py --if-due 86400 >> /tmp/lex_cron.log 2>&1
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'core'))

import lexicon_auto_adapt as la  # noqa: E402

CRON_STATE = ROOT / 'references' / 'lexicon-cron-state.json'
DEFAULT_TTL = 86400


def _run(cmd: list, env: dict) -> dict:
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=str(ROOT))
    raw = (r.stdout or '').strip()
    if r.returncode != 0:
        return {'ok': False, 'rc': r.returncode, 'stderr': (r.stderr or '')[:300]}
    try:
        return {'ok': True, 'data': json.loads(raw)}   # evaluate 输出 indent=1 多行 JSON
    except Exception:
        return {'ok': True, 'raw': raw[:400]}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--if-due', type=int, default=DEFAULT_TTL)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--no-export', action='store_true')
    ap.add_argument('--samples', default=None)
    a = ap.parse_args()

    now = int(time.time())
    state = {}
    if CRON_STATE.exists():
        try:
            state = json.loads(CRON_STATE.read_text(encoding='utf-8'))
        except Exception:
            state = {}
    last = int(state.get('last_run', 0))
    if a.if_due > 0 and now - last < a.if_due:
        print(json.dumps({'skipped': True, 'last_run': last,
                          'due_in': a.if_due - (now - last)}, ensure_ascii=False))
        return 0

    env = dict(os.environ)
    env['INFOSEEK_LEX_AUTOADAPT'] = 'on'
    env['INFOSEEK_LEX_SHADOW_ONLY'] = 'on'
    report = {'ts': time.strftime('%Y-%m-%dT%H:%M:%S'), 'dry_run': a.dry_run,
              'steps': {}, 'promote_called': False}

    # ① export-lowconf（可选）
    samples = a.samples
    if samples is None and not a.no_export:
        exp = _run([sys.executable, 'scripts/type_review.py', 'export-lowconf'], env)
        report['steps']['export'] = exp
        # 导出默认到 ~/.infoseek/type-lowconf.jsonl
        candidates = [Path.home() / '.infoseek' / 'type-lowconf.jsonl',
                      ROOT / 'sample' / 'type-lowconf.jsonl']
        samples = str(next((c for c in candidates if c.exists()), candidates[0]))
    if samples is None:
        samples = str(Path.home() / '.infoseek' / 'type-lowconf.jsonl')
    report['samples'] = samples

    if not Path(samples).exists():
        report['steps']['mine'] = {'ok': False, 'reason': 'samples not found'}
    elif a.dry_run:
        report['steps']['mine'] = {'ok': True, 'skipped': 'dry_run'}
        report['steps']['evaluate'] = {'ok': True, 'skipped': 'dry_run'}
    else:
        # ② mine --write（只挖到影子，不晋升）
        mi = _run([sys.executable, 'scripts/lexicon_auto_adapt.py', 'mine',
                   '--samples', samples, '--write'], env)
        report['steps']['mine'] = mi
        # ③ evaluate（G1-G5，只评估不晋升）
        ev = _run([sys.executable, 'scripts/lexicon_auto_adapt.py', 'evaluate',
                   '--samples', samples], env)
        report['steps']['evaluate'] = ev

    # 审计 + 状态（dry-run 不更新 last_run）
    la._audit('cron', {'dry_run': a.dry_run,
                       'mine_ok': report['steps'].get('mine', {}).get('ok'),
                       'eval_ok': report['steps'].get('evaluate', {}).get('ok')})
    if not a.dry_run:
        state['last_run'] = now
        state['last_report'] = report
        CRON_STATE.parent.mkdir(parents=True, exist_ok=True)
        CRON_STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1),
                              encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
