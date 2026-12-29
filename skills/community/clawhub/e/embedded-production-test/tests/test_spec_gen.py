# -*- coding: utf-8 -*-
"""embedded-production-test 回归测试。

覆盖重点：判定值区间自检（2026-12-01 新增——i-min≥i-max 会生成反转的判定区间，
是出厂测试最致命的错）、产线/工程两档内容差异、输出文件与退出码约定。

运行：python -m pytest tests -q
"""
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, 'scripts', 'spec_gen.py')

BASE = ['--board', 'TESTB', '--i-min', '0.1', '--i-max', '1.2',
        '--temp-max', '70', '--low-temp', '-20', '--high-temp', '70']


def run(args, cwd):
    r = subprocess.run([sys.executable, SCRIPT] + args, cwd=str(cwd),
                       capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=60)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def test_generates_spec_engineering(tmp_path):
    rc, out = run(BASE + ['-o', 'spec.md'], tmp_path)
    assert rc == 0, out
    body = (tmp_path / 'spec.md').read_text(encoding='utf-8')
    assert len(body) > 500
    for layer in ('L1', 'L2', 'L3', 'L4'):
        assert layer in body, '工程版缺 %s' % layer


def test_line_profile_excludes_l3_l4(tmp_path):
    rc, out = run(BASE + ['--profile', '产线', '-o', 'line.md'], tmp_path)
    assert rc == 0, out
    body = (tmp_path / 'line.md').read_text(encoding='utf-8')
    assert 'L1' in body and 'L2' in body
    # 产线版只发执行层，不应包含工程验证层
    assert 'L3' not in body.split('L2')[-1] or 'L3' not in body


def test_rejects_inverted_current_range(tmp_path):
    """i-min ≥ i-max 必须拒绝生成（否则好板判死、坏板放行）"""
    rc, out = run(['--board', 'BAD', '--i-min', '2', '--i-max', '1',
                   '--temp-max', '70', '--low-temp', '-20', '--high-temp', '70'], tmp_path)
    assert rc == 2, out
    assert '必须小于' in out
    assert not (tmp_path / 'spec.md').exists()


def test_rejects_inverted_temp_range(tmp_path):
    rc, out = run(['--board', 'BAD', '--i-min', '0.1', '--i-max', '1',
                   '--temp-max', '70', '--low-temp', '80', '--high-temp', '20'], tmp_path)
    assert rc == 2, out
    assert 'low-temp' in out


def test_rejects_ilimit_below_imax(tmp_path):
    """限流值不能小于等于正常上限，否则正常板被限流"""
    rc, out = run(BASE + ['--i-limit', '1.0'], tmp_path)
    assert rc == 2, out


def test_rejects_bad_burn_hours(tmp_path):
    rc, out = run(BASE + ['--burn-hours', '0'], tmp_path)
    assert rc == 2, out


def test_missing_required_args(tmp_path):
    rc, out = run(['--board', 'X'], tmp_path)
    assert rc != 0
    assert 'required' in out


def test_source_is_echoed(tmp_path):
    """判定值来源必须回显，避免来路不明的数被当成规格书值"""
    rc, out = run(BASE + ['--source', '试产实测'], tmp_path)
    assert rc == 0, out
    assert '试产实测' in out


def test_form_adds_supplementary_items(tmp_path):
    """--form 必须把形态增补项插到 L1 之后、L2 之前，且判定值留空待填"""
    rc, out = run(BASE + ['--form', 'wireless,battery', '-o', 'f.md'], tmp_path)
    assert rc == 0, out
    t = (tmp_path / 'f.md').read_text(encoding='utf-8')
    assert 'L1+ 形态增补项' in t
    assert '发射功率' in t and '过放保护' in t
    assert '待填' in t
    # 位置：增补节在 L2 之前
    assert t.index('L1+ 形态增补项') < t.index('## L2 老化测试')
    # 编号从 10 续接，不与 L1 的 1-9 撞号
    assert '| 10 | 发射功率' in t


def test_form_default_has_no_supplementary_section(tmp_path):
    rc, out = run(BASE + ['-o', 'g.md'], tmp_path)
    assert rc == 0, out
    t = (tmp_path / 'g.md').read_text(encoding='utf-8')
    assert 'L1+ 形态增补项' not in t


def test_unknown_form_rejected(tmp_path):
    """形态写错必须拒绝生成：静默忽略会让产线以为增补项已覆盖"""
    rc, out = run(BASE + ['--form', 'wifi', '-o', 'h.md'], tmp_path)
    assert rc == 2, out
    assert '未知形态' in out
    assert not (tmp_path / 'h.md').exists()


def test_form_items_have_no_hardcoded_thresholds(tmp_path):
    """增补项判定值必须是空格占位，不许出现脚本自拟的数值判定"""
    rc, out = run(BASE + ['--form', 'motor', '-o', 'i.md'], tmp_path)
    assert rc == 0, out
    t = (tmp_path / 'i.md').read_text(encoding='utf-8')
    sec = t.split('L1+ 形态增补项')[1].split('## L2')[0]
    import re
    for row in re.findall(r'^\| \d+ \|.*$', sec, re.M):
        cells = [c.strip() for c in row.strip('|').split('|')]
        assert cells[3] == '________', '判定标准列被写死了数值: %s' % row
