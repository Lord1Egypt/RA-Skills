# -*- coding: utf-8 -*-
"""test_v04700 — 0.47 性能 2026:
font-display / @import / 头部样式与脚本阻塞 / img loading+尺寸 / content-visibility。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
LP = os.path.join(ROOT, "scripts", "lint_page.py")
TMP = tempfile.mkdtemp(prefix="t470_")
BOARD = '<meta name="aesthete-palette" content="EFF6E0,E0E6D3,01161E,2E7D5B">'


def lint_html(name, head_extra="", css="", body="<p>x</p>"):
    html = ('<!doctype html><html lang="zh-CN"><head>' + BOARD + head_extra +
            '<style>body{background:#EFF6E0;color:#01161E}p{font-size:13px}' + css +
            '</style></head><body><main><h1>t</h1>' + body + '</main></body></html>')
    p = os.path.join(TMP, name)
    open(p, "w", encoding="utf-8").write(html)
    return subprocess.run([sys.executable, LP, p], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


class TestPerf2026(unittest.TestCase):
    def test_font_face_without_display_p2(self):
        r = lint_html("p1.html", css='@font-face{font-family:"B";src:url(x.woff2)}')
        self.assertIn("font-display", r.stdout)

    def test_font_face_with_swap_ok(self):
        r = lint_html("p2.html", css='@font-face{font-family:"B";src:url(x.woff2);font-display:swap;size-adjust:92%}')
        self.assertNotIn("font-display", r.stdout)

    def test_import_p2(self):
        r = lint_html("p3.html", css='@import url("a.css");')
        self.assertIn("@import", r.stdout)

    def test_many_stylesheets_p2(self):
        links = "".join('<link rel="stylesheet" href="s%d.css">' % i for i in range(4))
        r = lint_html("p4.html", head_extra=links)
        self.assertIn("外链样式", r.stdout)

    def test_blocking_head_script_p2(self):
        r = lint_html("p5.html", head_extra='<script src="a.js"></script>')
        self.assertIn("defer", r.stdout)

    def test_defer_script_ok(self):
        r = lint_html("p6.html", head_extra='<script src="a.js" defer></script>')
        self.assertNotIn("阻塞解析", r.stdout)

    def test_images_without_lazy_p2(self):
        body = "".join('<img src="i%d.png" width="10" height="10">' % i for i in range(4))
        r = lint_html("p7.html", body=body)
        self.assertIn("loading=lazy", r.stdout)

    def test_image_missing_dimensions_p2(self):
        r = lint_html("p8.html", body='<img src="i.png" alt="">')
        self.assertIn("width/height", r.stdout)

    def test_content_visibility_without_intrinsic_p2(self):
        r = lint_html("p9.html", css=".s{content-visibility:auto}")
        self.assertIn("contain-intrinsic-size", r.stdout)

    def test_clean_page_ok(self):
        r = lint_html("p10.html")
        self.assertNotIn("性能 2026", r.stdout)


if __name__ == "__main__":
    unittest.main()
