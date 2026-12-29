# -*- coding: utf-8 -*-
"""test_v07000 — 0.70 CLI 入口 + golden 主样本。"""
import hashlib
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from engine import cli  # noqa: E402

GOLDEN = os.path.join(HERE, "golden", "pages.sha")
PAGES = [
    "nocturne-hokusai.html", "herbarium.html", "grid-arch.html",
    "weave-textile.html", "museum-hokusai.html", "evidence-desk.html",
    "w-cinematic.html", "w-product.html", "w-longform.html",
    "w-brandbook.html", "w-docs.html", "w-event.html",
]


class TestGolden(unittest.TestCase):
    def test_twelve_pages_unchanged(self):
        with open(GOLDEN, encoding="utf-8") as f:
            entries = [ln.split() for ln in f if ln.strip()]
        self.assertEqual(len(entries), 12)
        for sha, rel in entries:
            path = os.path.join(ROOT, rel)
            h = hashlib.sha256(open(path, "rb").read()).hexdigest()
            self.assertEqual(h, sha, f"{rel} 已变;若是故意改动,请重新生成 golden")


class TestCLI(unittest.TestCase):
    def test_manifest_check(self):
        self.assertEqual(cli.main(["manifest", "--json"]), 0)

    def test_assets_verify(self):
        self.assertEqual(cli.main(["assets", "--dir",
                                   os.path.join(ROOT, "docs", "demo", "assets")]), 0)

    def test_render_matches_demo(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "p.html")
            rc = cli.main(["render", "--doc",
                           os.path.join(ROOT, "engine", "examples", "worlds", "docs.json"),
                           "--out", out])
            self.assertEqual(rc, 0)
            a = hashlib.sha256(open(out, "rb").read()).hexdigest()
            b = hashlib.sha256(open(os.path.join(ROOT, "docs", "demo", "w-docs.html"),
                                    "rb").read()).hexdigest()
            self.assertEqual(a, b)

    def test_wow_pass_and_fail(self):
        doc = os.path.join(ROOT, "engine", "examples", "worlds", "docs.json")
        self.assertEqual(cli.main(["wow", "--doc", doc]), 0)
        with tempfile.TemporaryDirectory() as d:
            thin = os.path.join(d, "thin.json")
            with open(thin, "w", encoding="utf-8") as f:
                json.dump({"world": "docs", "h1": "x", "sections": []}, f)
            self.assertEqual(cli.main(["wow", "--doc", thin]), 1)

    def test_cards_three(self):
        rc = cli.main(["cards", "--brief",
                       os.path.join(ROOT, "engine", "examples", "brief.json"),
                       "--json", "--top", "3"])
        self.assertEqual(rc, 0)

    def test_arena_flow(self):
        with tempfile.TemporaryDirectory() as d:
            db = os.path.join(d, "a.json")
            self.assertEqual(cli.main(["arena", "--db", db, "add", "a.html", "b.html",
                                       "--seed", "9"]), 0)
            self.assertEqual(cli.main(["arena", "--db", db, "vote", "p1", "A"]), 0)
            self.assertEqual(cli.main(["arena", "--db", db, "report", "--json"]), 0)

    def test_diff_identical(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("PIL 不可用")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.png")
            Image.new("RGB", (160, 120), (244, 240, 232)).save(p)
            self.assertEqual(cli.main(["diff", p, p, "--cell", "16"]), 0)


if __name__ == "__main__":
    unittest.main()
