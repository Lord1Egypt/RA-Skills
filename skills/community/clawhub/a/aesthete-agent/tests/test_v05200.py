# -*- coding: utf-8 -*-
"""test_v05200 — 0.52 Paper & Ink 第二/三方向:
gallery / product 均生成完整页、过 lint、无阴影、data-direction 标记。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PF = os.path.join(ROOT, "scripts", "palette_forge.py")
LP = os.path.join(ROOT, "scripts", "lint_page.py")
TMP = tempfile.mkdtemp(prefix="t520_")


def run(*args):
    return subprocess.run([sys.executable, PF] + list(args), capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


class TestDirections(unittest.TestCase):
    def _check(self, direction, pal, marker):
        out = os.path.join(TMP, direction + ".html")
        r = run("direction", "--direction", direction, "--palette", pal, "--out", out)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        html = open(out, encoding="utf-8").read()
        self.assertIn('data-direction="%s"' % marker, html)
        self.assertIn("--measure:34em", html)
        self.assertIn("font-synthesis:none", html)
        self.assertNotIn("box-shadow", html)
        self.assertNotIn("linear-gradient", html)
        lr = subprocess.run([sys.executable, LP, out], capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
        self.assertEqual(lr.returncode, 0, lr.stdout)
        return html

    def test_gallery(self):
        self._check("gallery", "FEFAE0,283618,606C38,BC6C25,DDA15E", "gallery")

    def test_product(self):
        self._check("product", "555B6E,89B0AE,BEE3DB,FAF9F9,FFD6BA", "product")

    def test_editorial_default_still_works(self):
        out = os.path.join(TMP, "ed.html")
        r = run("direction", "--palette", "FAF3DD,5E6472,8A93A3,FFA69E,AED9E0", "--out", out)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        html = open(out, encoding="utf-8").read()
        self.assertNotIn('data-direction="gallery"', html)


if __name__ == "__main__":
    unittest.main()
