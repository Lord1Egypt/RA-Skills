# -*- coding: utf-8 -*-
"""test_v05600 — 0.56 材质细节:hairline 三档变量 + folio/caption;四页过 lint/taste。"""
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DEMO = os.path.join(ROOT, "docs", "demo")
LP = os.path.join(ROOT, "scripts", "lint_page.py")
TASTE = os.path.join(ROOT, "scripts", "taste_audit.py")
PAGES = ["editorial-2026.html", "gallery-2026.html", "product-2026.html", "showcase.html"]


class TestMaterial(unittest.TestCase):
    def test_line_tokens_and_furniture(self):
        for f in PAGES:
            s = open(os.path.join(DEMO, f), encoding="utf-8").read()
            for tok in ("--line-strong", "--line-soft", "--line-faint", "--line-dark"):
                self.assertIn(tok, s, f)
            self.assertIn('class="folio"', s, f)
            self.assertIn(".caption", s, f)

    def test_lint_and_taste(self):
        for f in PAGES:
            p = os.path.join(DEMO, f)
            r = subprocess.run([sys.executable, LP, p], capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            self.assertEqual(r.returncode, 0, f + r.stdout)
            t = subprocess.run([sys.executable, TASTE, p], capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            self.assertIn("TASTE PASS", t.stdout, f + t.stdout)


if __name__ == "__main__":
    unittest.main()
