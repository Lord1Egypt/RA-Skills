# -*- coding: utf-8 -*-
"""test_v03400 — 0.34.0 回归:范例异母题再生(五配方母题各成一族)。"""
import io
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import layout_recipes  # noqa: E402
import scaffold_kit  # noqa: E402

DP = ["01161E", "124559", "598392", "AEC3B0", "EFF6E0"]


def build(recipe):
    tokens = scaffold_kit.derive({"hexes": DP}, "夜松", "NP", "")
    return layout_recipes.build_recipe(tokens, recipe)


class TestMotifFamilies(unittest.TestCase):
    """0.34:五配方母题异族——rings(木作)/grid(工程)/ghost-num(海报)/
    dots(刊物)/seal 环组(暗幕);MAG 不再复用年轮环(防同母题趋同)。"""

    def test_mag_uses_dots_not_rings(self):
        html = build("EDITORIAL-MAG")
        self.assertIn("motif-dots", html)
        self.assertNotIn("motif-rings", html, "MAG 不得再出现年轮环(0.34 异母题)")

    def test_es_keeps_rings(self):
        html = build("EDIT-SPLIT")
        self.assertIn("motif-rings", html)
        self.assertNotIn("motif-dots", html)

    def test_dots_svg_shape(self):
        tokens = scaffold_kit.derive({"hexes": DP}, "夜松", "NP", "")
        svg = layout_recipes._dots_svg(tokens, 200)
        self.assertIn("class='motif-dots'", svg)
        self.assertEqual(svg.count("<circle"), 81, "9x9 点阵")
        self.assertIn("#" + tokens["ACCENT"], svg)   # 中心 3x3 accent 强调

    def test_placeholder_motif_param(self):
        tokens = scaffold_kit.derive({"hexes": DP}, "夜松", "NP", "")
        d = layout_recipes._placeholder(tokens, "样张", motif="dots")
        r = layout_recipes._placeholder(tokens, "样张", motif="rings")
        self.assertIn("motif-dots", d)
        self.assertIn("motif-rings", r)

    def test_swiss_and_bp_and_d4_motifs(self):
        sw = build("SWISS-POSTER")
        self.assertIn("ghost-num", sw)               # 描边巨字族
        bp = build("BLUEPRINT")
        self.assertIn("background-image:url", bp)    # 工程网格族
        d4 = build("DARK-FOUR-ACT")
        self.assertIn("hero-rings", d4)              # 印章环组族


if __name__ == "__main__":
    unittest.main()
