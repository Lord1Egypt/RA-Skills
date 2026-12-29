# -*- coding: utf-8 -*-
"""M1 同标准回归：--strict 使 unverified 未判定项退出码为 1，默认行为不变。

2026-12-29 第一档：hw-fa-8d fa8d_check.py 补 --strict（任意位置可用）。
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def run_script(script_rel, args):
    return subprocess.run(
        [sys.executable, script_rel] + list(args),
        cwd=SKILL_DIR, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


class TestStrictExitCode(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(SKILL_DIR, "examples", "valid_8d.json"), encoding="utf-8") as fh:
            data = json.load(fh)
        data["d8"] = {}
        fd, self.report = tempfile.mkstemp(suffix="_unv.json")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)

    def tearDown(self):
        os.remove(self.report)

    def test_default_keeps_zero(self):
        r = run_script("scripts/fa8d_check.py", ["lint", "--report", self.report])
        self.assertEqual(r.returncode, 0, r.stdout[:300])
        d = json.loads(r.stdout)
        self.assertEqual(d["status"], "INCOMPLETE_UNVERIFIED")
        self.assertTrue(d["unverified"])

    def test_strict_after_subcommand(self):
        r = run_script("scripts/fa8d_check.py", ["lint", "--report", self.report, "--strict"])
        self.assertEqual(r.returncode, 1, r.stdout[:300])

    def test_strict_before_subcommand(self):
        r = run_script("scripts/fa8d_check.py", ["--strict", "lint", "--report", self.report])
        self.assertEqual(r.returncode, 1, r.stdout[:300])

    def test_cluster_strict(self):
        p = os.path.join(SKILL_DIR, "examples", "field_returns.csv")
        r0 = run_script("scripts/fa8d_check.py", ["cluster", "--csv", p])
        r1 = run_script("scripts/fa8d_check.py", ["cluster", "--csv", p, "--strict"])
        d0 = json.loads(r0.stdout)
        self.assertEqual(r0.returncode, 0, r0.stdout[:300])
        if d0.get("unverified"):
            self.assertEqual(r1.returncode, 1, r1.stdout[:300])


if __name__ == "__main__":
    unittest.main()
