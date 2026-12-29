# -*- coding: utf-8 -*-
"""test_v06800 — 0.68 L3 成对竞技场:盲序/Elo/一致率/持久化。"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)

from engine import arena  # noqa: E402


class TestArena(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, "arena.json")
        self.db = arena.load(self.db_path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_pair_blind_seed(self):
        p1 = arena.add_pair(self.db, "a.html", "b.html", seed=7)
        db2 = arena.load(os.path.join(self.tmp.name, "x.json"))
        arena.add_pair(db2, "a.html", "b.html", seed=7)
        self.assertEqual(self.db["pairs"][0]["shown"], db2["pairs"][0]["shown"])
        self.assertEqual(set(self.db["pairs"][0]["shown"].values()), {"a.html", "b.html"})
        self.assertEqual(p1, "p1")

    def test_vote_elo(self):
        pid = arena.add_pair(self.db, "a.html", "b.html", seed=1)
        shown = self.db["pairs"][0]["shown"]
        out = arena.vote(self.db, pid, "A")
        self.assertEqual(out["winner"], shown["A"])
        self.assertGreater(self.db["ratings"][shown["A"]], 1200)
        self.assertLess(self.db["ratings"][shown["B"]], 1200)

    def test_lowercase_and_invalid(self):
        pid = arena.add_pair(self.db, "a.html", "b.html", seed=2)
        arena.vote(self.db, pid, "b")
        with self.assertRaises(ValueError):
            arena.vote(self.db, pid, "C")
        with self.assertRaises(KeyError):
            arena.vote(self.db, "p99", "A")

    def test_agreement(self):
        pid = arena.add_pair(self.db, "a.html", "b.html", seed=3)
        self.assertIsNone(arena.agreement(self.db))
        arena.vote(self.db, pid, "A", "u1")
        arena.vote(self.db, pid, "A", "u2")
        self.assertEqual(arena.agreement(self.db), 1.0)
        arena.vote(self.db, pid, "B", "u3")
        self.assertLess(arena.agreement(self.db), 1.0)

    def test_persistence_and_report(self):
        pid = arena.add_pair(self.db, "a.html", "b.html", seed=4)
        arena.vote(self.db, pid, "A")
        arena.save(self.db, self.db_path)
        db2 = arena.load(self.db_path)
        self.assertEqual(db2["ratings"], self.db["ratings"])
        rep = arena.report(db2)
        self.assertEqual(rep["votes"], 1)
        self.assertEqual(rep["pairs"], 1)
        self.assertEqual(rep["items"][0]["wins"], 1)

    def test_schema_guard(self):
        bad = os.path.join(self.tmp.name, "bad.json")
        with open(bad, "w", encoding="utf-8") as f:
            json.dump({"schema": "nope"}, f)
        with self.assertRaises(ValueError):
            arena.load(bad)


if __name__ == "__main__":
    unittest.main()
