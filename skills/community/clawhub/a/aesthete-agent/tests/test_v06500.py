# -*- coding: utf-8 -*-
"""test_v06500 — 0.65 渲染器:JSON 文档 → 页面,确定性、可校验。"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)

from engine import render  # noqa: E402

DOC = os.path.join(ROOT, "engine", "examples", "nocturne.json")


class TestRender(unittest.TestCase):
    def setUp(self):
        with open(DOC, encoding="utf-8") as f:
            self.doc = json.load(f)

    def test_deterministic(self):
        a = render.render(self.doc)
        b = render.render(self.doc)
        self.assertEqual(a, b)
        self.assertEqual(len(a), len(b))

    def test_structure(self):
        html = render.render(self.doc)
        for s in self.doc["sections"]:
            self.assertIn(f'id="{s["id"]}"', html)
        self.assertIn('name="aesthete-palette"', html)
        self.assertIn('name="aesthete-world" content="nocturne"', html)
        self.assertIn("夜与花", html)

    def test_discipline(self):
        html = render.render(self.doc)
        self.assertNotIn("linear-gradient", html)
        self.assertNotIn("box-shadow", html)
        self.assertIn("min-height:44px", html)
        self.assertIn("prefers-reduced-motion", html)

    def test_unknown_world(self):
        bad = dict(self.doc, world="unknown")
        with self.assertRaises(ValueError):
            render.render(bad)

    def test_bad_sections(self):
        bad = dict(self.doc, sections=[{"id": "a", "type": "nope"}])
        with self.assertRaises(ValueError):
            render.render(bad)

    def test_file_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "x.html")
            html = render.render_file(DOC, out)
            with open(out, encoding="utf-8") as f:
                self.assertEqual(f.read(), html)

    def test_checked_doc_clean(self):
        self.assertEqual(render.check_doc(DOC), [])


if __name__ == "__main__":
    unittest.main()
