# -*- coding: utf-8 -*-
"""H1 同标准回归：非有限数输入拒绝、CSV 非有限分母不崩、严格 JSON 输出。

2026-12-29 第一档回归：hw-fa-8d fa8d_check.py。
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

    def test_8d_nonfinite_rejected(self):
        tpl = ('{"d1":{"members":["a"]},"d2":{"symptom":"x","occurredWhen":"y",'
               '"siteOrStage":"z","lotIds":["L1"]},"d4":{"rootCause":"r","evidence":["e"],'
               '"reproduced":true,"status":"confirmed","score":%s}}')
        for tok in ("NaN", "Infinity", "-Infinity", "1e999"):
            p = write_tmp("_8d.json", tpl % tok)
            try:
                r = run_script("scripts/fa8d_check.py", ["lint", "--report", p])
                self._assert_rejected(r, "8d score=%s" % tok)
            finally:
                os.remove(p)

    def test_cluster_shipped_nonfinite_no_crash(self):
        """shipped 列含 inf/nan 时不得抛 OverflowError 崩 Traceback，应转为 unverified 提示。"""
        p = write_tmp("_ret.csv",
                      "lot,failure_mode,component_ref,revision,shipped\n"
                      "L1,open,R1,A,inf\nL1,open,R1,A,100\nL2,short,C2,B,nan\n")
        try:
            r = run_script("scripts/fa8d_check.py", ["cluster", "--csv", p])
            self.assertNotIn("Traceback", r.stderr, r.stderr[:400])
            self.assertEqual(r.returncode, 0, r.stdout[:300])
            d = strict_json_loads(r.stdout)
            self.assertTrue(any("非有限数值" in u for u in d["unverified"]), d["unverified"])
        finally:
            os.remove(p)

    def test_valid_8d_baseline_unchanged(self):
        r = run_script("scripts/fa8d_check.py", ["lint", "--report", "examples/valid_8d.json"])
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn(r.returncode, (0, 1), r.stdout[:300])
        strict_json_loads(r.stdout)


if __name__ == "__main__":
    unittest.main()
