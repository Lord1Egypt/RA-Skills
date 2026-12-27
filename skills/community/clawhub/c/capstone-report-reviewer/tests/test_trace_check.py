#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""trace_check.py unit tests (stdlib unittest; temp files kept inside tests/ and cleaned on exit)."""
import atexit
import io
import json
import os
import shutil
import stat
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout, redirect_stderr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import trace_check as tc


def _cleanup_test_tmp():
    # 清理 tests/ 下本次及历史遗留的所有 _ut_ 目录（Windows 文件锁/扫描瞬时占用时退避重试）
    import stat as _stat
    for _attempt in range(20):
        names = [d for d in os.listdir(HERE) if d.startswith("_ut_") and os.path.isdir(os.path.join(HERE, d))]
        if not names:
            return
        for nm in names:
            d = os.path.join(HERE, nm)
            def _onerr(func, p, _e):
                try:
                    os.chmod(p, _stat.S_IWRITE)
                    func(p)
                except OSError:
                    pass
            try:
                shutil.rmtree(d, onerror=_onerr)
            except OSError:
                pass
        if not any(d.startswith("_ut_") for d in os.listdir(HERE)):
            return
        time.sleep(0.2)


_TEST_TMP_DIR = tempfile.mkdtemp(prefix="_ut_", dir=HERE)
atexit.register(_cleanup_test_tmp)


def run_main(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = tc.main(argv)
    return rc, out.getvalue(), err.getvalue()


class TraceCheckTest(unittest.TestCase):
    def setUp(self):
        self.dir = _TEST_TMP_DIR

    def _write(self, name, text):
        p = os.path.join(self.dir, name)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        return p

    def test_demo_clean_rc0(self):
        rc, out, _ = run_main(["--demo", "--lang", "zh"])
        self.assertEqual(rc, 0, out)
        self.assertIn("FAIL 0", out)
        self.assertIn("100.0%", out)
        rc_e, out_e, _ = run_main(["--demo", "--lang", "en"])
        self.assertEqual(rc_e, 0, out_e)
        self.assertNotRegex(out_e, r"[一-龥]")

    def test_issues_csv_detects_all_rules(self):
        p = os.path.join(os.path.dirname(HERE), "examples", "demo_trace_issues.csv")
        rc, out, _ = run_main([p, "--lang", "en"])
        self.assertEqual(rc, 1, out)
        for code in ("TARGET_MISS", "MUST_NO_MEASURED", "SCOPE_CREEP_MUST", "WONT_EXECUTED"):
            self.assertIn(code, out, out)
        self.assertNotRegex(out, r"[一-龥]")

    def test_markdown_table_and_unit_conversion(self):
        md = """| 需求编号 | 优先级 | 目标值 | 实测值 | 测试用例 | 来源 |
|---|---|---|---|---|---|
| FR-1 | 必须 | <=0.2 s | 150 ms | TC-1 | proposal |
| FR-2 | 必须 | >=95% | 96% | TC-2 | proposal |
"""
        p = self._write("trace.md", md)
        rc, out, _ = run_main([p, "--lang", "zh"])
        self.assertEqual(rc, 0, out)  # 150ms <= 0.2s via ms->s scale, 96% >= 95%
        self.assertIn("Must 达成率：2/2（100.0%）", out)
        self.assertNotIn("UNIT_MISMATCH", out)
        self.assertNotIn("[FAIL]", out)

    def test_strict_warn_and_error_rc2(self):
        md = "ID,Priority,Measured\nFR-1,Must,95%\n"  # missing TestCase -> WARN only
        p = self._write("warn.csv", md)
        self.assertEqual(run_main([p, "--lang", "en"])[0], 0)
        self.assertEqual(run_main([p, "--lang", "en", "--strict"])[0], 1)
        bad_h = self._write("bad.csv", "A,B\n1,2\n")
        self.assertEqual(run_main([bad_h])[0], 2)
        self.assertEqual(run_main([os.path.join(self.dir, "nonexistent.csv")])[0], 2)

    def test_json_format_and_out_atomic(self):
        outp = os.path.join(self.dir, "trace_report.json")
        rc, _out, _ = run_main(["--demo", "--lang", "en", "--format", "json", "--out", outp])
        self.assertEqual(rc, 0)
        with open(outp, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["summary"]["mustOk"], 3)
        self.assertEqual(data["summary"]["mustTotal"], 3)


    def test_export_baseline_and_keywords_column(self):
        import csv as _csv
        csv_p = os.path.join(self.dir, "bl_trace.csv")
        with open(csv_p, "w", encoding="utf-8", newline="") as f:
            w = _csv.writer(f, lineterminator="\n")
            w.writerow(["ID", "Priority", "Requirement", "Keywords", "Target", "Measured", "TestCase", "Source"])
            w.writerow(["R1", "Must", "Very long requirement description exceeding sixteen chars", "转速稳态误差;steady-state speed error", ">=2h", "2.5h", "TC1", "task-book"])
            w.writerow(["R2", "Won't", "Mobile app", "app", ">=1", "1", "", "proposal"])
            w.writerow(["R3", "Should", "非数字目标", "custom", "良好", "良好", "", "proposal"])
        bp = os.path.join(self.dir, "exported_baseline.json")
        rc, out, err = run_main([csv_p, "--export-baseline", bp, "--lang", "en"])
        self.assertEqual(rc, 0, out + err)
        with open(bp, encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual(d["schema"], "capstone-metric-baseline/v1")
        ids = [x["id"] for x in d["items"]]
        self.assertEqual(ids, ["R1"])
        it = d["items"][0]
        self.assertEqual(it["op"], ">=")
        self.assertAlmostEqual(it["target"], 2.0)
        self.assertEqual(it["unit"], "h")
        self.assertIn("steady-state speed error", it["keywords"])
        # JSON report also embeds baseline for single-file handoff
        rc2, out2, _ = run_main([csv_p, "--format", "json", "--lang", "en"])
        self.assertEqual(rc2, 0)
        self.assertIn("baseline", json.loads(out2))
        # invalid export path (directory collision) returns rc=2 cleanly without traceback
        bad_dir = os.path.join(self.dir, "dir_as_out")
        os.makedirs(bad_dir, exist_ok=True)
        rc3, _o, e3 = run_main([csv_p, "--export-baseline", bad_dir])
        self.assertEqual(rc3, 2)
        self.assertNotIn("Traceback", e3)

if __name__ == "__main__":
    unittest.main(verbosity=2)
