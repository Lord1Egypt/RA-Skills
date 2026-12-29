# -*- coding: utf-8 -*-
"""H1 同标准回归：4 个 CLI 脚本的非有限数输入拒绝与干净基线不变。

2026-12-29 第一档回归：hw-dfm-release dfm_check / ipc356_check / impedance_readme / rulepack_engine。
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


def strict_json_loads(s):
    def _bad(tok):
        raise ValueError("non-RFC8259 constant: " + tok)
    return json.loads(s, parse_constant=_bad)


def write_tmp(name, text):
    fd, path = tempfile.mkstemp(suffix=name)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


class TestNonFiniteGuard(unittest.TestCase):
    """裸 NaN/Infinity 常量与 1e999 指数溢出必须被拒：不吐 Traceback、rc=2、stdout 为严格 JSON。"""

    def _assert_rejected(self, r, label):
        with self.subTest(label=label):
            self.assertNotIn("Traceback", r.stderr, r.stderr[:400])
            self.assertNotIn("Traceback", r.stdout, r.stdout[:400])
            self.assertEqual(r.returncode, 2, "rc=%d out=%s err=%s" % (r.returncode, r.stdout[:300], r.stderr[:300]))
            # 有的脚本错误走 stdout、有的走 stderr（rulepack_engine），两者取其一
            payload = (r.stdout.strip() or r.stderr.strip())
            d = strict_json_loads(payload)
            # 各脚本错误字段风格不同：error / message / detail
            self.assertTrue(any(k in d for k in ("error", "message", "detail")), d)
            self.assertIn("E_NONFINITE_INPUT", json.dumps(d, ensure_ascii=False))

    def _assert_baseline_ok(self, r, label):
        with self.subTest(label=label):
            self.assertNotIn("Traceback", r.stderr, r.stderr[:400])
            self.assertEqual(r.returncode, 0, "rc=%d out=%s err=%s" % (r.returncode, r.stdout[:300], r.stderr[:300]))
            strict_json_loads(r.stdout)

    def test_panel_nonfinite_rejected(self):
        for tok in ("NaN", "Infinity", "-Infinity", "1e999"):
            p = write_tmp("_panel.json", '{"boardW":%s,"boardH":50}' % tok)
            try:
                r = run_script("scripts/dfm_check.py", ["panel", p])
                self._assert_rejected(r, "panel boardW=%s" % tok)
            finally:
                os.remove(p)

    def test_stencil_cli_nonfinite_rejected(self):
        for tok in ("nan", "inf", "-inf", "1e999"):
            r = run_script("scripts/dfm_check.py",
                           ["stencil", "--mode", "area-ratio", "--pad-l=%s" % tok,
                            "--pad-w=1", "--stencil-t=0.12"])
            self._assert_rejected(r, "stencil --pad-l=%s" % tok)

    def test_ipc_pins_nonfinite_rejected(self):
        for tok in ("NaN", "Infinity", "1e999"):
            p = write_tmp("_pins.json", '{"pins":{"R1.1":"NET_A"},"tol":%s}' % tok)
            try:
                r = run_script("scripts/ipc356_check.py",
                               ["nets", "--ipc", "examples/ipc_sample_clean.d356", "--pins", p])
                self._assert_rejected(r, "ipc pins tol=%s" % tok)
            finally:
                os.remove(p)

    def test_impedance_spec_nonfinite_rejected(self):
        for tok in ("NaN", "Infinity", "1e999"):
            p = write_tmp("_imp.json", '{"impedances":[{"ohms":%s,"layer":"L1"}]}' % tok)
            try:
                r = run_script("scripts/impedance_readme.py", ["--spec", p])
                self._assert_rejected(r, "impedance ohms=%s" % tok)
            finally:
                os.remove(p)

    def test_rulepack_measurements_nonfinite_rejected(self):
        for tok in ("NaN", "Infinity", "1e999"):
            p = write_tmp("_meas.json", '{"measurements":{"m1":%s}}' % tok)
            try:
                r = run_script("scripts/rulepack_engine.py",
                               ["eval", "--pack", "examples/rulepack_demo_pack.json",
                                "--measurements", p])
                self._assert_rejected(r, "rulepack meas=%s" % tok)
            finally:
                os.remove(p)

    def test_clean_baselines_unchanged(self):
        r = run_script("scripts/ipc356_check.py",
                       ["nets", "--ipc", "examples/ipc_sample_clean.d356",
                        "--pins", "examples/ipc_pins_clean.json"])
        self.assertNotIn("Traceback", r.stderr, r.stderr[:400])
        self.assertEqual(r.returncode, 0, r.stdout[:300])
        strict_json_loads(r.stdout)
        r2 = run_script("scripts/impedance_readme.py", ["--spec", "examples/impedance_clean.json"])
        self.assertNotIn("Traceback", r2.stderr, r2.stderr[:400])
        self.assertEqual(r2.returncode, 0, r2.stdout[:300])
        strict_json_loads(r2.stdout)


if __name__ == "__main__":
    unittest.main()
