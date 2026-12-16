# -*- coding: utf-8 -*-
"""test_v04400 — 0.44 排印 2026 闸:
word-break:break-all / zh 页缺 CJK 栈 / 正文负字距(P1)/ @font-face 缺 metric override。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
LP = os.path.join(ROOT, "scripts", "lint_page.py")
TMP = tempfile.mkdtemp(prefix="t440_")
BOARD = '<meta name="aesthete-palette" content="EFF6E0,E0E6D3,01161E,2E7D5B">'
HEAD = ('<!doctype html><html lang="zh-CN"><head>%s<style>body{background:#EFF6E0;color:#01161E}'
        'p{font-size:13px}%s</style></head><body><main><h1>t</h1><p>x</p></main></body></html>')


def lint(name, css=""):
    p = os.path.join(TMP, name)
    open(p, "w", encoding="utf-8").write(HEAD % (BOARD, css))
    return subprocess.run([sys.executable, LP, p], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


class TestType2026(unittest.TestCase):
    def test_break_all_p2(self):
        r = lint("t1.html", "p{word-break:break-all}")
        self.assertIn("break-all", r.stdout)

    def test_zh_missing_cjk_stack_p2(self):
        r = lint("t2.html", "p{font-family:Arial,Helvetica,sans-serif}")
        self.assertIn("CJK 回退", r.stdout)

    def test_zh_with_cjk_stack_ok(self):
        r = lint("t3.html", 'p{font-family:"PingFang SC","Microsoft YaHei",sans-serif}')
        self.assertNotIn("CJK 回退", r.stdout)

    def test_body_negative_tracking_p1(self):
        r = lint("t4.html", "body{letter-spacing:-0.01em}")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("负字距", r.stdout)

    def test_display_negative_tracking_ok(self):
        r = lint("t5.html", "h1{letter-spacing:-0.011em}")
        self.assertNotIn("负字距", r.stdout)

    def test_font_face_without_metrics_p2(self):
        r = lint("t6.html", '@font-face{font-family:"Brand";src:url(x.woff2)}')
        self.assertIn("metric override", r.stdout)

    def test_font_face_with_metrics_ok(self):
        r = lint("t7.html", '@font-face{font-family:"Brand";src:url(x.woff2);size-adjust:92%;ascent-override:90%}')
        self.assertNotIn("metric override", r.stdout)

    def test_clean_page_ok(self):
        r = lint("t8.html", "")
        self.assertNotIn("排印 2026", r.stdout)


if __name__ == "__main__":
    unittest.main()
