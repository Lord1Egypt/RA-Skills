# -*- coding: utf-8 -*-
"""test_v06600 — 0.66 概念卡 + 惊艳闸。"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)

from engine import concept, wow  # noqa: E402
from engine.worlds import WORLDS  # noqa: E402

BRIEF = os.path.join(ROOT, "engine", "examples", "brief.json")
DOC = os.path.join(ROOT, "engine", "examples", "nocturne.json")


class TestConcept(unittest.TestCase):
    def setUp(self):
        with open(BRIEF, encoding="utf-8") as f:
            self.brief = json.load(f)
        with open(DOC, encoding="utf-8") as f:
            self.doc = json.load(f)

    def test_three_distinct_worlds(self):
        cs = concept.cards(self.brief)
        self.assertEqual(len(cs), 3)
        self.assertEqual(len({c["world"] for c in cs}), 3)
        self.assertEqual(len({c["arch"] for c in cs}), 3)
        for c in cs:
            self.assertIn(c["world"], WORLDS)

    def test_card_fields(self):
        for c in concept.cards(self.brief):
            w = WORLDS[c["world"]]
            self.assertEqual(c["palette"]["bg"], w.palette["bg"])
            self.assertTrue(c["layout"] and c["components"])
            self.assertIn(self.brief["goal"], c["claim"])
            self.assertTrue(c["why"])

    def test_board_html(self):
        cs = concept.cards(self.brief)
        html = concept.board(self.brief, cs)
        self.assertEqual(html, concept.board(self.brief, cs))
        for c in cs:
            self.assertIn(c["name"], html)
            self.assertIn(c["palette"]["accent"], html)
        self.assertNotIn("linear-gradient", html)
        self.assertNotIn("box-shadow", html)

    def test_tone_as_list(self):
        r = concept.cards({"goal": "夜间展览", "tone": ["安静", "仪式"]})
        self.assertEqual(len(r), 3)


class TestWow(unittest.TestCase):
    def setUp(self):
        with open(DOC, encoding="utf-8") as f:
            self.doc = json.load(f)

    def test_full_page_passes(self):
        r = wow.check(self.doc)
        self.assertTrue(r["pass"], r["reasons"])
        self.assertEqual(r["score"], 4)

    def test_thin_page_fails(self):
        thin = {"world": "nocturne", "h1": "夜", "hero": {},
                "sections": [{"id": "a", "type": "prose", "paras": ["很短"]}]}
        r = wow.check(thin)
        self.assertFalse(r["pass"])
        self.assertLessEqual(r["score"], 1)
        self.assertTrue(r["reasons"])

    def test_unknown_world(self):
        r = wow.check({"world": "nope", "sections": []})
        self.assertFalse(r["pass"])


if __name__ == "__main__":
    unittest.main()
