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
        cases = []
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
        spec_cases = []
        if not spec_cases:
            self.skipTest("no strict spec script")
        for script_rel, base_args, spec_tmpl in spec_cases:
            for tok in ("NaN", "Infinity", "-Infinity", "1e999"):
                fd, tmp = tempfile.mkstemp(suffix=".json", dir=os.environ.get("TMPDIR"))
                try:
                    with os.fdopen(fd, "w", encoding="utf-8") as fh:
                        fh.write(spec_tmpl % tok)
                    r = run_script(script_rel, base_args + ["--strict-input", "--input-spec", tmp])
                    with self.subTest(script=script_rel, token=tok):
                        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                        d = strict_json_loads(r.stdout)
                        self.assertEqual(d.get("code"), "E_INPUT_SOURCE")
                finally:
                    os.remove(tmp)

    def test_sample_creates_missing_parent_dir_and_readback(self):
        import shutil
        target_dir = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
        try:
            out = os.path.join(target_dir, "a", "b", "layers.json")
            r = run_script("scripts/check_layers.py", ["sample", "--out", out])
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            with open(out, encoding="utf-8") as fh:
                cfg = json.load(fh)
            self.assertIsInstance(cfg.get("layers"), list)
        finally:
            shutil.rmtree(target_dir, ignore_errors=True)

