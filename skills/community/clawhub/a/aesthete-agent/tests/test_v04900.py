# -*- coding: utf-8 -*-
"""test_v04900 — 0.49 i18n/CJK:
中文半角标点 / RTL 缺 dir / rtl 物理方向属性。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
LP = os.path.join(ROOT, "scripts", "lint_page.py")
TMP = tempfile.mkdtemp(prefix="t490_")
BOARD = '<meta name="aesthete-palette" content="EFF6E0,E0E6D3,01161E,2E7D5B">'


def page(lang="zh-CN", direction="", css="", body="<p>你好,世界。</p>"):
    dirattr = (' dir="%s"' % direction) if direction else ""
    return ('<!doctype html><html lang="%s"%s><head>%s<style>body{background:#EFF6E0;'
            'color:#01161E}p{font-size:13px}%s</style></head><body><main><h1>t</h1>%s</main></body></html>'
            % (lang, dirattr, BOARD, css, body))


def lint(name, html):
    p = os.path.join(TMP, name)
    open(p, "w", encoding="utf-8").write(html)
    return subprocess.run([sys.executable, LP, p], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


class TestI18N(unittest.TestCase):
    def test_halfwidth_punct_p2(self):
        r = lint("i1.html", page(body="<p>你好,世界。</p>"))
        self.assertIn("半角标点", r.stdout)

    def test_fullwidth_punct_ok(self):
        r = lint("i2.html", page(body="<p>你好\uFF0c世界。</p>"))
        self.assertNotIn("半角标点", r.stdout)

    def test_rtl_lang_without_dir_p2(self):
        r = lint("i3.html", page(lang="ar", body="<p>مرحبا</p>"))
        self.assertIn("dir=rtl", r.stdout)

    def test_rtl_physical_props_p2(self):
        r = lint("i4.html", page(lang="ar", direction="rtl", css="p{margin-left:4px;text-align:left}",
                                 body="<p>مرحبا</p>"))
        self.assertIn("物理方向", r.stdout)

    def test_rtl_logical_props_ok(self):
        r = lint("i5.html", page(lang="ar", direction="rtl", css="p{margin-inline-start:4px;text-align:start}",
                                 body="<p>مرحبا</p>"))
        self.assertNotIn("物理方向", r.stdout)

    def test_clean_zh_ok(self):
        r = lint("i6.html", page(body="<p>你好\uFF0c世界。</p>"))
        self.assertNotIn("i18n 2026", r.stdout)


if __name__ == "__main__":
    unittest.main()
