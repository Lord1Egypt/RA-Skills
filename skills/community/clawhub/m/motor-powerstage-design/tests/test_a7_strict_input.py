# -*- coding: utf-8 -*-
"""A7 strict-input 与 A15 --risk-label 测试（默认用法零变化 + 正反拒绝分支）。"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(SKILL_DIR, 'scripts/powerstage_calc.py')
STRICT_ARGS = ['--calc', 'brake-resistor']
DEFAULT_ARGS = ['--calc', 'brake-resistor', '--vdc', '48', '--pmax', '200']
BARE_ARGS = ['--esr', '0.05']
EX_SPEC = os.path.join("examples", "a7_input_spec.json")
PID_STDERR = False


def run_cli(base_args, extra):
    return subprocess.run([sys.executable, SCRIPT] + list(base_args) + list(extra),
                          cwd=SKILL_DIR, capture_output=True, text=True, encoding="utf-8")


def write_tmp(obj):
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8",
                                    dir=os.environ.get("TMPDIR") or None)
    try:
        json.dump(obj, f, ensure_ascii=False)
        return f.name
    finally:
        f.close()


class TestA7StrictInput(unittest.TestCase):
    def test_strict_positive_with_example_spec_passes(self):
        r = run_cli(STRICT_ARGS, ["--strict-input", "--input-spec", EX_SPEC])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        if PID_STDERR:
            self.assertIn("inputsWithSource", r.stderr)
        else:
            d = json.loads(r.stdout)
            self.assertIn("inputsWithSource", d)

    def test_default_without_new_flags_has_no_added_json_keys(self):
        r = run_cli(DEFAULT_ARGS, [])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(r.stderr.count("a7Provenance"), 0)
        if not PID_STDERR:
            self.assertNotIn("inputsWithSource", json.loads(r.stdout))
            self.assertNotIn("riskLabel", json.loads(r.stdout))

    def test_strict_rejects_bare_numeric_flag_exit2(self):
        r = run_cli(STRICT_ARGS, list(BARE_ARGS) + ["--strict-input"])
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("E_INPUT_SOURCE", r.stdout)

    def test_spec_missing_unit_or_source_rejected(self):
        base = json.load(open(os.path.join(SKILL_DIR, EX_SPEC), encoding="utf-8"))
        k0 = sorted(base.keys())[0]
        for field in ("unit", "source"):
            bad = {k: dict(v) for k, v in base.items()}
            bad[k0][field] = "  "
            tmp = write_tmp(bad)
            try:
                r = run_cli(STRICT_ARGS, ["--input-spec", tmp])
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertIn("E_INPUT_SOURCE", r.stdout)
            finally:
                os.remove(tmp)

    def test_spec_bool_value_rejected(self):
        base = json.load(open(os.path.join(SKILL_DIR, EX_SPEC), encoding="utf-8"))
        k0 = sorted(base.keys())[0]
        bad = {k0: {"value": True, "unit": "V", "source": "x"}}
        tmp = write_tmp(bad)
        try:
            r = run_cli(STRICT_ARGS, ["--input-spec", tmp])
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        finally:
            os.remove(tmp)

    def test_risk_label_opt_in_only(self):
        r = run_cli(DEFAULT_ARGS, ["--risk-label"])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        if PID_STDERR:
            self.assertIn("riskLabel", r.stderr)
        else:
            self.assertIn("riskLabel", json.loads(r.stdout))


if __name__ == "__main__":
    unittest.main()


def test_abbreviated_numeric_option_rejected():
    """前缀缩写（--dv 代 --dv-allow）曾可绕过 strict-input 的选项名精确匹配，现应被 argparse 拒绝。"""
    r = run_cli(['--calc', 'bus-cap'],
                ['--dv', '0.5', '--esr', '0.1', '--i-ripple', '3', '--freq', '20000'])
    assert r.returncode == 2, "abbreviated option not rejected: rc=%s out=%s err=%s" % (
        r.returncode, r.stdout, r.stderr)
    rs = run_cli(['--calc', 'brake-resistor'],
                 ['--strict-input', '--input-spec', EX_SPEC, '--vd', '48'])
    assert rs.returncode == 2, "abbreviated option in strict mode not rejected: rc=%s" % rs.returncode



def test_strict_rejects_same_name_bare_override():
    """Deep-audit regression: bare CLI override of an existing JSON key must NOT be silently ignored."""
    skill_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    script_path = SCRIPT if os.path.isabs(SCRIPT) else os.path.join(skill_dir, SCRIPT)
    spec_obj = json.load(open(os.path.join(skill_dir, EX_SPEC), encoding="utf-8"))
    num_key = next((k for k, v in spec_obj.items() if isinstance(v, dict) and isinstance(v.get("value"), (int, float)) and not isinstance(v.get("value"), bool)), None)
    assert num_key is not None, "example spec should contain a scalar numeric key"
    bad_val = float(spec_obj[num_key]["value"]) + 999.0
    bad_str = str(int(bad_val)) if bad_val == int(bad_val) else str(bad_val)
    help_r = subprocess.run([sys.executable, script_path, "--help"], cwd=skill_dir, capture_output=True, text=True, encoding="utf-8")
    candidates = re.findall(r"--[a-z0-9][a-z0-9-]*", help_r.stdout)
    target_opt = next((o for o in candidates if o.lstrip("-").replace("-", "_") == num_key), "--" + num_key.replace("_", "-"))
    r = subprocess.run([sys.executable, script_path] + list(STRICT_ARGS) + ["--strict-input", "--input-spec", EX_SPEC, target_opt, bad_str],
                       cwd=skill_dir, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 2, "same-name bare override was not rejected: rc=%s out=%s err=%s" % (r.returncode, r.stdout, r.stderr)
    assert "E_INPUT_SOURCE" in (r.stdout + r.stderr), (r.stdout, r.stderr)
