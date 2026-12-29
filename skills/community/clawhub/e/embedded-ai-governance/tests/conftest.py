# -*- coding: utf-8 -*-
"""测试公共夹具。

2026-12-01 补：tests/test_governance.py 里 7 个用例都用 `tmp` 参数（一个临时目录的
绝对路径字符串），但仓库里没有定义该夹具，pytest 报 "fixture 'tmp' not found"，
7 个用例全部 ERROR——从未真正执行过。这里补齐，行为是：每个用例一个独立临时目录，
用例结束后删除。
"""
import shutil
import tempfile

import pytest


@pytest.fixture
def tmp():
    d = tempfile.mkdtemp(prefix="aigov-")
    try:
        yield d
    finally:
        shutil.rmtree(d, ignore_errors=True)
