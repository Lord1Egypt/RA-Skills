# -*- coding: utf-8 -*-
"""test_v04100 — 0.41 Baseline 平台闸:
anchor/scroll-driven 未包 @supports = P1;calc-size/类型化 attr/masonry/base-select = P2;
包了 @supports 或安全用法不误报。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
LP = os.path.join(ROOT, "scripts", "lint_page.py")
TMP = tempfile.mkdtemp(prefix="t410_")
BOARD = '<meta name="aesthete-palette" content="EFF6E0,E0E6D3,01161E,2E7D5B">'
DOC = ('<!doctype html><html lang="zh-CN"><head>%s<style>body{background:#EFF6E0;color:#01161E}'
       'p{font-size:13px}%%s</style></head><body><main><h1>t</h1><p>x</p></main></body></html>' % BOARD)
GUARD = "@media (prefers-reduced-motion:reduce){*{animation:none;transition:none}}"


def lint(name, css):
    p = os.path.join(TMP, name)
    open(p, "w", encoding="utf-8").write(DOC % css)
    return subprocess.run([sys.executable, LP, p], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


class TestPlatformGate(unittest.TestCase):
    def test_anchor_without_supports_p1(self):
        r = lint("p1.html", "p{position-anchor:--x}")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("平台", r.stdout)
        self.assertIn("anchor", r.stdout)

    def test_anchor_with_supports_ok(self):
        r = lint("p2.html", "@supports (position-anchor:--x){p{position-anchor:--x}}")
        self.assertNotIn("平台", r.stdout)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_scroll_timeline_without_supports_p1(self):
        r = lint("p3.html", "p{animation-timeline:scroll()}" + GUARD)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("animation-timeline", r.stdout)

    def test_calc_size_p2(self):
        r = lint("p4.html", "p{height:calc-size(auto, size)}")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("calc-size", r.stdout)

    def test_masonry_p2(self):
        r = lint("p5.html", "p{grid-template-rows:masonry}")
        self.assertIn("masonry", r.stdout)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_grid_lanes_ok(self):
        r = lint("p6.html", "p{grid-template-rows:grid-lanes}")
        self.assertNotIn("masonry", r.stdout)

    def test_base_select_p2(self):
        r = lint("p7.html", "select{appearance:base-select}")
        self.assertIn("base-select", r.stdout)

    def test_typed_attr_p2(self):
        r = lint("p8.html", "p{width:attr(data-w type(<length>))}")
        self.assertIn("attr()", r.stdout)

    def test_plain_content_attr_ok(self):
        r = lint("p9.html", "p::before{content:attr(data-label)}")
        self.assertNotIn("平台", r.stdout)


if __name__ == "__main__":
    unittest.main()
