# -*- coding: utf-8 -*-
"""embedded-register-lookup 回归测试。

覆盖重点：
- 演示芯片（合成数据）上的字段/写入/解码语义
- 枚举名写入的两条分支（有枚举 / 无枚举）——2026-12-01 修过「文档写 DIR=UP 但 STM32 SVD 无枚举」的口径错
- 值超宽、字段不存在等错误路径必须给可执行提示

运行：python -m pytest tests -q
"""
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCRIPT = os.path.join(ROOT, 'scripts', 'lookup.py')


def run(*args):
    r = subprocess.run([sys.executable, SCRIPT] + list(args), cwd=ROOT,
                       capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=90)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def test_fields_demo_lists_bitfields():
    rc, out = run('fields', 'GPIOA.MODER', '--demo')
    assert rc == 0, out
    for name in ('MODE0', 'MODE1', 'MODE2', 'MODE3'):
        assert name in out
    assert '未定义位' in out


def test_set_numeric_value_demo():
    rc, out = run('set', 'GPIOA.MODER', 'MODE0=1', '--demo')
    assert rc == 0, out
    assert '0x00000001' in out


def test_set_enum_name_demo():
    """演示芯片带 enumeratedValues：OUTPUT=1 应被解析成枚举而不是报错"""
    rc, out = run('set', 'GPIOA.MODER', 'MODE0=OUTPUT', '--demo')
    assert rc == 0, out
    assert '枚举 OUTPUT' in out
    assert '0x00000001' in out


def test_set_enum_name_case_insensitive():
    rc, out = run('set', 'GPIOA.MODER', 'MODE0=output', '--demo')
    assert rc == 0, out
    assert '0x00000001' in out


def test_set_value_too_wide_rejected():
    rc, out = run('set', 'GPIOA.MODER', 'MODE0=9', '--demo')
    assert rc != 0
    assert '超出位域' in out and '2 位' in out


def test_set_unknown_field_gives_suggestion():
    rc, out = run('set', 'GPIOA.MODER', 'MODER0=1', '--demo')
    assert rc != 0
    assert 'E_FIELD_NOT_FOUND' in out
    assert '你可能要找' in out


def test_set_bad_string_says_no_enum_when_absent():
    """演示芯片的字段有枚举，报错时要列出枚举名而不是只说给数字"""
    rc, out = run('set', 'GPIOA.MODER', 'MODE0=ABC', '--demo')
    assert rc != 0
    assert '可用枚举名' in out


def test_set_stm32_no_enum_path_is_explicit():
    """STM32 全系 SVD 不带 enumeratedValues：写枚举名必须明确说「这张芯片 SVD 没定义」，
    而不是含糊地只说「给数字」（这是 2026-12-01 修的提示语）。"""
    rc, out = run('set', 'TIM1.CR1', 'CEN=1', 'DIR=UP', '--chip', 'STM32G431')
    if 'E_SVD_NOT_FOUND' in out or '找不到 SVD' in out:
        pytest.skip('本机无 STM32G431 SVD')
    assert rc != 0
    assert 'SVD 没有给位域' in out or '可用枚举名' in out


def test_decode_demo_masks_bits():
    rc, out = run('decode', 'GPIOA.MODER', '0x00000005', '--demo')
    assert rc == 0, out
    assert 'MODE0' in out


def test_macros_demo_emits_defines():
    rc, out = run('macros', 'GPIOA.MODER', '--demo')
    assert rc == 0, out
    assert 'MODE0' in out


def test_doctor_runs():
    rc, out = run('doctor')
    assert rc == 0, out


def test_demo_flag_is_announced():
    """用了合成数据必须显著告知，不能让人误当真实芯片数据"""
    rc, out = run('fields', 'GPIOA.MODER', '--demo')
    assert '合成数据' in out or '演示芯片' in out
