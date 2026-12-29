# -*- coding: utf-8 -*-
"""test_v07100 — 0.71 showcase 收录 12 世界:覆盖闸。"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)

from engine.worlds import WORLDS  # noqa: E402

SC = os.path.join(ROOT, "docs", "demo", "showcase.html")


class TestShowcaseCoverage(unittest.TestCase):
    def setUp(self):
        with open(SC, encoding="utf-8") as f:
            self.html = f.read()

    def test_every_world_linked_and_exists(self):
        block = self.html.split('id="worlds"', 1)[1].split('class="scenes"', 1)[0]
        for k in WORLDS:
            self.assertRegex(block, rf'href="[^"]*{k}[^"]*"', k)
            href = re.search(rf'href="([^"]*{k}[^"]*)"', block).group(1)
            self.assertTrue(os.path.exists(os.path.join(ROOT, "docs", "demo", href)), k)

    def test_palette_declares_every_world(self):
        meta = re.search(r'name="aesthete-palette" content="([^"]+)"', self.html).group(1).upper()
        for w in WORLDS.values():
            for r in ("bg", "ink", "accent"):
                c = w.palette[r].lstrip("#").upper()
                self.assertIn(c, meta, f"{w.key} {r}")

    def test_nav_and_engine_samples(self):
        self.assertIn('href="#worlds"', self.html)
        self.assertIn('href="concepts.html"', self.html)
        self.assertIn('href="engine-nocturne.html"', self.html)


if __name__ == "__main__":
    unittest.main()
