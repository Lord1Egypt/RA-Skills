# -*- coding: utf-8 -*-
"""test_v04600 — 0.46 布局 2026:
100vh 无 dvh / 100vw 横向溢出 / absolute >12 / subgrid 无 @supports。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
LP = os.path.join(ROOT, "scripts", "lint_page.py")
TMP = tempfile.mkdtemp(prefix="t460_")
BOARD = '<meta name="aesthete-palette" content="EFF6E0,E0E6D3,01161E,2E7D5B">'
HEAD = ('<!doctype html><html lang="zh-CN"><head>%s<style>body{background:#EFF6E0;color:#01161E}'
        'p{font-size:13px}%s</style></head><body><main><h1>t</h1><p>x</p></main></body></html>')


def lint(name, css=""):
    p = os.path.join(TMP, name)
    open(p, "w", encoding="utf-8").write(HEAD % (BOARD, css))
    return subprocess.run([sys.executable, LP, p], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


class TestLayout2026(unittest.TestCase):
    def test_100vh_p2(self):
        r = lint("l1.html", "main{min-height:100vh}")
        self.assertIn("100dvh", r.stdout)

    def test_100vh_with_dvh_ok(self):
        r = lint("l2.html", "main{min-height:100vh;min-height:100dvh}")
        self.assertNotIn("100dvh", r.stdout)

    def test_100vw_p2(self):
        r = lint("l3.html", "main{width:100vw}")
        self.assertIn("100vw", r.stdout)

    def test_absolute_budget_p2(self):
        css = "".join(".a%d{position:absolute;left:%dpx}" % (i, i) for i in range(13))
        r = lint("l4.html", css)
        self.assertIn("absolute", r.stdout)

    def test_subgrid_without_supports_p2(self):
        r = lint("l5.html", ".g{grid-template-columns:subgrid}")
        self.assertIn("subgrid", r.stdout)

    def test_subgrid_with_supports_ok(self):
        r = lint("l6.html", "@supports (grid-template-columns:subgrid){.g{grid-template-columns:subgrid}}")
        self.assertNotIn("subgrid 未包", r.stdout)

    def test_clean_page_ok(self):
        r = lint("l7.html", "")
        self.assertNotIn("布局 2026", r.stdout)


if __name__ == "__main__":
    unittest.main()
