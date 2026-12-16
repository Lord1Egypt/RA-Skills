# -*- coding: utf-8 -*-
"""test_v04300 — 0.43 DTCG 2025.10:
tokens 导出 .dtcg.json(语义组/别名/类型),tokencheck 校验通过;
非法 color 值/别名缺失/别名循环全部拒绝。"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
PF = os.path.join(ROOT, "scripts", "palette_forge.py")
TMP = tempfile.mkdtemp(prefix="t430_")
PAL = "01161E,124559,598392,AEC3B0,EFF6E0"


def run(*args):
    return subprocess.run([sys.executable, PF] + list(args), capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


class TestDTCG(unittest.TestCase):
    def test_export_and_validate(self):
        out = os.path.join(TMP, "tok")
        r = run("tokens", "--palette", PAL, "--out", out)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        p = out + ".dtcg.json"
        self.assertTrue(os.path.exists(p), os.listdir(TMP))
        d = json.load(open(p, encoding="utf-8"))
        self.assertEqual(d["color"]["$type"], "color")
        self.assertEqual(d["color"]["bg"]["$value"]["colorSpace"], "srgb")
        self.assertEqual(d["space"]["base"]["$value"], {"value": 8.0, "unit": "px"})
        self.assertEqual(d["motion"]["duration"]["fast"]["$value"], {"value": 150.0, "unit": "ms"})
        self.assertEqual(len(d["motion"]["easing"]["ease-out"]["$value"]), 4)
        self.assertEqual(d["semantic"]["bg"]["$value"], "{color.bg}")
        c = run("tokencheck", p)
        self.assertEqual(c.returncode, 0, c.stdout + c.stderr)
        self.assertIn("[OK]", c.stdout)

    def _check_bad(self, obj):
        p = os.path.join(TMP, "bad.json")
        json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        return run("tokencheck", p)

    def test_bad_color_value(self):
        r = self._check_bad({"color": {"$type": "color", "x": {"$value": "not-a-color"}}})
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("color 值", r.stdout)

    def test_missing_alias(self):
        r = self._check_bad({"a": {"$type": "color", "x": {"$value": "{a.nope}"}}})
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("别名目标不存在", r.stdout)

    def test_alias_cycle(self):
        r = self._check_bad({"a": {"$type": "color",
                                   "x": {"$value": "{a.y}"},
                                   "y": {"$value": "{a.x}"}}})
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("别名循环", r.stdout)


if __name__ == "__main__":
    unittest.main()
