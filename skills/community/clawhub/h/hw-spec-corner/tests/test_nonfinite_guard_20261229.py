# -*- coding: utf-8 -*-
"""H1 同标准回归：非有限数（NaN/Infinity/1e999）输入拒绝、严格 RFC8259 JSON 输出、不吐 Traceback。

2026-12-29 第一档回归：hw-spec-corner spec_lint.py。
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

    def test_spec_nonfinite_rejected(self):
        base = ('{"params":['
                '{"name":"vin","role":"voltage","min":%s,"max":32,"unit":"V","source":"s"},'
                '{"name":"i","role":"current","min":0,"max":1,"unit":"A","source":"s"},'
                '{"name":"t","role":"temperature","min":-20,"max":70,"unit":"degC","source":"s"}]}')
        for tok in ("NaN", "Infinity", "-Infinity", "1e999"):
            p = write_tmp("_spec.json", base % tok)
            try:
                r = run_script("scripts/spec_lint.py", ["check", "--spec", p])
                self._assert_rejected(r, "spec min=%s" % tok)
            finally:
                os.remove(p)

    def test_valid_spec_baseline_unchanged(self):
        r = run_script("scripts/spec_lint.py", ["check", "--spec", "examples/valid_spec.json"])
        self._assert_baseline_ok(r, "valid_spec")
        d = strict_json_loads(r.stdout)
        self.assertEqual(d["errorCount"], 0)


if __name__ == "__main__":
    unittest.main()
