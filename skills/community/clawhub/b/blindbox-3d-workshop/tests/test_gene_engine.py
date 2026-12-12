# -*- coding: utf-8 -*-
"""基因引擎单元测试：不依赖任何模型，纯逻辑验证。"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from forge.gene_engine import (  # noqa: E402
    RARITY_TABLE, THEMES, draw_genes, generation_params, roll_rarity)
from forge.dna import generate_dna  # noqa: E402

import random  # noqa: E402


def test_theme_pool_integrity():
    """每个主题基因池四个维度都非空，且包含所有必需字段。"""
    for key, pool in THEMES.items():
        for dim in ("subject", "colors", "accessories", "materials", "styles", "names"):
            assert len(pool[dim]) >= 3, f"{key}.{dim} 基因池过小"
        assert pool["label"]


def test_rarity_probabilities_sum():
    total = sum(v["weight"] for v in RARITY_TABLE.values())
    assert total == 100


def test_draw_genes_reproducible():
    """同一种子抽取结果必须可复现（盲盒的"售后补货"能力）。"""
    a = draw_genes("cyberpunk", seed=42)
    b = draw_genes("cyberpunk", seed=42)
    assert a.prompt == b.prompt
    assert a.rarity == b.rarity


def test_draw_genes_all_themes():
    for theme in THEMES:
        genes = draw_genes(theme, seed=1, rarity="SSR")
        assert genes.prompt.startswith(genes.style)
        assert "3D 盲盒手办" in genes.prompt


def test_custom_theme():
    genes = draw_genes("custom:机械恐龙", seed=7)
    assert genes.theme_label == "自定义·机械恐龙"
    assert "机械恐龙" in genes.prompt


def test_rarity_escalates_prompt_detail():
    n = draw_genes("pet", seed=3, rarity="N").prompt
    ur = draw_genes("pet", seed=3, rarity="UR").prompt
    assert len(ur) > len(n)
    assert "传说级" in ur and "传说级" not in n


def test_generation_params_mapping():
    p_n = generation_params("N")
    p_ur = generation_params("UR")
    assert p_ur["steps"] > p_n["steps"]
    assert p_ur["octree_resolution"] > p_n["octree_resolution"]
    assert p_ur["texture"] and not p_n["texture"]


def test_roll_rarity_distribution():
    rng = random.Random(0)
    counts = {r: 0 for r in RARITY_TABLE}
    n = 5000
    for _ in range(n):
        counts[roll_rarity(rng)] += 1
    # N 应显著多于 UR（42% vs 2%）
    assert counts["N"] > counts["UR"] * 5
    assert sum(counts.values()) == n


def test_unknown_theme_raises():
    try:
        draw_genes("nonexistent")
        assert False, "should raise"
    except ValueError:
        pass


def test_dna_generation():
    genes = draw_genes("space", seed=99, rarity="SSR")
    character = generate_dna(genes)
    assert character["name"]
    assert character["rarity"] == "SSR"
    assert character["voice"] == RARITY_TABLE["SSR"]["voice"]
    assert character["name"] in character["intro"]
    assert len(character["intro"]) >= 20
    # 同种子可复现
    assert generate_dna(genes)["name"] == character["name"]
