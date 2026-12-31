# -*- coding: utf-8 -*-
"""test_v07400 — 0.74 竞技场校准:投票板 / 导入回灌 / 一致率。"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)

from engine import arena  # noqa: E402


class TestCalibration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "a.json")
        self.db = arena.load(self.path)
        arena.add_pair(self.db, "a.html", "b.html", seed=1)
        arena.add_pair(self.db, "c.html", "d.html", seed=2)

    def tearDown(self):
        self.tmp.cleanup()

    def test_import_votes(self):
        payload = {"rater": "cindy", "votes": [{"pair": "p1", "choice": "A"},
                                                {"pair": "p2", "choice": "B"},
                                                {"pair": "p99", "choice": "A"}]}
        self.assertEqual(arena.import_votes(self.db, payload), 2)
        self.assertEqual(len(self.db["pairs"][0]["votes"]), 1)
        self.assertEqual(self.db["pairs"][0]["votes"][0]["rater"], "cindy")

    def test_calibration_rates(self):
        arena.vote(self.db, "p1", "A", "u1")
        arena.vote(self.db, "p1", "A", "u2")
        arena.vote(self.db, "p1", "B", "u3")
        arena.vote(self.db, "p2", "B", "u1")
        arena.vote(self.db, "p2", "B", "u2")
        c = arena.calibration(self.db)
        rates = {r["rater"]: r["rate"] for r in c["raters"]}
        self.assertEqual(rates["u1"], 1.0)
        self.assertEqual(rates["u3"], 0.0)
        self.assertEqual(c["controversial"][0]["pair"], "p1")
        self.assertEqual(c["controversial"][0]["agreement"], 0.667)

    def test_board_html(self):
        html = arena.board_html(self.db, title="测试板", base=".")
        self.assertEqual(html.count('class="pair"'), 2)
        self.assertIn('src="./a.html"', html)
        self.assertIn("localStorage", html)
        self.assertIn("arena-votes.json", html)
        self.assertIn("测试板", html)

    def test_empty_calibration(self):
        c = arena.calibration(self.db)
        self.assertEqual(c["raters"], [])
        self.assertIsNone(c["agreement"])


if __name__ == "__main__":
    unittest.main()
