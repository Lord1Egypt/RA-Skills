# -*- coding: utf-8 -*-
"""test_v07500 — 0.75 brief→内容模型 scaffold + 微文案规则。"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from engine import cli, microcopy, render, scaffold, wow  # noqa: E402
from engine.worlds import WORLDS  # noqa: E402

BRIEF = os.path.join(ROOT, "engine", "examples", "brief-full.json")


class TestScaffold(unittest.TestCase):
    def setUp(self):
        with open(BRIEF, encoding="utf-8") as f:
            self.brief = json.load(f)

    def test_all_worlds_valid_and_wow(self):
        for k in WORLDS:
            doc = scaffold.scaffold(self.brief, k)
            self.assertEqual(render.validate(doc), [], k)
            r = wow.check(doc)
            self.assertTrue(r["pass"], f"{k}: {r['reasons']}")
            self.assertEqual([x for x in scaffold.copy_audit(doc) if x["sev"] == "P1"], [], k)

    def test_deterministic(self):
        a = scaffold.scaffold(self.brief, "nocturne")
        b = scaffold.scaffold(self.brief, "nocturne")
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))

    def test_unknown_world(self):
        with self.assertRaises(ValueError):
            scaffold.scaffold(self.brief, "nope")

    def test_copy_rules(self):
        self.assertTrue(microcopy.audit_copy(["lorem ipsum"]))
        self.assertTrue(microcopy.audit_copy(["提交"]))
        self.assertTrue(microcopy.audit_copy(["Oops, something went wrong"]))
        self.assertEqual(microcopy.audit_copy(["预约夜展", "填完即收到确认。"]), [])
        self.assertEqual(microcopy.suggest_cta({"goal": "夜场展览"}), "预约看展")
        self.assertEqual(microcopy.suggest_cta({"goal": "x", "cta": "立刻预约"}), "立刻预约")

    def test_minimal_brief_type_worlds(self):
        brief = {"goal": "做一个产品页", "content": ["产品", "规格"], "tone": ["直接"]}
        for k in ("longform", "docs", "desk", "brandbook"):
            doc = scaffold.scaffold(brief, k)
            self.assertEqual(render.validate(doc), [], k)
            self.assertTrue(wow.check(doc)["pass"], k)

    def test_image_world_needs_assets(self):
        doc = scaffold.scaffold({"goal": "展览", "content": ["展览"]}, "nocturne")
        r = wow.check(doc)
        self.assertFalse(r["pass"])
        self.assertTrue(any("主视觉" in x for x in r["reasons"]))

    def test_render_output(self):
        html = render.render(scaffold.scaffold(self.brief, "nocturne"))
        self.assertIn('content="nocturne"', html)
        self.assertIn('id="plates"', html)
        self.assertNotIn("linear-gradient", html)

    def test_cli_scaffold(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "doc.json")
            rc = cli.main(["scaffold", "--brief", BRIEF, "--world", "docs", "--out", out])
            self.assertEqual(rc, 0)
            with open(out, encoding="utf-8") as f:
                doc = json.load(f)
            self.assertEqual(doc["world"], "docs")
            self.assertEqual(render.validate(doc), [])


if __name__ == "__main__":
    unittest.main()
