# -*- coding: utf-8 -*-
"""M1 同标准回归：--strict 使 unverified 未判定项退出码为 1，默认行为不变。

2026-12-29 第一档：hw-spec-corner spec_lint.py 补 --strict。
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
        spec = {"params": [
            {"name": "vin", "role": "voltage", "min": 18, "max": 32, "unit": "V", "source": "s"},
            {"name": "i", "role": "current", "min": 0, "max": 1, "unit": "A", "source": "s"},
            {"name": "t", "role": "temperature", "min": -20, "max": 70, "unit": "degC", "source": "s"},
        ]}
        fd, self.spec = tempfile.mkstemp(suffix="_unv.json")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(spec, fh, ensure_ascii=False)

    def tearDown(self):
        os.remove(self.spec)

    def test_default_keeps_zero(self):
        r = run_script("scripts/spec_lint.py", ["check", "--spec", self.spec])
        self.assertEqual(r.returncode, 0, r.stdout[:300])
        d = json.loads(r.stdout)
        self.assertEqual(d["status"], "PASS_WITH_UNVERIFIED")
        self.assertTrue(d["unverified"])

    def test_strict_after_subcommand(self):
        r = run_script("scripts/spec_lint.py", ["check", "--spec", self.spec, "--strict"])
        self.assertEqual(r.returncode, 1, r.stdout[:300])

    def test_strict_before_subcommand(self):
        r = run_script("scripts/spec_lint.py", ["--strict", "check", "--spec", self.spec])
        self.assertEqual(r.returncode, 1, r.stdout[:300])

    def test_strict_does_not_change_errors(self):
        bad = {"params": [
            {"name": "vin", "role": "voltage", "min": 40, "max": 32, "unit": "V", "source": "s"},
            {"name": "i", "role": "current", "min": 0, "max": 1, "unit": "A", "source": "s"},
            {"name": "t", "role": "temperature", "min": -20, "max": 70, "unit": "degC", "source": "s"},
        ]}
        fd, p = tempfile.mkstemp(suffix="_bad.json")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(bad, fh, ensure_ascii=False)
        try:
            for extra in ([], ["--strict"]):
                r = run_script("scripts/spec_lint.py", ["check", "--spec", p] + extra)
                self.assertEqual(r.returncode, 1, "extra=%s out=%s" % (extra, r.stdout[:200]))
        finally:
            os.remove(p)


if __name__ == "__main__":
    unittest.main()
