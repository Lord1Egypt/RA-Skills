# -*- coding: utf-8 -*-
"""spec_lint.py 规则与 CLI 退出码测试。"""
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import spec_lint  # noqa: E402

SCRIPT = os.path.join(ROOT, "scripts", "spec_lint.py")
VALID_EXAMPLE = os.path.join(ROOT, "examples", "valid_spec.json")


def base_spec():
    return {
        "project": "unit-test",
        "params": [
            {"name": "vin", "role": "voltage", "min": 9, "max": 16, "unit": "V", "source": "spec p3"},
            {"name": "iout", "role": "current", "min": 0.1, "max": 3, "unit": "A", "source": "spec p3"},
            {"name": "ta", "role": "temperature", "min": -40, "max": 85, "unit": "degC", "source": "spec p4"},
        ],
    }


class TestSpecLintRules(unittest.TestCase):
    def test_valid_minimal_returns_pass_with_unverified_for_optional_roles(self):
        r = spec_lint.lint_spec(base_spec())
        self.assertEqual(r["errorCount"], 0)
        self.assertEqual(r["status"], "PASS_WITH_UNVERIFIED")
        self.assertEqual(len(r["unverified"]), 2)

    def test_inverted_range_caught(self):
        d = base_spec()
        d["params"][0]["min"] = 18
        r = spec_lint.lint_spec(d)
        self.assertTrue(any(e["code"] == "SPC-RANGE-INVERTED" for e in r["errors"]))

    def test_nominal_outside_range_caught_and_bool_min_rejected(self):
        d = base_spec()
        d["params"][0]["nom"] = 24
        d["params"][1]["max"] = True  # bool 不得当 1 用
        r = spec_lint.lint_spec(d)
        codes = {e["code"] for e in r["errors"]}
        self.assertIn("SPC-NOMINAL-OUTSIDE-RANGE", codes)
        self.assertIn("SPC-INCOMPLETE-TRIPLE", codes)

    def test_missing_source_or_unit_caught(self):
        d = base_spec()
        d["params"][0]["source"] = ""
        del d["params"][1]["unit"]
        r = spec_lint.lint_spec(d)
        self.assertEqual(sum(1 for e in r["errors"] if e["code"] == "SPC-INCOMPLETE-TRIPLE"), 2)

    def test_duplicate_name_and_missing_required_role(self):
        d = base_spec()
        d["params"][2]["name"] = "vin"  # 温度参数与 vin 重名（三角色仍在）
        r = spec_lint.lint_spec(d)
        self.assertIn("SPC-DUPLICATE-PARAM", {e["code"] for e in r["errors"]})

        d2 = base_spec()
        d2["params"] = d2["params"][:2]  # 删除 temperature 角色参数
        r2 = spec_lint.lint_spec(d2)
        self.assertIn("SPC-REQUIRED-ROLE-MISSING", {e["code"] for e in r2["errors"]})

    def test_unit_role_mismatch_and_ambiguous_mohm_rejected(self):
        d = base_spec()
        d["params"][1]["unit"] = "mohm"  # mΩ/MΩ 歧义拼写既不在角色单位集也须拒绝
        r = spec_lint.lint_spec(d)
        self.assertTrue(any(e["code"] == "SPC-UNIT-ROLE-MISMATCH" for e in r["errors"]))

    def test_unexpected_role_recorded_unverified_not_silently_verified(self):
        d = base_spec()
        d["params"][0]["role"] = "mystery"
        r = spec_lint.lint_spec(d)
        self.assertTrue(any("mystery" in u for u in r["unverified"]))


class TestSpecLintCLI(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, encoding="utf-8")

    def test_cli_example_valid_rc0(self):
        p = self.run_cli("check", "--spec", VALID_EXAMPLE)
        self.assertEqual(p.returncode, 0, p.stderr)
        d = json.loads(p.stdout)
        self.assertEqual(d["status"], "PASS")
        self.assertEqual(d["riskLabel"], "Read-Only / Headless")

    def test_cli_bad_spec_rc1_and_out_risklabel_write(self):
        with tempfile.TemporaryDirectory() as td:
            bp = os.path.join(td, "bad.json")
            op = os.path.join(td, "rep.json")
            bad = base_spec()
            bad["params"][0]["min"] = 99
            io.open(bp, "w", encoding="utf-8").write(json.dumps(bad))
            p = self.run_cli("check", "--spec", bp, "--out", op)
            self.assertEqual(p.returncode, 1)
            saved = json.load(io.open(op, encoding="utf-8"))
            self.assertEqual(saved["status"], "FAIL")
            self.assertEqual(saved["riskLabel"], "Local-File-Write")

    def test_cli_missing_file_or_bad_json_rc2_and_no_cmd_rc2(self):
        self.assertEqual(self.run_cli("check", "--spec", "no_such_file_xyz.json").returncode, 2)
        self.assertEqual(self.run_cli().returncode, 2)
        with tempfile.TemporaryDirectory() as td:
            bp = os.path.join(td, "broken.json")
            io.open(bp, "w", encoding="utf-8").write("{not json")
            self.assertEqual(self.run_cli("check", "--spec", bp).returncode, 2)
        p = self.run_cli("check", "--spec", "x")  # 顶层非对象另测
        # 构造顶层数组 JSON
        with tempfile.TemporaryDirectory() as td:
            ap = os.path.join(td, "arr.json")
            io.open(ap, "w", encoding="utf-8").write("[1,2]")
            self.assertEqual(self.run_cli("check", "--spec", ap).returncode, 2)

    def test_cli_selftest_rc0(self):
        p = self.run_cli("--selftest")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("SELFTEST PASS", p.stdout)


if __name__ == "__main__":
    unittest.main()
