#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_osint_thresholds_p12.py — P1#2 OSINT 阈值外置守护（mod-v2.1.1）

验证 references/osint-thresholds.json 外置：
  A 默认态逐点等价现状（3 常量 + 别名表 + 高误报表）
  B 覆盖生效（临时 JSON 改值 → _apply 后模块全局更新）
  C 缺失/损坏回退硬编码默认（零回归）
  D 分区字段（cn/in/global）就位
"""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'core'))

import identity_aggregator as ia  # noqa: E402

_P = _F = 0


def check(name, cond, extra=''):
    global _P, _F
    if cond:
        _P += 1
        print(f'  PASS {name} {extra}')
    else:
        _F += 1
        print(f'  FAIL {name} {extra}')


print('=== A 默认态逐点等价现状 ===')
check('A1 cross_source_boost=0.10', ia.CROSS_SOURCE_BOOST == 0.10, f'={ia.CROSS_SOURCE_BOOST}')
check('A2 single_source_weak_rank=5_000_000', ia.SINGLE_SOURCE_WEAK_RANK == 5_000_000, f'={ia.SINGLE_SOURCE_WEAK_RANK}')
check('A3 single_source_weak_conf=0.55', ia.SINGLE_SOURCE_WEAK_CONF == 0.55, f'={ia.SINGLE_SOURCE_WEAK_CONF}')
check('A4 别名 github→GitHub', ia._norm_platform('GitHub') == 'GitHub' and ia._norm_platform('github') == 'GitHub')
check('A5 别名 x/twitter→X', ia._norm_platform('twitter') == 'X' and ia._norm_platform('x') == 'X')
check('A6 高误报含 droners', 'droners' in ia._HIGH_FALSE_POSITIVE_PLATFORMS)

print('=== B 覆盖生效 ===')
_tmp = Path(tempfile.mktemp(suffix='.json'))
_tmp.write_text(json.dumps({
    'cross_source_boost': 0.25,
    'single_source_weak_rank': 1234,
    'single_source_weak_conf': 0.40,
    'platform_alias': {'mysite': 'MySite'},
    'high_false_positive': ['fakeplat'],
}), encoding='utf-8')
_saved = (ia.CROSS_SOURCE_BOOST, ia.SINGLE_SOURCE_WEAK_RANK, ia.SINGLE_SOURCE_WEAK_CONF)
ok = ia._apply_osint_thresholds(path=_tmp)
check('B1 _apply 返回 True', ok)
check('B2 boost 覆盖=0.25', ia.CROSS_SOURCE_BOOST == 0.25, f'={ia.CROSS_SOURCE_BOOST}')
check('B3 rank 覆盖=1234', ia.SINGLE_SOURCE_WEAK_RANK == 1234, f'={ia.SINGLE_SOURCE_WEAK_RANK}')
check('B4 conf 覆盖=0.40', ia.SINGLE_SOURCE_WEAK_CONF == 0.40, f'={ia.SINGLE_SOURCE_WEAK_CONF}')
check('B5 别名合并（新增 mysite + 保留 github）',
      ia._norm_platform('mysite') == 'MySite' and ia._norm_platform('github') == 'GitHub')
check('B6 高误报替换为 fakeplat', ia._HIGH_FALSE_POSITIVE_PLATFORMS == {'fakeplat'})

print('=== C 缺失/损坏回退（值不变） ===')
# 恢复默认后测缺失回退
ia._apply_osint_thresholds()  # 重读默认
_pre = ia.CROSS_SOURCE_BOOST
ok2 = ia._apply_osint_thresholds(path=Path('/nonexistent/nope.json'))
check('C1 缺失文件返回 False', ok2 is False)
check('C2 缺失后值不变', ia.CROSS_SOURCE_BOOST == _pre, f'={ia.CROSS_SOURCE_BOOST}')
_bad = Path(tempfile.mktemp(suffix='.json'))
_bad.write_text('{not valid json', encoding='utf-8')
ok3 = ia._apply_osint_thresholds(path=_bad)
check('C3 损坏 JSON 返回 False', ok3 is False)

print('=== D 分区字段就位 ===')
_cfg = json.loads((ROOT / 'references' / 'osint-thresholds.json').read_text(encoding='utf-8'))
check('D1 partition 含 cn/in/global',
      all(k in _cfg.get('partition', {}) for k in ('cn', 'in', 'global')))
check('D2 calibration_status 标注 default',
      _cfg.get('_meta', {}).get('calibration_status') == 'default (未真实样本标定)')

# 清理临时文件
for f in (_tmp, _bad):
    try:
        os.unlink(f)
    except OSError:
        pass

print(f'\nP1#2 OSINT 阈值外置守护: {_P} PASS / {_F} FAIL')
sys.exit(0 if _F == 0 else 1)
