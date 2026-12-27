# -*- coding: utf-8 -*-
"""test_v05300 — 0.53 Showcase 2.0:
新 showcase 首页链接三方向 + 十幕;旧十幕页迁移并回链;lint 0 P0/P1。"""
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
LP = os.path.join(ROOT, "scripts", "lint_page.py")
DEMO = os.path.join(ROOT, "docs", "demo")


class TestShowcase2(unittest.TestCase):
    def test_files_exist(self):
        for f in ("showcase.html", "scenes.html", "editorial-2026.html",
                  "gallery-2026.html", "product-2026.html"):
            self.assertTrue(os.path.exists(os.path.join(DEMO, f)), f)

    def test_showcase_links(self):
        html = open(os.path.join(DEMO, "showcase.html"), encoding="utf-8").read()
        for h in ("editorial-2026.html", "gallery-2026.html", "product-2026.html", "scenes.html"):
            self.assertIn(h, html)
        self.assertIn("--measure:34em", html)
        self.assertNotIn("box-shadow", html)
        self.assertNotIn("linear-gradient", html)

    def test_scenes_backlink(self):
        html = open(os.path.join(DEMO, "scenes.html"), encoding="utf-8").read()
        self.assertIn("showcase.html", html)

    def test_showcase_lint(self):
        r = subprocess.run([sys.executable, LP, os.path.join(DEMO, "showcase.html")],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(r.returncode, 0, r.stdout)


if __name__ == "__main__":
    unittest.main()
