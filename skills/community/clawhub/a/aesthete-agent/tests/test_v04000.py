# -*- coding: utf-8 -*-
"""test_v04000 — 0.40 动效纪律闸(lint_page):
缺 reduced-motion 退场 P1;时长 >600ms P2;transition:all P2;
无退场的 infinite P1;view-transition-name 重名 P1;干净页零噪音。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
LP = os.path.join(ROOT, "scripts", "lint_page.py")
TMP = tempfile.mkdtemp(prefix="t400_")
BOARD = '<meta name="aesthete-palette" content="EFF6E0,E0E6D3,01161E,2E7D5B">'
DOC = ('<!doctype html><html lang="zh-CN"><head>%s<style>body{background:#EFF6E0;color:#01161E}'
       'p{font-size:13px}%%s</style></head><body><main><h1>t</h1><p>x</p></main></body></html>' % BOARD)
GUARD = "@media (prefers-reduced-motion:reduce){*{animation:none;transition:none}}"


def lint(name, css):
    p = os.path.join(TMP, name)
    open(p, "w", encoding="utf-8").write(DOC % css)
    return subprocess.run([sys.executable, LP, p], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


class TestMotionGate(unittest.TestCase):
    def test_missing_reduced_motion_p1(self):
        r = lint("m1.html", "p{transition:color 200ms}")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("动效", r.stdout)
        self.assertIn("prefers-reduced-motion", r.stdout)

    def test_guard_passes(self):
        r = lint("m2.html", "p{transition:color 200ms}" + GUARD)
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertNotIn("动效", r.stdout)

    def test_long_duration_p2(self):
        r = lint("m3.html", "p{transition:color 900ms}" + GUARD)
        self.assertIn("600ms", r.stdout)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_transition_all_p2(self):
        r = lint("m4.html", "p{transition:all 200ms}" + GUARD)
        self.assertIn("transition:all", r.stdout)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_infinite_without_guard_p1(self):
        r = lint("m5.html", "p{animation:spin 1.8s linear infinite}"
                            "@keyframes spin{to{transform:rotate(360deg)}}")
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("无限循环", r.stdout)

    def test_duplicate_view_transition_p1(self):
        r = lint("m6.html", ".a{view-transition-name:card}.b{view-transition-name:card}" + GUARD)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("view-transition-name", r.stdout)

    def test_clean_page_no_motion_noise(self):
        r = lint("m7.html", "")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertNotIn("动效", r.stdout)

    def test_motion_tokens_emitted(self):
        out = os.path.join(TMP, "tok")
        pf = os.path.join(ROOT, "scripts", "palette_forge.py")
        r = subprocess.run([sys.executable, pf, "tokens", "--palette",
                            "01161E,124559,598392,AEC3B0,EFF6E0", "--out", out],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        css = open(out + ".css", encoding="utf-8").read()
        self.assertIn("--dur-2:300ms", css)
        self.assertIn("--ease-in-out:", css)
        self.assertIn("--ease-enter:", css)


if __name__ == "__main__":
    unittest.main()
