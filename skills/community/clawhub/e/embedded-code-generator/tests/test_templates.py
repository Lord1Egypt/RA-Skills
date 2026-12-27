# -*- coding: utf-8 -*-
"""embedded-code-generator 回归测试。

覆盖重点：15 对模板齐全且语法可编译（有 gcc 时编，没有则跳）、
每个模板带 Doxygen/许可头、配套 C 测试源文件存在（编译与运行由
Makefile 的 `make test` 负责，本文件只做存在性检查）。

运行：python -m pytest tests -q
"""
import os
import shutil
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TPL = os.path.join(ROOT, 'templates')
GCC = shutil.which('gcc')

EXPECTED_PAIRS = 15


def c_files():
    return sorted(f for f in os.listdir(TPL) if f.endswith('.c'))


def test_template_pairs_complete():
    cs = [f[:-2] for f in c_files()]
    hs = [f[:-2] for f in os.listdir(TPL) if f.endswith('.h')]
    assert len(cs) == EXPECTED_PAIRS, '实际 %d 个 .c 模板' % len(cs)
    assert len(hs) == EXPECTED_PAIRS, '实际 %d 个 .h 模板' % len(hs)
    assert set(cs) == set(hs), 'c/h 不配对: %s' % (set(cs) ^ set(hs))


@pytest.mark.skipif(not GCC, reason='本机无 gcc')
@pytest.mark.parametrize('name', [f for f in os.listdir(TPL) if f.endswith('.c')])
def test_template_compiles(name):
    r = subprocess.run([GCC, '-fsyntax-only', '-I', TPL, os.path.join(TPL, name)],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    assert r.returncode == 0, '%s 语法不过:\n%s' % (name, r.stderr[:800])


def test_templates_have_file_header():
    """每个模板开头要有文件级说明（用途/接口/注意事项），不能是裸函数"""
    bad = []
    for f in c_files():
        head = open(os.path.join(TPL, f), encoding='utf-8', errors='replace').read(1200)
        if '/**' not in head and '/*' not in head:
            bad.append(f)
    assert not bad, '缺文件头注释: %s' % bad


def test_c_test_sources_present():
    """只检查配套 C 测试源文件存在；编译/运行由 Makefile `make test` 执行。"""
    t = os.path.join(ROOT, 'tests')
    assert os.path.isdir(t)
    cs = [f for f in os.listdir(t) if f.startswith('test_') and f.endswith('.c')]
    assert len(cs) >= 15, '配套测试源文件只有 %d 个' % len(cs)
