# -*- coding: utf-8 -*-
"""test_v05100 — 0.51 Paper & Ink 编辑方向:
色角色(纸/墨中性带色相、强调对比≥4.5)、direction CLI、生成页过 lint、
无阴影/大圆角、measure=34em、font-synthesis:none。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SCRIPTS = os.path.join(ROOT, "scripts")
PF = os.path.join(SCRIPTS, "palette_forge.py")
LP = os.path.join(SCRIPTS, "lint_page.py")
TMP = tempfile.mkdtemp(prefix="t510_")
PAL = "FAF3DD,5E6472,8A93A3,FFA69E,AED9E0"
sys.path.insert(0, SCRIPTS)


class TestPaperInk(unittest.TestCase):
    def test_roles(self):
        import art_direction as ad
        import palette_forge as pf
        c = ad.paper_ink([h.upper() for h in PAL.split(",")])
        Lp, Cp, _ = pf.oklch_from_hex(c["paper"])
        Li, Ci, _ = pf.oklch_from_hex(c["ink"])
        self.assertTrue(0.94 <= Lp <= 0.98, Lp)
        self.assertLessEqual(Cp, 0.02)
        self.assertTrue(0.16 <= Li <= 0.28, Li)
        self.assertLessEqual(Ci, 0.02)
        self.assertGreaterEqual(pf.contrast_ratio(c["accent"], c["paper"]), 4.5)
        self.assertGreaterEqual(pf.contrast_ratio(c["ink"], c["paper"]), 7.0)

    def test_direction_cli_and_lint(self):
        out = os.path.join(TMP, "editorial.html")
        r = subprocess.run([sys.executable, PF, "direction", "--palette", PAL, "--out", out],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        html = open(out, encoding="utf-8").read()
        self.assertIn("--measure:34em", html)
        self.assertIn("font-synthesis:none", html)
        self.assertNotIn("box-shadow", html)
        self.assertIn("border-radius:2px", html)
        self.assertNotIn("linear-gradient", html)
        lr = subprocess.run([sys.executable, LP, out], capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        self.assertEqual(lr.returncode, 0, lr.stdout)

    def test_accent_single_dose(self):
        import art_direction as ad
        html = ad.build([h.upper() for h in PAL.split(",")])
        # 强调只出现在眉题/链接下划线/按钮,不铺大底
        self.assertLessEqual(html.count("background:#" + ad.paper_ink(
            [h.upper() for h in PAL.split(",")])["accent"]), 2)


if __name__ == "__main__":
    unittest.main()
