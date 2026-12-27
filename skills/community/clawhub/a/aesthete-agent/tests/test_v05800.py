# -*- coding: utf-8 -*-
"""test_v05800 — 0.58 数据可视化语法:
SVG 折线/面积/迷你线;颜色归一化、直接标注、无障碍;语法样张 lint+taste;
报告页已接入 line 图。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import dataviz as dv  # noqa: E402

DEMO = os.path.join(ROOT, "docs", "demo")
LP = os.path.join(ROOT, "scripts", "lint_page.py")
TASTE = os.path.join(ROOT, "scripts", "taste_audit.py")
TMP = tempfile.mkdtemp(prefix="t580_")


class TestDataviz(unittest.TestCase):
    def test_line_chart(self):
        s = dv.line_chart([61, 74, 82], ["2024", "2025", "2026"],
                          ink="1F1B16", muted="6D675C", accent="A42744",
                          unit="%", title="首轮过闸率")
        for tok in ('role="img"', 'aria-labelledby="lv-t lv-d"', "<title", "<desc",
                    'stroke="#1F1B16"', 'fill="#A42744"', "82%", "2024", "2026"):
            self.assertIn(tok, s)
        self.assertIn('<path d="M', s)

    def test_nice_scale(self):
        lo, hi, ticks = dv.nice_scale(61, 82)
        self.assertEqual((lo, hi), (60, 90))
        self.assertEqual(ticks, [60, 70, 80, 90])

    def test_area_and_spark(self):
        a = dv.area_chart([24, 48, 72], ["2021", "2022", "2023"],
                          ink="1F1B16", accent="A42744")
        self.assertIn('fill-opacity=".07"', a)
        self.assertIn("2021", a)
        sp = dv.sparkline([9.8, 7.1, 5.2], ink="1F1B16", accent="A42744",
                          title="强调面积")
        self.assertIn("<circle", sp)
        self.assertIn('stroke="#1F1B16"', sp)
        self.assertNotIn("2024", sp)

    def test_demo_gates(self):
        out = os.path.join(TMP, "dataviz.html")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "dataviz.py"),
                            "--out", out], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        s = open(out, encoding="utf-8").read()
        for tok in ('data-direction="dataviz"', 'data-viz="line"',
                    'data-viz="area"', 'class="multiples"', "数据表"):
            self.assertIn(tok, s)
        lr = subprocess.run([sys.executable, LP, out], capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        self.assertEqual(lr.returncode, 0, lr.stdout)
        self.assertIn("P0=0 P1=0", lr.stdout)
        tr = subprocess.run([sys.executable, TASTE, out], capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        self.assertIn("TASTE PASS", tr.stdout)

    def test_report_has_line(self):
        with open(os.path.join(DEMO, "report-2026.html"), encoding="utf-8") as f:
            s = f.read()
        self.assertIn('data-viz="line"', s)
        self.assertIn("<svg", s)
        self.assertIn('aria-labelledby="rpt-trend-t rpt-trend-d"', s)


if __name__ == "__main__":
    unittest.main()
