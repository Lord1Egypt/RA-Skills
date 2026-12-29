# -*- coding: utf-8 -*-
"""test_v06900 — 0.69 六个新世界:文档/渲染/惊艳闸/manifest。"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)

from engine import manifest, render, wow  # noqa: E402
from engine.worlds import WORLDS  # noqa: E402

NEW = ["cinematic", "product", "longform", "brandbook", "docs", "event"]


class TestNewWorlds(unittest.TestCase):
    def test_status_and_diversity(self):
        from engine.diversity import check
        for k in NEW:
            self.assertEqual(WORLDS[k].status, "built", k)
        self.assertEqual(check(), [])

    def test_docs_validate_and_render(self):
        for k in NEW:
            doc_path = manifest.DOCS[k][0]
            with open(os.path.join(ROOT, doc_path), encoding="utf-8") as f:
                doc = json.load(f)
            self.assertEqual(render.validate(doc), [])
            html = render.render(doc)
            self.assertIn(f'content="{k}"', html)
            self.assertNotIn("linear-gradient", html)
            self.assertNotIn("box-shadow", html)

    def test_wow_gate_all_pass(self):
        for k in NEW:
            doc_path = manifest.DOCS[k][0]
            with open(os.path.join(ROOT, doc_path), encoding="utf-8") as f:
                doc = json.load(f)
            r = wow.check(doc)
            self.assertTrue(r["pass"], f"{k}: {r['reasons']}")

    def test_manifests_fresh_twelve(self):
        self.assertEqual(manifest.check(), [])
        for k in NEW:
            self.assertEqual(manifest.load(k), manifest.build(k), k)

    def test_demo_pages_exist(self):
        for k in NEW:
            self.assertTrue(os.path.exists(
                os.path.join(ROOT, "docs", "demo", f"w-{k}.html")), k)


if __name__ == "__main__":
    unittest.main()
