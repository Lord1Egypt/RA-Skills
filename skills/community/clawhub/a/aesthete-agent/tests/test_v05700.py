# -*- coding: utf-8 -*-
"""test_v05700 — 0.57 第四方向 REPORT:
report 页生成、data-direction=report、表格/条形图/tabular、lint+taste PASS;
showcase 含 report 入口与四种方向。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PF = os.path.join(ROOT, "scripts", "palette_forge.py")
LP = os.path.join(ROOT, "scripts", "lint_page.py")
TASTE = os.path.join(ROOT, "scripts", "taste_audit.py")
DEMO = os.path.join(ROOT, "docs", "demo")
TMP = tempfile.mkdtemp(prefix="t570_")


class TestReport(unittest.TestCase):
    def test_report_cli(self):
        out = os.path.join(TMP, "report.html")
        r = subprocess.run([sys.executable, PF, "direction", "--direction", "report",
                            "--palette", "F3E7D4,D7AF70,937D64,585B56,EA526F", "--out", out],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        s = open(out, encoding="utf-8").read()
        for tok in ('data-direction="report"', "tabular-nums", "bar-fill", "folio", "<table"):
            self.assertIn(tok, s)
        lr = subprocess.run([sys.executable, LP, out], capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        self.assertEqual(lr.returncode, 0, lr.stdout)
        tr = subprocess.run([sys.executable, TASTE, out], capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        self.assertIn("TASTE PASS", tr.stdout)

    def test_demo_and_showcase(self):
        self.assertTrue(os.path.exists(os.path.join(DEMO, "report-2026.html")))
        s = open(os.path.join(DEMO, "showcase.html"), encoding="utf-8").read()
        self.assertIn("report-2026.html", s)
        self.assertIn("四种方向", s)
        self.assertIn("4 directions", s)


if __name__ == "__main__":
    unittest.main()
