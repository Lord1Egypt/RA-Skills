# -*- coding: utf-8 -*-
"""M1 同标准回归：--strict 使未判定项（REVISION_REQUIRED / 宽泛未确认 / 待复核命中）退出码为 1。

2026-12-29 第一档：hw-errata-check errata_check.py 补 --strict（任意位置可用）。
"""
import json
import os
import subprocess
import sys
import unittest

SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def run_script(script_rel, args):
    return subprocess.run(
        [sys.executable, script_rel] + list(args),
        cwd=SKILL_DIR, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


class TestStrictExitCode(unittest.TestCase):
    def test_query_no_rev_default_zero(self):
        r = run_script("scripts/errata_check.py", ["query", "--chip", "ESP32-C6"])
        self.assertEqual(r.returncode, 0, r.stdout[:300])
        d = json.loads(r.stdout)
        self.assertTrue(d.get("revisionRequired"))

    def test_query_strict_after(self):
        r = run_script("scripts/errata_check.py", ["query", "--chip", "ESP32-C6", "--strict"])
        self.assertEqual(r.returncode, 1, r.stdout[:300])

    def test_query_strict_before(self):
        r = run_script("scripts/errata_check.py", ["--strict", "query", "--chip", "ESP32-C6"])
        self.assertEqual(r.returncode, 1, r.stdout[:300])

    def test_scan_strict(self):
        code = os.path.join(SKILL_DIR, "examples", "esp32p4_crypto.c")
        if not os.path.isfile(code):
            self.skipTest("examples/esp32p4_crypto.c 不存在")
        r0 = run_script("scripts/errata_check.py", ["scan", "--code", code, "--chip", "ESP32-C6", "--rev", "1"])
        r1 = run_script("scripts/errata_check.py",
                        ["scan", "--code", code, "--chip", "ESP32-C6", "--rev", "1", "--strict"])
        d0 = json.loads(r0.stdout)
        self.assertEqual(r0.returncode, 0, r0.stdout[:300])
        if d0.get("hits"):
            self.assertEqual(r1.returncode, 1, r1.stdout[:300])


if __name__ == "__main__":
    unittest.main()
