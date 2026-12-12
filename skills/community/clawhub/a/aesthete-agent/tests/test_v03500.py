# -*- coding: utf-8 -*-
"""test_v03500 — 0.35.0 回归:断点戏剧推广(四配方容器查询版)。"""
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


def css_of(recipe):
    tokens = scaffold_kit.derive({"hexes": DP}, "夜松", "NP", "")
    html = layout_recipes.build_recipe(tokens, recipe)
    return re.search(r"<style>(.*?)</style>", html, re.S).group(1), html


class TestBreakpointDrama(unittest.TestCase):
    """0.35:BP/SWISS/MAG 与视口 media 双轨的容器查询断点(ED-SPLIT 0.33 已有)。"""

    def test_blueprint_container(self):
        css, _ = css_of("BLUEPRINT")
        self.assertIn("@container (max-width: 720px)", css)
        self.assertIn(".bento{grid-template-columns:1fr}", css)
        self.assertIn("0.35 断点戏剧", css)

    def test_swiss_container(self):
        css, _ = css_of("SWISS-POSTER")
        self.assertIn("@container (max-width: 720px)", css)
        self.assertIn("flex-direction:column-reverse", css)

    def test_mag_container(self):
        css, _ = css_of("EDITORIAL-MAG")
        self.assertIn("@container (max-width: 720px)", css)
        self.assertIn(".tri{grid-template-columns:1fr", css)

    def test_d4_container(self):
        css, _ = css_of("DARK-FOUR-ACT")
        self.assertIn("@container (max-width: 680px)", css)
        self.assertIn("container-type:inline-size", css)   # 四幕版容器底座

    def test_all_css_balanced(self):
        for recipe in ("BLUEPRINT", "SWISS-POSTER", "EDITORIAL-MAG", "DARK-FOUR-ACT"):
            css, _ = css_of(recipe)
            self.assertEqual(css.count("{"), css.count("}"), recipe)
            self.assertNotIn("{{", css, recipe)


if __name__ == "__main__":
    unittest.main()
