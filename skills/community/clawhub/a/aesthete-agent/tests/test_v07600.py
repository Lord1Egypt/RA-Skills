# -*- coding: utf-8 -*-
"""test_v07600 — 0.76 build 端到端编排:brief→世界→doc→page→闸门→manifest。"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from engine import build, cli  # noqa: E402
from engine.brief import rank  # noqa: E402

BRIEF = os.path.join(ROOT, "engine", "examples", "brief-full.json")


class TestBuild(unittest.TestCase):
    def setUp(self):
        with open(BRIEF, encoding="utf-8") as f:
            self.brief = json.load(f)
        self.tmp = tempfile.TemporaryDirectory()
        self.d = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_build_writes_artifacts(self):
        for w in ("nocturne", "docs", "event"):
            out = os.path.join(self.d, w)
            m = build.build(self.brief, w, out)
            self.assertEqual(m["schema"], "aesthete.build/1")
            self.assertEqual(m["world"], w)
            self.assertTrue(m["ok"], m["gates"])
            for fn in (w + ".html", w + ".doc.json", w + ".manifest.json"):
                self.assertTrue(os.path.exists(os.path.join(out, fn)), fn)
            html = open(os.path.join(out, w + ".html"), encoding="utf-8").read()
            self.assertIn('content="%s"' % w, html)
            self.assertNotIn("linear-gradient", html)

    def test_deterministic(self):
        a = build.build(self.brief, "longform", os.path.join(self.d, "a"))
        b = build.build(self.brief, "longform", os.path.join(self.d, "b"))
        self.assertEqual(a["page"]["sha256"], b["page"]["sha256"])
        self.assertEqual(a["doc"]["sha256"], b["doc"]["sha256"])

    def test_auto_world_from_brief(self):
        m = build.build(self.brief, None, os.path.join(self.d, "auto"))
        self.assertEqual(m["world"], rank(self.brief)[0]["world"])
        self.assertTrue(m["world_why"])

    def test_unknown_world_raises(self):
        with self.assertRaises(ValueError):
            build.build(self.brief, "nope", self.d)

    def test_fail_closed_on_missing_assets(self):
        m = build.build({"goal": "展览页", "content": ["展览"]}, "nocturne",
                        os.path.join(self.d, "bad"))
        self.assertFalse(m["ok"])
        self.assertFalse(m["gates"]["wow"]["pass"])

    def test_audit_gate(self):
        m = build.build(self.brief, "nocturne", os.path.join(self.d, "aud"), do_audit=True)
        self.assertTrue(m["ok"], m["gates"])
        self.assertIsNotNone(m["gates"]["l1"])
        self.assertEqual(m["gates"]["l1"]["p1"], 0)

    def test_cli_build(self):
        out = os.path.join(self.d, "cli")
        rc = cli.main(["build", "--brief", BRIEF, "--world", "docs", "--out-dir", out])
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.exists(os.path.join(out, "docs.manifest.json")))


if __name__ == "__main__":
    unittest.main()
