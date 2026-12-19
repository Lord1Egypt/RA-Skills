# -*- coding: utf-8 -*-
"""test_v04500 — 0.45 色彩 2026:
light-dark/prefers-color-scheme 需 color-scheme;display-p3 需 @supports;
contrast-color() 仅增强;tokens 输出 color-scheme。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
LP = os.path.join(ROOT, "scripts", "lint_page.py")
PF = os.path.join(ROOT, "scripts", "palette_forge.py")
TMP = tempfile.mkdtemp(prefix="t450_")
BOARD = '<meta name="aesthete-palette" content="EFF6E0,E0E6D3,01161E,2E7D5B">'
HEAD = ('<!doctype html><html lang="zh-CN"><head>%s<style>body{background:#EFF6E0;color:#01161E}'
        'p{font-size:13px}%s</style></head><body><main><h1>t</h1><p>x</p></main></body></html>')


def lint(name, css=""):
    p = os.path.join(TMP, name)
    open(p, "w", encoding="utf-8").write(HEAD % (BOARD, css))
    return subprocess.run([sys.executable, LP, p], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def run_pf(*args):
    return subprocess.run([sys.executable, PF] + list(args), capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


class TestColor2026(unittest.TestCase):
    def test_light_dark_without_color_scheme_p2(self):
        r = lint("c1.html", "p{color:light-dark(#01161E,#EFF6E0)}")
        self.assertIn("color-scheme", r.stdout)

    def test_light_dark_with_color_scheme_ok(self):
        r = lint("c2.html", ":root{color-scheme:light dark}p{color:light-dark(#01161E,#EFF6E0)}")
        self.assertNotIn("色彩 2026", r.stdout)

    def test_p3_without_supports_p2(self):
        r = lint("c3.html", "p{background:color(display-p3 1 0.2 0.2)}")
        self.assertIn("display-p3", r.stdout)

    def test_p3_with_supports_ok(self):
        r = lint("c4.html", "@supports (color:color(display-p3 1 1 1)){p{background:color(display-p3 1 .2 .2)}}")
        self.assertNotIn("display-p3 未包", r.stdout)

    def test_contrast_color_p2(self):
        r = lint("c5.html", "p{color:contrast-color(#01161E)}")
        self.assertIn("contrast-color", r.stdout)

    def test_tokens_emit_color_scheme(self):
        out = os.path.join(TMP, "tok")
        r = run_pf("tokens", "--palette", "01161E,124559,598392,AEC3B0,EFF6E0", "--out", out)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        css = open(out + ".css", encoding="utf-8").read()
        self.assertIn("color-scheme: light dark", css)

    def test_clean_page_ok(self):
        r = lint("c7.html", "")
        self.assertNotIn("色彩 2026", r.stdout)


if __name__ == "__main__":
    unittest.main()
