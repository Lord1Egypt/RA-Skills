#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_p1_l3_smoke.py — P1#1 冒烟脚本 mock 自测（沙箱，不触网）"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

from p1_l3_smoke import run_smoke  # noqa: E402

_P = _F = 0


def check(name, cond, extra=''):
    global _P, _F
    if cond:
        _P += 1
        print(f'  PASS {name} {extra}')
    else:
        _F += 1
        print(f'  FAIL {name} {extra}')


def mk_fetcher(level, text, err=None):
    def _f(args):
        return {'extraction_level': level, 'content': text, 'fetch_error': err}
    return _f


print('=== P1#1 冒烟逻辑（mock） ===')
long = 'x' * 200
r1 = run_smoke('https://login.example/p', 3, 100, fetcher=mk_fetcher(3, long))
check('A1 level=3 且正文足 → ok', r1['ok'] is True, f"level={r1['extraction_level']} chars={r1['chars']}")

r2 = run_smoke('https://login.example/p', 3, 100, fetcher=mk_fetcher(1, long))
check('A2 level=1（未走凭证）→ not ok', r2['ok'] is False)

r3 = run_smoke('https://login.example/p', 3, 100, fetcher=mk_fetcher(3, 'short'))
check('A3 正文过短 → not ok', r3['ok'] is False, f"chars={r3['chars']}")

r4 = run_smoke('https://login.example/p', 3, 100, fetcher=mk_fetcher(3, 'x' * 300))
check('A4 摘要≤200 字（脱敏）', len(r4['summary']) <= 200, f"len={len(r4['summary'])}")

# 脱敏：结果 dict 不含凭证字段
check('A5 结果不含 credential/key 字段',
      not any(k for k in r4 if 'cred' in k.lower() or 'key' in k.lower() or 'token' in k.lower()))

check('A6 fetch_error 透传', run_smoke('u', 3, 1, fetcher=mk_fetcher(3, 'x', 'timeout'))['fetch_error'] == 'timeout')

print(f'\nP1#1 冒烟脚本自测: {_P} PASS / {_F} FAIL')
sys.exit(0 if _F == 0 else 1)
