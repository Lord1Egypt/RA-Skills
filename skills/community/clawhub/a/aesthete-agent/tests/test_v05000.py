# -*- coding: utf-8 -*-
"""test_v05000 — 0.50 Aesthetic OS:
坏页 FAIL(梯度 P0 + 缺 lang P1,维度分下降,修复计划非空);干净页 PASS 100;
JSON schema;MCP aesthetic_verdict 工具。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
OS_BIN = os.path.join(ROOT, "scripts", "aesthetic_os.py")
TMP = tempfile.mkdtemp(prefix="t500_")
BOARD = '<meta name="aesthete-palette" content="EFF6E0,E0E6D3,01161E,2E7D5B">'

CLEAN = ('<!doctype html><html lang="zh-CN"><head>' + BOARD +
         '<style>body{background:#EFF6E0;color:#01161E}p{font-size:13px}</style></head>'
         '<body><main><h1>t</h1><p>正文。</p></main></body></html>')
BAD = ('<!doctype html><html><head>' + BOARD +
       '<style>body{background:linear-gradient(#fff,#000);color:#01161E}p{font-size:13px}</style></head>'
       '<body><main><h1>t</h1><p>正文。</p></main></body></html>')


def run(page, *extra):
    return subprocess.run([sys.executable, OS_BIN, page] + list(extra), capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


class TestAestheticOS(unittest.TestCase):
    def _write(self, name, html):
        p = os.path.join(TMP, name)
        open(p, "w", encoding="utf-8").write(html)
        return p

    def test_bad_page_fail(self):
        p = self._write("bad.html", BAD)
        r = run(p)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("AESTHETIC OS", r.stdout)
        self.assertIn("FAIL", r.stdout)
        self.assertIn("修复计划", r.stdout)

    def test_bad_page_json(self):
        p = self._write("bad2.html", BAD)
        r = run(p, "--json")
        d = json.loads(r.stdout)
        self.assertEqual(d["schema"], "aesthetic-os/1")
        self.assertEqual(d["verdict"], "FAIL")
        self.assertLess(d["dimensions"]["color"]["score"], 100)
        self.assertLess(d["dimensions"]["a11y"]["score"], 100)
        self.assertTrue(d["fix_plan"])

    def test_clean_page_pass(self):
        p = self._write("ok.html", CLEAN)
        r = run(p, "--json")
        d = json.loads(r.stdout)
        self.assertEqual(d["verdict"], "PASS", r.stdout)
        self.assertEqual(d["score"], 100)
        self.assertEqual(r.returncode, 0)

    def test_human_output_has_dimensions(self):
        p = self._write("ok2.html", CLEAN)
        r = run(p)
        self.assertIn("维度:", r.stdout)
        self.assertIn("a11y", r.stdout)


if __name__ == "__main__":
    unittest.main()
