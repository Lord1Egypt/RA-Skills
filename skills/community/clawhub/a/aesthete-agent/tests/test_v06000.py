# -*- coding: utf-8 -*-
"""test_v06000 — 0.60 打印/PDF 版式:
四方向注入 @page/A4、深色幕转白、分页规则、页脚页码隐藏;
夜读页打印用明色角色(白纸深字)。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import art_direction as ad  # noqa: E402

PF = os.path.join(ROOT, "scripts", "palette_forge.py")
DEMO = os.path.join(ROOT, "docs", "demo")
TMP = tempfile.mkdtemp(prefix="t600_")
HEX = "F3E7D4,D7AF70,937D64,585B56,EA526F"


def build(direction, mode=None, out=None):
    cmd = [sys.executable, PF, "direction", "--direction", direction,
           "--palette", HEX, "--out", out]
    if mode:
        cmd += ["--mode", mode]
    return subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


class TestPrint(unittest.TestCase):
    def test_four_directions_print_css(self):
        for d in ("editorial", "gallery", "product", "report"):
            out = os.path.join(TMP, f"{d}.html")
            r = build(d, out=out)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            s = open(out, encoding="utf-8").read()
            for tok in ("@page{size:A4", "@media print", "#FEFDFB",
                        ".shead{break-after:avoid}", "break-inside:avoid",
                        "thead{display:table-header-group}", "print-color-adjust:exact",
                        ".folio{display:none!important}"):
                self.assertIn(tok, s, f"{d}: {tok}")
            self.assertNotIn("#FFFFFF", s)

    def test_dark_print_uses_light_roles(self):
        out = os.path.join(TMP, "editorial-night.html")
        r = build("editorial", mode="dark", out=out)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        s = open(out, encoding="utf-8").read()
        light = ad.paper_ink([h.strip().upper().lstrip("#") for h in HEX.split(",")])
        night = ad.night_ink([h.strip().upper().lstrip("#") for h in HEX.split(",")])
        self.assertIn(f"body{{background:#FEFDFB!important;color:#{light['ink']}!important", s)
        self.assertNotIn(f"body{{background:#FEFDFB!important;color:#{night['ink']}!important", s)

    def test_demo_pages_still_gate(self):
        for f in ("editorial-2026.html", "report-2026.html", "editorial-night.html"):
            p = os.path.join(DEMO, f)
            lr = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "lint_page.py"), p],
                                capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertEqual(lr.returncode, 0, lr.stdout)
            self.assertIn("P0=0 P1=0", lr.stdout, f)


if __name__ == "__main__":
    unittest.main()
