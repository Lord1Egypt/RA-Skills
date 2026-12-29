# -*- coding: utf-8 -*-
"""H1/H2 回归：非有限数（NaN/Infinity）输入拒绝、严格 RFC8259 JSON 输出、极端输入不吐 Traceback。"""
import json
import math
import os
import subprocess
import sys
import tempfile
import unittest

SKILL_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def run_script(script_rel, args):
    return subprocess.run(
        [sys.executable, script_rel] + list(args),
        cwd=SKILL_DIR, capture_output=True, text=True, encoding="utf-8",
        errors="replace",
    )


def strict_json_loads(s):
    def _bad(tok):
        raise ValueError("non-RFC8259 constant: " + tok)
    return json.loads(s, parse_constant=_bad)


class TestNonFiniteGuard(unittest.TestCase):
    def test_cases(self):
        cases = [['scripts/timing.py', ['uart', '--pclk', 'nan', '--baud', '115200'], False], ['scripts/timing.py', ['uart', '--pclk', 'inf', '--baud', '115200'], False]]
        for script_rel, args, must_be_json_err in cases:
            r = run_script(script_rel, args)
            with self.subTest(script=script_rel, args=args):
                self.assertNotIn("Traceback", r.stderr)
                self.assertNotIn("Traceback", r.stdout)
                self.assertNotEqual(r.returncode, 0, r.stdout[:200])
                if must_be_json_err:
                    d = strict_json_loads(r.stdout)
                    self.assertIn("error", d)

    def test_strict_spec_rejects_nonfinite_tokens(self):
        spec_cases = [['scripts/timing.py', ['--format', 'json', 'uart'], '{"pclk": {"value": %s, "unit": "Hz", "source": "t"}, "baud": {"value": 115200, "unit": "baud", "source": "t"}}']]
        if not spec_cases:
            self.skipTest("no strict spec script")
        for script_rel, base_args, spec_tmpl in spec_cases:
            for tok in ("NaN", "Infinity", "-Infinity", "1e999"):
                fd, tmp = tempfile.mkstemp(suffix=".json", dir=os.environ.get("TMPDIR"))
                try:
                    with os.fdopen(fd, "w", encoding="utf-8") as fh:
                        fh.write(spec_tmpl % tok)
                    r = run_script(script_rel, ["--strict-input", "--input-spec", tmp] + base_args if "timing.py" in script_rel else base_args + ["--strict-input", "--input-spec", tmp])
                    with self.subTest(script=script_rel, token=tok):
                        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                        d = strict_json_loads(r.stdout)
                        self.assertEqual(d.get("code"), "E_INPUT_SOURCE")
                finally:
                    os.remove(tmp)

    def test_fpga_i2c_doc_example_works_and_wrong_unit_blocked(self):
        ok = run_script("scripts/timing.py", ["fpga-i2c", "--clk", "50", "--clk-div", "250", "--rate", "100000"])
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertIn("1e+05 Hz", ok.stdout)
        bad = run_script("scripts/timing.py", ["fpga-i2c", "--clk", "50000000", "--clk-div", "250", "--rate", "100000"])
        self.assertEqual(bad.returncode, 2)

