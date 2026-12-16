# -*- coding: utf-8 -*-
"""test_v04200 — 0.42 无障碍 2.2 静态闸:
img alt / focus 可见 / 认证 autocomplete / 粘贴 / OTP / 目标尺寸 / 粘性头遮挡。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
LP = os.path.join(ROOT, "scripts", "lint_page.py")
TMP = tempfile.mkdtemp(prefix="t420_")
BOARD = '<meta name="aesthete-palette" content="EFF6E0,E0E6D3,01161E,2E7D5B">'
HEAD = ('<!doctype html><html lang="zh-CN"><head>%s<style>body{background:#EFF6E0;color:#01161E}'
        'p{font-size:13px}%s</style></head><body><main><h1>t</h1>%%s</main></body></html>')


def lint(name, css="", body="<p>x</p>"):
    p = os.path.join(TMP, name)
    open(p, "w", encoding="utf-8").write((HEAD % (BOARD, css)) % body)
    return subprocess.run([sys.executable, LP, p], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


class TestA11y22(unittest.TestCase):
    def test_img_without_alt_p1(self):
        r = lint("a1.html", body='<img src="x.png"><p>x</p>')
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("缺 alt", r.stdout)

    def test_img_alt_empty_ok(self):
        r = lint("a2.html", body='<img src="x.png" alt=""><p>x</p>')
        self.assertNotIn("缺 alt", r.stdout)

    def test_focus_outline_none_p1(self):
        r = lint("a3.html", "a:focus{outline:none}")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("焦点可见", r.stdout)

    def test_focus_visible_ok(self):
        r = lint("a4.html", "a:focus-visible{outline:3px solid #2E7D5B}")
        self.assertNotIn("焦点可见", r.stdout)

    def test_password_autocomplete_off_p2(self):
        r = lint("a5.html", body='<input type="password" autocomplete="off"><p>x</p>')
        self.assertIn("密码框", r.stdout)

    def test_paste_blocked_p1(self):
        r = lint("a6.html", body='<input type="text" onpaste="return false"><p>x</p>')
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("禁用粘贴", r.stdout)

    def test_otp_hint_p2(self):
        r = lint("a7.html", body='<input inputmode="numeric" maxlength="6"><p>x</p>')
        self.assertIn("one-time-code", r.stdout)

    def test_small_target_p2(self):
        r = lint("a8.html", "a{width:20px;height:20px}")
        self.assertIn("<24px", r.stdout)

    def test_sticky_without_scroll_padding_p2(self):
        r = lint("a9.html", "header{position:sticky;top:0}")
        self.assertIn("scroll-padding-top", r.stdout)

    def test_clean_page_ok(self):
        r = lint("a10.html", "a:focus-visible{outline:3px solid #2E7D5B}", "<p>x</p>")
        self.assertNotIn("无障碍 2.2", r.stdout)


if __name__ == "__main__":
    unittest.main()
