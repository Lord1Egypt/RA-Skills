# -*- coding: utf-8 -*-
"""test_v06700 — 0.67 L2 语义视觉 diff:区块/区域/分类/verdict。"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover
    Image = None

import visual_diff  # noqa: E402


@unittest.skipIf(Image is None, "PIL 不可用")
class TestVisualDiff(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def _img(self, name, color=(244, 240, 232), size=(320, 240)):
        p = os.path.join(self.d, name)
        Image.new("RGB", size, color).save(p)
        return p

    def test_identical(self):
        p = self._img("a.png")
        r = visual_diff.diff(p, p)
        self.assertEqual(r["verdict"], "identical")
        self.assertEqual(r["regions"], [])

    def test_color_patch(self):
        a = self._img("a.png")
        b = self._img("b.png")
        im = Image.open(b)
        ImageDraw.Draw(im).rectangle([96, 80, 159, 143], fill=(150, 52, 38))
        im.save(b)
        r = visual_diff.diff(a, b, cell=16)
        self.assertTrue(r["regions"])
        kinds = {x["kind"] for x in r["regions"]}
        self.assertIn("配色·明度", kinds)
        hit = [x for x in r["regions"] if x["bbox"][0] <= 128 <= x["bbox"][2]
               and x["bbox"][1] <= 112 <= x["bbox"][3]]
        self.assertTrue(hit, r["regions"])

    def test_edge_density(self):
        a = self._img("a.png")
        b = self._img("b.png")
        im = Image.open(b)
        dr = ImageDraw.Draw(im)
        for y in range(60, 180, 4):
            dr.line([(60, y), (260, y)], fill=(20, 20, 20), width=1)
        im.save(b)
        r = visual_diff.diff(a, b, cell=16)
        kinds = {x["kind"] for x in r["regions"]}
        self.assertIn("字形·图形密度", kinds)

    def test_whole_page(self):
        a = self._img("a.png")
        b = self._img("b.png", color=(11, 22, 32))
        r = visual_diff.diff(a, b, cell=32)
        self.assertEqual(r["verdict"], "major")
        self.assertIn("整页", {x["kind"] for x in r["regions"]})

    def test_size_mismatch(self):
        a = self._img("a.png")
        b = self._img("b.png", size=(300, 200))
        r = visual_diff.diff(a, b)
        self.assertTrue(r["size_changed"])
        self.assertEqual(r["verdict"], "major")
        self.assertIn("页面尺寸变化", {x["kind"] for x in r["regions"]})

    def test_schema(self):
        a = self._img("a.png")
        r = visual_diff.diff(a, a)
        for k in ("schema", "verdict", "regions", "changed_ratio", "size"):
            self.assertIn(k, r)
        self.assertEqual(r["schema"], "aesthete.visual-diff/1")


if __name__ == "__main__":
    unittest.main()
