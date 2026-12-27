# -*- coding: utf-8 -*-
"""test_v06300 — 0.63 引擎地基:世界注册表 / 需求排序 / 多样性闸门。"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from engine.worlds import BUILT, PLANNED, WORLDS  # noqa: E402
from engine.brief import rank  # noqa: E402
from engine.diversity import check, layout_distance, palette_distance, signature  # noqa: E402
from engine import manifest  # noqa: E402


class TestEngine(unittest.TestCase):
    def test_registry(self):
        self.assertEqual(len(BUILT), 6)
        self.assertEqual(len(PLANNED), 6)
        for k, w in WORLDS.items():
            self.assertTrue(w.palette and w.layout and w.components, k)
            self.assertIn(w.arch, {"paper-ink", "color-field", "swiss", "duotone",
                                   "data", "cinematic"})
            self.assertIn(w.density, {"low", "medium", "high", "very-high"})

    def test_signatures_unique(self):
        sigs = [signature(w) for w in WORLDS.values()]
        self.assertEqual(len(sigs), len(set(sigs)))

    def test_built_worlds_distinct(self):
        self.assertEqual(check(), [])
        for i in range(len(BUILT)):
            for j in range(i + 1, len(BUILT)):
                a, b = BUILT[i], BUILT[j]
                pd = palette_distance(a.palette, b.palette)
                ld = layout_distance(a.layout, b.layout)
                self.assertTrue(pd >= 0.10 or ld >= 0.55 or a.type_voice != b.type_voice,
                                f"{a.key}~{b.key} too close")

    def test_brief_ranking(self):
        r = rank({"goal": "做一个研究数据控制台", "content": ["数据", "报告"],
                  "density": "very-high"})
        self.assertGreaterEqual(len(r), 3)
        self.assertEqual(r[0]["world"], "desk")

        r2 = rank({"goal": "品牌新品发布影像", "content": ["影像", "叙事"],
                   "hero": "image", "avoid": ["高密度"]})
        keys = [x["world"] for x in r2]
        self.assertIn("cinematic", keys)

    def test_planned_marked(self):
        r = rank({"goal": "产品电商页", "content": ["产品", "电商"]})
        planned = [x for x in r if WORLDS[x["world"]].status == "planned"]
        self.assertTrue(planned)
        self.assertTrue(any("计划中" in " ".join(x["why"]) for x in planned))


class TestManifest(unittest.TestCase):
    def test_shape(self):
        for w in BUILT:
            m = manifest.build(w.key)
            self.assertEqual(m["schema"], manifest.SCHEMA)
            self.assertEqual(m["world"], w.key)
            self.assertEqual(len(m["sha256"]), 64)
            self.assertTrue(m["content"]["h1"], w.key)
            self.assertTrue(m["content"]["sections"], w.key)
            for role in ("bg", "ink", "accent"):
                self.assertIn(manifest._norm_hex(w.palette[role]), m["palette"]["roles"])
            for a in m["assets"]:
                self.assertTrue(a["exists"], f"{w.key} 缺素材 {a['src']}")

    def test_files_fresh(self):
        for w in BUILT:
            self.assertEqual(manifest.load(w.key), manifest.build(w.key), w.key)

    def test_builder_reproduces_pages(self):
        self.assertEqual(manifest.check(), [])


if __name__ == "__main__":
    unittest.main()
