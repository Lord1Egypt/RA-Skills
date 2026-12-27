# -*- coding: utf-8 -*-
"""test_v05900 — 0.59 夜读配对:
同板派生 night_ink、四方向 --mode dark、对比度、浅色不变、showcase 入口。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import art_direction as ad  # noqa: E402
import palette_forge as pf  # noqa: E402

PF = os.path.join(ROOT, "scripts", "palette_forge.py")
LP = os.path.join(ROOT, "scripts", "lint_page.py")
TASTE = os.path.join(ROOT, "scripts", "taste_audit.py")
DEMO = os.path.join(ROOT, "docs", "demo")
TMP = tempfile.mkdtemp(prefix="t590_")
HEX = "F3E7D4,D7AF70,937D64,585B56,EA526F"


class TestNight(unittest.TestCase):
    def test_night_roles_contrast(self):
        c = ad.night_ink([h.strip().upper().lstrip("#") for h in HEX.split(",")])
        self.assertGreaterEqual(pf.contrast_ratio(c["ink"], c["paper"]), 7.0)
        self.assertGreaterEqual(pf.contrast_ratio(c["ink3"], c["paper"]), 4.5)
        self.assertGreaterEqual(pf.contrast_ratio(c["accent"], c["paper"]), 4.5)
        self.assertNotEqual(c["paper"].upper(), "000000")
        self.assertNotEqual(c["ink"].upper(), "FFFFFF")

    def test_all_directions_dark(self):
        for d in ("editorial", "gallery", "product", "report"):
            out = os.path.join(TMP, f"{d}-night.html")
            r = subprocess.run([sys.executable, PF, "direction", "--direction", d,
                                "--mode", "dark", "--palette", HEX, "--out", out],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            s = open(out, encoding="utf-8").read()
            self.assertIn("color-scheme:dark", s, d)
            self.assertIn('data-mode="dark"', s, d)

    def test_light_unchanged(self):
        out = os.path.join(TMP, "editorial-light.html")
        r = subprocess.run([sys.executable, PF, "direction", "--direction", "editorial",
                            "--palette", HEX, "--out", out],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        s = open(out, encoding="utf-8").read()
        self.assertIn("color-scheme:light", s)
        self.assertNotIn('data-mode="dark"', s)

    def test_night_demo_gates(self):
        demo = os.path.join(DEMO, "editorial-night.html")
        self.assertTrue(os.path.exists(demo))
        s = open(demo, encoding="utf-8").read()
        self.assertIn("color-scheme:dark", s)
        self.assertIn('data-mode="dark"', s)
        lr = subprocess.run([sys.executable, LP, demo], capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        self.assertEqual(lr.returncode, 0, lr.stdout)
        self.assertIn("P0=0 P1=0", lr.stdout)
        tr = subprocess.run([sys.executable, TASTE, demo], capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        self.assertIn("TASTE PASS", tr.stdout)
        sh = open(os.path.join(DEMO, "showcase.html"), encoding="utf-8").read()
        self.assertIn("editorial-night.html", sh)


if __name__ == "__main__":
    unittest.main()
