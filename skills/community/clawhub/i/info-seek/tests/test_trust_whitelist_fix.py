#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_trust_whitelist_fix.py — 政务源白名单误判修复守护（mod-v2.0.1 openfix）

根因：gov.cn 规则仅登记在 policy-research 域，调用方常传主机名/缺省 general →
当前域索引无 gov.cn → 政务一手源恒 tier=4。修复：当前域未命中时补一次跨域
gov.cn 扫描，仅政务源升档，非政务源零串扰。

覆盖：
  A 组 政务源升档（general/agriculture/主机名 domain 下 gov.cn → tier=1）
  B 组 零串扰（非政务源跨错误域仍 tier=4）
  C 组 本就正确保持不变（正确域下 tier=1）
  D 组 缓存一致性（同 url+domain 重复调用结果稳定；清缓存后仍一致）
  E 组 边界（空 url / None / 非 .gov.cn 政府域名不受影响）
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'core'))

from core.trust_sources import (  # noqa: E402
    get_tier_level, query_pattern_index, build_pattern_index,
    clear_pattern_index_cache,
)

_P = _F = 0


def check(name, cond, extra=''):
    global _P, _F
    if cond:
        _P += 1
        print(f'  PASS {name} {extra}')
    else:
        _F += 1
        print(f'  FAIL {name} {extra}')


clear_pattern_index_cache()

print('=== A 组：政务源跨域兜底升档 ===')
check('A1 信阳地方政务·general 域 tier=1',
      get_tier_level('https://www.xinyang.gov.cn/a', 'general') == 1)
check('A2 河南省级政务·agriculture 域 tier=1',
      get_tier_level('https://www.henan.gov.cn/', 'agriculture') == 1)
check('A3 国家统计局·general 域 tier=1',
      get_tier_level('https://www.stats.gov.cn/sj/zxfb/', 'general') == 1)
check('A4 国务院·general 域 tier=1',
      get_tier_level('https://www.gov.cn/zhengce/', 'general') == 1)
check('A5 domain 传主机名形态仍命中 gov.cn',
      get_tier_level('https://www.xinyang.gov.cn/a', 'xinyang.gov.cn') == 1)

print('=== B 组：非政务源零串扰 ===')
check('B1 github 在 finance-research 域仍 tier=4（不误升）',
      get_tier_level('https://github.com/a/b', 'finance-research') == 4)
check('B2 cnki 在 policy-research 域仍 tier=4（不误升）',
      get_tier_level('https://cnki.net/a', 'policy-research') == 4)
check('B3 baidu 在 general 域 tier=4',
      get_tier_level('https://www.baidu.com/s?wd=x', 'general') == 4)

print('=== C 组：本就正确的场景保持不变 ===')
check('C1 sac.gov.cn 在 tech-research 域 tier=1',
      get_tier_level('https://www.sac.gov.cn/', 'tech-research') == 1)
check('C2 gov.cn 在 policy-research 域 tier=1（原生正确域）',
      get_tier_level('https://www.gov.cn/z', 'policy-research') == 1)

print('=== D 组：缓存一致性 ===')
u, dm = 'https://www.xinyang.gov.cn/xxx', 'general'
r1 = query_pattern_index(u, dm)
r2 = query_pattern_index(u, dm)
check('D1 同 (url,domain) 重复调用稳定', r1 == r2 == (1, 30), f'r1={r1} r2={r2}')
clear_pattern_index_cache()
r3 = query_pattern_index(u, dm)
check('D2 清缓存后结果仍一致', r3 == r1, f'r3={r3}')

print('=== E 组：边界 ===')
check('E1 空 url 返回 (4,0)', query_pattern_index('', 'general') == (4, 0))
check('E2 None domain 不崩', get_tier_level('https://www.gov.cn/', None) in (1, 2, 3, 4))
check('E3 非 .gov.cn 政府域名（如 .gov.uk）不被误升',
      get_tier_level('https://www.gov.uk/x', 'general') == 4)

print('=== F 组：评分侧 trust_bonus + final（openfix 核心：不止修 tier）===')
from core.trust_sources import compute_trust_bonus  # noqa: E402

check('F1 政务源 general 域 trust_bonus=30（评分侧兜底）',
      compute_trust_bonus('https://www.xinyang.gov.cn/a', 'general') == 30)
check('F2 政务源主机名 domain 亦=30',
      compute_trust_bonus('https://www.gov.cn/z', 'xinyang.gov.cn') == 30)
check('F3 非政务源 general 域 trust_bonus=0（零串扰）',
      compute_trust_bonus('https://github.com/a/b', 'general') == 0
      and compute_trust_bonus('https://cnki.net/a', 'general') == 0)
check('F4 政务源 policy-research 域仍=30（原生正确不重复）',
      compute_trust_bonus('https://www.gov.cn/z', 'policy-research') == 30)

try:
    from core.anchor_score_v2 import compute_final_score_v2  # noqa: E402
    _gov = {'url': 'https://www.xinyang.gov.cn/a', 'domain': 'general',
            'title': 't', 'summary': '', 'credibility': 50}
    _ng = {'url': 'https://github.com/a/b', 'domain': 'general',
           'title': 't', 'summary': '', 'credibility': 50}
    _rg = compute_final_score_v2(dict(_gov), with_domain=False)
    _rn = compute_final_score_v2(dict(_ng), with_domain=False)
    check('F5 政务源 final 因兜底提升（tier=1 且 final>=80）',
          _rg['tier'] == 1 and _rg['after_whitelist_final'] >= 80,
          f"tier={_rg['tier']} final={_rg['after_whitelist_final']}")
    check('F6 非政务源 final 不受影响（tier=4 且 final 低）',
          _rn['tier'] == 4 and _rn['after_whitelist_final'] < 80,
          f"tier={_rn['tier']} final={_rn['after_whitelist_final']}")
except Exception as _e:
    check('F5/F6 评分链可跑', False, f'{type(_e).__name__}: {_e}')

print(f'\n政务白名单误判修复守护: {_P} PASS / {_F} FAIL')
sys.exit(0 if _F == 0 else 1)
