# -*- coding: utf-8 -*-
"""test_v05500 — 0.55 排印工艺:三方向 micro-typography 对齐
(oldstyle/tabular 数字、balance/pretty、optical-sizing、@supports 悬挂/挤压);
editorial 缺陷(重复声明/非法属性)清零;demo 页与文档同步。"""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PF = os.path.join(ROOT, "scripts", "palette_forge.py")
LP = os.path.join(ROOT, "scripts", "lint_page.py")
TMP = tempfile.mkdtemp(prefix="t550_")

PALS = {
    "editorial": "FAF3DD,5E6472,8A93A3,FFA69E,AED9E0",
    "gallery": "FEFAE0,283618,606C38,BC6C25,DDA15E",
    "product": "555B6E,89B0AE,BEE3DB,FAF9F9,FFD6BA",
}

MICRO = (
    "font-kerning:normal",
    "font-optical-sizing:auto",
    "font-variant-numeric:oldstyle-nums proportional-nums",
    "text-autospace:normal",
    "text-wrap:pretty",
    "text-wrap:balance",
    "tabular-nums lining-nums",
    "@supports (hanging-punctuation:first)",
    "hanging-punctuation:first last",
    "@supports (text-spacing-trim:space-all)",
    "text-spacing-trim:space-all",
)


def run(*args):
    return subprocess.run([sys.executable, PF] + list(args), capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


def gen(direction):
    out = os.path.join(TMP, direction + ".html")
    r = run("direction", "--direction", direction, "--palette", PALS[direction],
            "--out", out)
    if r.returncode != 0:
        raise AssertionError(r.stdout + r.stderr)
    return open(out, encoding="utf-8").read()


class TestMicroTypography(unittest.TestCase):
    def test_all_directions_carry_micro(self):
        for d in PALS:
            html = gen(d)
            for needle in MICRO:
                self.assertIn(needle, html, d + " 缺 " + needle)

    def test_no_invalid_or_duplicate_declarations(self):
        for d in PALS:
            html = gen(d)
            self.assertNotIn("hung-punctuation", html, d)
            self.assertNotIn("text-wrap:balance;text-wrap:balance", html, d)

    def test_lint_still_passes(self):
        for d in PALS:
            out = os.path.join(TMP, d + ".html")
            gen(d)
            lr = subprocess.run([sys.executable, LP, out], capture_output=True,
                                text=True, encoding="utf-8", errors="replace")
            self.assertEqual(lr.returncode, 0, d + lr.stdout)

    def test_demo_pages_ship_micro(self):
        for f in ("editorial-2026.html", "gallery-2026.html", "product-2026.html"):
            html = open(os.path.join(ROOT, "docs", "demo", f), encoding="utf-8").read()
            for needle in MICRO:
                self.assertIn(needle, f + " 缺 " + needle)

    def test_gallery_project_rows_single_track(self):
        # 0.55 视觉审核发现:row-b DOM 序 idx(col7) 先于 title(col1),
        # 自动放置把 title 挤到第二行;显式 grid-row:1 钉住单行,移动端还原堆叠。
        html = gen("gallery")
        self.assertIn(".project>*{grid-row:1}", html)
        self.assertIn(".project>*{grid-row:auto}", html)

    def test_reference_doc_structure(self):
        doc = open(os.path.join(ROOT, "references", "typography-craft.md"),
                   encoding="utf-8").read()
        for needle in ("何时读我", "回 INDEX", "3 秒表", "落地 CSS", "出处"):
            self.assertIn(needle, doc)

    def test_skill_rows_bilingual(self):
        for f in ("SKILL.md", "SKILL_ZH.md"):
            txt = open(os.path.join(ROOT, f), encoding="utf-8").read()
            self.assertIn("typography-craft.md", txt, f)


if __name__ == "__main__":
    unittest.main()