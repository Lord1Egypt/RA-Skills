# -*- coding: utf-8 -*-
"""component-pitfalls 文档契约测试（纯知识型技能，没有可执行脚本，测的是内容底线）。

守的是几条硬规则：
- frontmatter 齐备、可被 YAML 解析
- 四个核心章节必须在（渠道分级 / 假芯片识别 / 验真法 / 缺货替代链）
- 不许留 TODO/占位；不许出现零宽字符（会破坏复制粘贴）
- 不许推荐具体店铺（技能自己声明的纪律：只给渠道类型不给店名）

运行：python -m pytest tests -q
"""
import os
import re

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKILL = os.path.join(ROOT, 'SKILL.md')


@pytest.fixture(scope='module')
def text():
    return open(SKILL, encoding='utf-8').read()


def test_frontmatter_parsable(text):
    assert text.startswith('---')
    end = text.find('\n---', 3)
    assert end > 0, 'frontmatter 未闭合'
    head = text[3:end]
    yaml = pytest.importorskip('yaml')
    d = yaml.safe_load(head)
    assert d.get('name') == 'component-pitfalls'
    assert d.get('description'), 'description 不能空'
    assert d.get('version'), '缺 version'


def test_core_sections_present(text):
    for sec in ('渠道分级', '假芯片', '验真', '替代'):
        assert sec in text, '缺核心章节关键词: %s' % sec


def test_no_todo_placeholders(text):
    bad = re.findall(r'\b(TODO|FIXME|XXX|待补|占位)\b', text)
    assert not bad, '存在占位标记: %s' % bad


def test_no_zero_width_chars(text):
    bad = [hex(ord(c)) for c in text if c in '\u200b\u200c\u200d\ufeff']
    assert not bad, '存在零宽字符（会破坏复制粘贴）: %s' % bad


def test_no_shop_recommendation(text):
    """技能自己立了「不推荐具体店铺」的规矩，正文不许出现平台店名式推荐"""
    forbidden = ['推荐淘宝店', '推荐店铺：', '这家店', '店铺链接']
    hits = [f for f in forbidden if f in text]
    assert not hits, '出现店铺推荐: %s' % hits


def test_has_boundary_section(text):
    """路由边界必须写在 description 里（AI 分诊靠它）"""
    head = text[:text.find('\n---', 3)]
    assert '不用于' in head, 'description 缺「不用于」边界，会导致与其它技能抢活'
