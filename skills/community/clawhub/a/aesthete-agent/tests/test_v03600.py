# -*- coding: utf-8 -*-
"""test_v03600 — 0.36.0 回归:narrate --golden(黄金默认值双语+实测对照)。"""
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SCRIPTS = os.path.join(ROOT, "scripts")
ENGINE = os.path.join(SCRIPTS, "palette_forge.py")
PAL = "01161E,124559,598392,AEC3B0,EFF6E0"
sys.path.insert(0, SCRIPTS)

import narrate_kit  # noqa: E402


def run(args):
    return subprocess.run([sys.executable, ENGINE] + args, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


class TestGoldenNarrate(unittest.TestCase):
    def test_golden_section_content(self):
        rep = {"gates": {"contrast": {"best": "16.68:1", "pass": True}}, "score": "18/20"}
        zh, en = narrate_kit.golden_section(rep)
        joined = "\n".join(zh + en)
        for key in ("2.5×min", "正文 1.7", "text-autospace", "-0.011em",
                    "APCA Lc≥60/90", "color-mix", "150/300/600ms"):
            self.assertIn(key, joined, key)
        self.assertIn("16.68:1", zh[-1])       # 实测对照取自 report
        self.assertIn("16.68:1", en[-1])

    def test_cli_golden_flag(self):
        r = run(["narrate", "--palette", PAL, "--golden", "--name", "回归"])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("黄金默认值", r.stdout)
        self.assertIn("Golden defaults", r.stdout)

    def test_without_flag_unchanged(self):
        r = run(["narrate", "--palette", PAL, "--name", "回归"])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("黄金默认值", r.stdout)   # 默认不追加(兼容旧输出)


if __name__ == "__main__":
    unittest.main()
