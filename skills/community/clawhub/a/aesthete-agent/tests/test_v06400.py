# -*- coding: utf-8 -*-
"""test_v06400 — 0.64 素材管线:版权门 / 焦点裁切 / 取色 / 署名。"""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)

from engine import assets  # noqa: E402


class TestCrop(unittest.TestCase):
    def test_wide_source(self):
        self.assertEqual(assets.crop_box(1000, 500, 1.0), (250, 0, 750, 500))

    def test_tall_source(self):
        self.assertEqual(assets.crop_box(500, 1000, 1.0), (0, 250, 500, 750))

    def test_focus_edges(self):
        self.assertEqual(assets.crop_box(1000, 500, 1.0, (0, 0)), (0, 0, 500, 500))
        self.assertEqual(assets.crop_box(1000, 500, 1.0, (1, 1)), (500, 0, 1000, 500))

    def test_no_upscale_and_bounds(self):
        for w, h, r in ((300, 200, 16 / 9), (200, 300, 16 / 9), (17, 13, 4.0)):
            l, t, rr, b = assets.crop_box(w, h, r, (0.5, 0.5))
            self.assertGreaterEqual(l, 0)
            self.assertGreaterEqual(t, 0)
            self.assertLessEqual(rr, w)
            self.assertLessEqual(b, h)
            tol = 0.02 + 1.0 / min(rr - l, b - t)   # 小图取整的固有误差
            self.assertLessEqual(abs((rr - l) / (b - t) - r), tol)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            assets.crop_box(0, 10, 1)


class TestLicenseCredit(unittest.TestCase):
    def test_license_gate(self):
        for ok in ("Public Domain", "CC0", "pd", "CC0 1.0"):
            self.assertTrue(assets.license_ok(ok), ok)
        for bad in ("CC BY 4.0", "All rights reserved", "", "CC BY-NC"):
            self.assertFalse(assets.license_ok(bad), bad)

    def test_credit_line(self):
        a = assets.Asset("x.jpg", "Under the Wave off Kanagawa", "Katsushika Hokusai",
                         "ca. 1830–32", "Woodblock print", license="CC0")
        self.assertEqual(
            assets.credit_line(a),
            "Katsushika Hokusai. Under the Wave off Kanagawa, ca. 1830–32. "
            "Woodblock print. The Metropolitan Museum of Art, CC0.")

    def test_met_mapping(self):
        obj = {"isPublicDomain": True, "primaryImage": "https://x/1.jpg",
               "title": "Wave", "artistDisplayName": "Hokusai", "objectDate": "1831",
               "medium": "Woodblock", "objectURL": "https://met/1",
               "creditLine": "Gift", "measurements": [
                   {"elementMeasurements": {"Width": 25.4, "Height": 37.1}}]}
        a = assets._met_to_asset(obj)
        self.assertEqual(a.license, "CC0")
        self.assertEqual((a.width, a.height), (25, 37))
        self.assertIsNone(assets._met_to_asset(dict(obj, isPublicDomain=False)))


class TestPalette(unittest.TestCase):
    def test_palette_from_image(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("PIL 不可用")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.png")
            im = Image.new("RGB", (60, 40), "#D9C7A3")
            for x in range(20):
                for y in range(40):
                    im.putpixel((x, y), (43, 26, 42))
            im.save(p)
            r = assets.palette_from_image(p, n=4)
            self.assertTrue(r["colors"])
            self.assertIn(r["accent"], r["colors"])

    def test_repo_assets_clean(self):
        r = assets.verify_assets(os.path.join(ROOT, "docs", "demo", "assets"))
        self.assertEqual(r["errors"], [])
        self.assertGreaterEqual(r["assets"], 15)


if __name__ == "__main__":
    unittest.main()
