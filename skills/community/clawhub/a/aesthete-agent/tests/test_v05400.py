# -*- coding: utf-8 -*-
"""test_v05400 — 0.54 味觉闸:纯白黑/大圆角/阴影/居中/三等分卡签名;Paper & Ink 页 PASS。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
T = os.path.join(ROOT, "scripts", "taste_audit.py")
TMP = tempfile.mkdtemp(prefix="t540_")
BAD = ('<!doctype html><html><head><style>body{background:#FFFFFF}'
       '.card{grid-template-columns:repeat(3,1fr);border-radius:16px;'
       'box-shadow:0 2px 4px #000;text-align:center}'
       'p{text-align:center}div{text-align:center}span{text-align:center}</style></head>'
       '<body><div class="card">x</div></body></html>')


def run(page, *extra):
    return subprocess.run([sys.executable, T, page] + list(extra), capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


class TestTaste(unittest.TestCase):
    def test_bad_page_flags_all(self):
        p = os.path.join(TMP, "bad.html")
        open(p, "w", encoding="utf-8").write(BAD)
        r = run(p)
        self.assertEqual(r.returncode, 0, r.stdout)
        for needle in ("纯白", "大圆角", "box-shadow", "居中", "三等分"):
            self.assertIn(needle, r.stdout)

    def test_strict_and_json(self):
        p = os.path.join(TMP, "bad2.html")
        open(p, "w", encoding="utf-8").write(BAD)
        self.assertEqual(run(p, "--strict").returncode, 1)
        d = json.loads(run(p, "--json").stdout)
        self.assertEqual(d["schema"], "taste-gate/1")
        self.assertEqual(d["verdict"], "WARN")
        self.assertGreaterEqual(len(d["findings"]), 4)

    def test_paper_ink_pages_pass(self):
        for f in ("showcase.html", "editorial-2026.html", "gallery-2026.html", "product-2026.html"):
            r = run(os.path.join(ROOT, "docs", "demo", f))
            self.assertEqual(r.returncode, 0, f + r.stdout)
            self.assertIn("TASTE PASS", r.stdout, f + r.stdout)

    def test_clean_fixture_pass(self):
        p = os.path.join(TMP, "ok.html")
        open(p, "w", encoding="utf-8").write(
            '<!doctype html><html><style>body{background:#F7F3EA;color:#1C1915}'
            '.x{border-radius:2px;text-align:left}</style><body><p class="x">x</p></body></html>')
        self.assertIn("TASTE PASS", run(p).stdout)


if __name__ == "__main__":
    unittest.main()
