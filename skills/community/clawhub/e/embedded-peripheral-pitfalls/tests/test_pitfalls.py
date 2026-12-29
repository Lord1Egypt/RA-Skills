# -*- coding: utf-8 -*-
"""embedded-peripheral-pitfalls 回归测试。

断言知识库不变量：28 类 / 166 坑、每坑四要素齐全（症状+对策+检索词）、
检索可命中、检索不到要明说。

运行：python -m pytest tests -q
"""
import json
import os
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, 'assets', 'pitfalls.json')
SCRIPT = os.path.join(ROOT, 'scripts', 'pitfalls.py')

EXPECTED_CATEGORIES = 28
EXPECTED_PITFALLS = 166


@pytest.fixture(scope='module')
def db():
    with open(DATA, encoding='utf-8') as f:
        return json.load(f)


def run(*args):
    r = subprocess.run([sys.executable, SCRIPT] + list(args), cwd=ROOT,
                       capture_output=True, text=True, encoding='utf-8',
                       errors='replace', timeout=60)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def test_category_and_pitfall_count(db):
    cats = db['categories']
    assert len(cats) == EXPECTED_CATEGORIES, '实际 %d 类外设' % len(cats)
    n = sum(len(c.get('pitfalls') or []) for c in cats)
    assert n == EXPECTED_PITFALLS, '实际 %d 个坑位' % n


def test_every_pitfall_has_symptom_and_fix(db):
    """坑位必须同时给现象和对策，只给现象等于没给答案"""
    bad = []
    for c in db['categories']:
        for p in c.get('pitfalls') or []:
            if not p.get('symptom'):
                bad.append('%s: 缺 symptom' % p.get('id'))
            if not p.get('fix'):
                bad.append('%s: 缺 fix' % p.get('id'))
            if not p.get('keywords'):
                bad.append('%s: 缺 keywords（检索不到等于白写）' % p.get('id'))
    assert not bad, bad[:10]


def test_pitfall_ids_globally_unique(db):
    ids = [p['id'] for c in db['categories'] for p in c.get('pitfalls') or []]
    dup = set(i for i in ids if ids.count(i) > 1)
    assert not dup, '重复 id: %s' % dup


def test_category_ids_unique(db):
    ids = [c['id'] for c in db['categories']]
    assert len(ids) == len(set(ids))


def test_search_i2c_pullup_hits():
    rc, out = run('search', 'I2C 上拉')
    assert rc == 0, out
    assert len(out.strip()) > 30


def test_search_miss_is_explicit():
    rc, out = run('search', 'zzz不存在的配置zzz')
    assert rc != 0 or '未找到' in out or '没有' in out or 'E_NOT_FOUND' in out


def test_show_category_renders_all_pitfalls(db):
    rc, out = run('show', 'adc')
    assert rc == 0
    adc = next(c for c in db['categories'] if c['id'] == 'adc')
    assert len(out.strip().splitlines()) >= len(adc['pitfalls'])


def test_list_shows_all_categories(db):
    rc, out = run('list')
    assert rc == 0
    for c in db['categories']:
        assert c['id'] in out, 'list 输出缺类别 %s' % c['id']


def test_demo_selfcheck_passes():
    rc, out = run('demo')
    assert rc == 0, out
    assert '自检通过' in out
