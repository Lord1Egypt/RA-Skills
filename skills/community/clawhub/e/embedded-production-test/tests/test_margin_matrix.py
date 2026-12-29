# -*- coding: utf-8 -*-
"""margin_matrix.py 温压拉偏/老化矩阵生成测试（阶段 10 WP-05 D）。"""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.normpath(os.path.join(HERE, "..", "scripts", "margin_matrix.py"))
sys.path.insert(0, os.path.dirname(SCRIPT))
import margin_matrix as MM  # noqa: E402


class TestMarginMatrix(unittest.TestCase):
    def test_nom_mode_auto_range_9_corners(self):
        a = MM.build_parser().parse_args([
            "--v-nom", "12", "--v-tol-pct", "10", "--t-min", "-40", "--t-max", "85",
            "--burn-hours", "96", "--burn-temp", "60", "--burn-load", "80% 额定负载"])
        self.assertEqual(MM.validate_args(a), [])
        r = MM.build_matrix(a)
        self.assertEqual(r["voltageRange"]["min"], 10.8)
        self.assertEqual(r["voltageRange"]["max"], 13.2)
        self.assertEqual(r["cornerCount"], 9)
        self.assertEqual(r["conditionCount"], 27)
        self.assertEqual(r["riskLabel"], "Read-Only / Headless")

    def test_burn_hours_truncation_rejected(self):
        # 复刻「要求 4h 被砍成 0.5h」场景：指定 --min-burn-hours 4 --burn-hours 0.5 必须拦下
        r = self.run_cli("--v-nom", "5", "--t-min", "0", "--t-max", "60",
                         "--burn-hours", "0.5", "--min-burn-hours", "4",
                         "--burn-temp", "40", "--burn-load", "满载")
        self.assertEqual(r.returncode, 2)
        self.assertIn("MM-BURN-HOURS-BELOW-MIN", r.stderr)

    def test_burn_temp_outside_corners_and_load_blank_rejected(self):
        r = self.run_cli("--v-min", "4.5", "--v-max", "5.5", "--t-min", "-20", "--t-max", "70",
                         "--burn-hours", "24", "--burn-temp", "95", "--burn-load", "   ")
        self.assertEqual(r.returncode, 2)
        self.assertIn("MM-BURN-TEMP-OUTSIDE-CORNER", r.stderr)
        self.assertIn("MM-BURN-LOAD-EMPTY", r.stderr)

    def test_inverted_ranges_and_missing_required_rc2(self):
        r = self.run_cli("--v-min", "6", "--v-max", "5", "--t-min", "70", "--t-max", "-20",
                         "--burn-hours", "10", "--burn-temp", "25", "--burn-load", "半载")
        self.assertEqual(r.returncode, 2)
        self.assertIn("MM-V-RANGE-INVERTED", r.stderr)
        self.assertIn("MM-T-RANGE-INVERTED", r.stderr)
        # 漏 --burn-load
        r2 = self.run_cli("--v-nom", "5", "--t-min", "0", "--t-max", "50", "--burn-hours", "8", "--burn-temp", "25")
        self.assertEqual(r2.returncode, 2)

    def test_files_written_and_risklabel_changes_and_unverified_present(self):
        with tempfile.TemporaryDirectory() as td:
            md = os.path.join(td, "m.md")
            js = os.path.join(td, "m.json")
            r = self.run_cli("--v-min", "11.4", "--v-max", "12.6", "--t-min", "0", "--t-max", "50",
                             "--burn-hours", "24", "--burn-temp", "45", "--burn-load", "额定",
                             "-o", md, "--json-out", js)
            self.assertEqual(r.returncode, 0, r.stderr)
            d = json.loads(r.stdout)
            self.assertEqual(d["riskLabel"], "Local-File-Write")
            self.assertTrue(os.path.getsize(md) > 100)
            saved = json.load(io.open(js, encoding="utf-8"))
            # 未给 --v-source/--t-source，必须如实进 unverified
            self.assertEqual(len(saved["unverified"]), 2)

    def test_selftest_rc0(self):
        r = self.run_cli("--selftest")
        self.assertEqual(r.returncode, 0, r.stderr)

    @staticmethod
    def run_cli(*args):
        return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
