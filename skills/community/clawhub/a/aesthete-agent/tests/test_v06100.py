# -*- coding: utf-8 -*-
"""test_v06100 — 0.61 移动端节奏:
44px 触控目标、finding/work 行式重排、规格表换行、图表双版本、showcase 触控。"""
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
TMP = tempfile.mkdtemp(prefix="t610_")
HEX = "F3E7D4,D7AF70,937D64,585B56,EA526F"


def build(direction, out):
    return subprocess.run([sys.executable, PF, "direction", "--direction", direction,
                           "--palette", HEX, "--out", out],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


class TestMobile(unittest.TestCase):
    def test_mobile_css_four_directions(self):
        for d in ("editorial", "gallery", "product", "report"):
            out = os.path.join(TMP, f"{d}.html")
            r = build(d, out)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            s = open(out, encoding="utf-8").read()
            for tok in ("@media (max-width:600px)", "min-height:44px",
                        ".finding{grid-template-columns:auto 1fr auto",
                        ".work{grid-template-columns:auto 1fr auto",
                        ".spec table{table-layout:fixed",
                        ".viz-d{display:none!important}",
                        ".viz-m{display:block}"):
                self.assertIn(tok, s, f"{d}: {tok}")

    def test_report_mobile_chart(self):
        s = open(os.path.join(DEMO, "report-2026.html"), encoding="utf-8").read()
        self.assertIn("rpt-trend-m", s)
        self.assertIn('class="viz-m"', s)
        self.assertIn('class="viz-d"', s)

    def test_dataviz_mobile_charts(self):
        s = open(os.path.join(DEMO, "dataviz-2026.html"), encoding="utf-8").read()
        for tok in ("dv-line-m", "dv-area-m", 'class="viz-m"'):
            self.assertIn(tok, s)

    def test_showcase_touch_targets(self):
        s = open(os.path.join(DEMO, "showcase.html"), encoding="utf-8").read()
        self.assertIn("@media (max-width:600px)", s)
        self.assertIn("min-height:44px", s)

    def test_mobile_pages_gate(self):
        for f in ("report-2026.html", "dataviz-2026.html", "product-2026.html",
                  "editorial-2026.html", "showcase.html"):
            p = os.path.join(DEMO, f)
            lr = subprocess.run([sys.executable, LP, p], capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
            self.assertEqual(lr.returncode, 0, lr.stdout)
            self.assertIn("P0=0 P1=0", lr.stdout, f)
            tr = subprocess.run([sys.executable, TASTE, p], capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
            self.assertIn("TASTE PASS", tr.stdout, f)


if __name__ == "__main__":
    unittest.main()
