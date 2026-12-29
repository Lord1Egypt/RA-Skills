# -*- coding: utf-8 -*-
"""fa8d_check.py lint/cluster 规则与 CLI 测试。"""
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
import fa8d_check  # noqa: E402

SCRIPT = os.path.join(ROOT, "scripts", "fa8d_check.py")
VALID_8D = os.path.join(ROOT, "examples", "valid_8d.json")
SAMPLE_CSV = os.path.join(ROOT, "examples", "field_returns.csv")


def good_8d():
    return {
        "d1": {"members": ["FA工程师", "质量工程师"]},
        "d2": {"symptom": "电机启动瞬间过流保护", "occurredWhen": "低温 -15℃ 冷启动", "siteOrStage": "整机厂终检", "lotIds": ["LOT-2611A"]},
        "d3": {"containmentEffective": True},
        "d4": {"rootCause": "驱动电阻低温特性漂移", "evidence": ["低温箱曲线对比", "替换 A/B 交叉验证"],
               "reproduced": True, "status": "confirmed"},
        "d5": {"actions": ["换用低温系数更小的电阻型号"]},
        "d6": {"implemented": True},
        "d7": {"preventiveActions": ["低温 corner 纳入选型核对"]},
        "d8": {"closureApprover": "质量经理"},
    }


class TestFa8dLint(unittest.TestCase):
    def test_good_report_complete_structural_only(self):
        r = fa8d_check.lint_report(good_8d())
        self.assertEqual(r["status"], "COMPLETE_STRUCTURAL_ONLY")
        self.assertIn("不等于根因已物理证实", r["scopeNote"])

    def test_confirmed_without_reproduction_caught(self):
        d = good_8d()
        d["d4"]["reproduced"] = False
        r = fa8d_check.lint_report(d)
        self.assertEqual(r["status"], "FAIL")
        self.assertTrue(any(e["code"] == "FA8D-ROOT-UNPROVEN" for e in r["errors"]))

    def test_hypothesis_status_goes_to_unverified_not_fake_pass(self):
        d = good_8d()
        d["d4"]["status"] = "hypothesis"
        d["d4"]["reproduced"] = False
        r = fa8d_check.lint_report(d)
        self.assertEqual(r["errorCount"], 0)
        self.assertEqual(r["status"], "INCOMPLETE_UNVERIFIED")

    def test_missing_section_and_empty_lots_caught(self):
        d = good_8d()
        del d["d5"]
        d["d2"]["lotIds"] = []
        r = fa8d_check.lint_report(d)
        codes = {e["code"] for e in r["errors"]}
        self.assertIn("FA8D-SECTION-MISSING", codes)
        self.assertIn("FA8D-LOT-TRACE-MISSING", codes)

    def test_d7_missing_prevention_and_owner_fails(self):
        d = good_8d()
        d["d7"] = {}
        r = fa8d_check.lint_report(d)
        self.assertTrue(any(e["code"] == "FA8D-D7-PREVENTION-MISSING" for e in r["errors"]))


class TestFa8dCluster(unittest.TestCase):
    def test_pareto_and_candidate_lots_threshold(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "r.csv")
            io.open(p, "w", encoding="utf-8").write(
                "lot,failure_mode,component_ref,revision,shipped\n"
                "L1,桥连,U1,B,100\nL1,桥连,U1,B,100\nL2,桥连,U1,B,100\n"
                "L3,虚焊,C5,A,100\n")
            # 注：shipped 按行重复给出时会累加行分母；测试显式验证本工具逐行累加口径并写进文档
            r = fa8d_check.cluster_csv(p, min_lot_count=2)
            self.assertEqual(r["totalRecords"], 4)
            self.assertEqual(r["failureModePareto"][0]["mode"], "桥连")
            self.assertEqual(r["failureModePareto"][0]["share"], 0.75)
            self.assertEqual(len(r["candidateLotClusters"]), 1)
            self.assertEqual(r["candidateLotClusters"][0]["lot"], "L1")

    def test_missing_shipped_column_unverified_and_bad_header_valueerror(self):
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "r.csv")
            io.open(p, "w", encoding="utf-8").write("lot,failure_mode\nL1,开路\n")
            r = fa8d_check.cluster_csv(p)
            self.assertIsNone(r["totalShippedIfProvided"])
            self.assertTrue(r["unverified"])
            bad = os.path.join(td, "bad.csv")
            io.open(bad, "w", encoding="utf-8").write("lot,remark\nL1,x\n")
            with self.assertRaises(ValueError):
                fa8d_check.cluster_csv(bad)


class TestFa8dCLI(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, encoding="utf-8")

    def test_cli_lint_and_cluster_examples(self):
        p = self.run_cli("lint", "--report", VALID_8D)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn(json.loads(p.stdout)["status"], ("COMPLETE_STRUCTURAL_ONLY", "INCOMPLETE_UNVERIFIED"))
        c = self.run_cli("cluster", "--csv", SAMPLE_CSV, "--min-lot-count", "2")
        self.assertEqual(c.returncode, 0, c.stderr)
        self.assertEqual(json.loads(c.stdout)["riskLabel"], "Read-Only / Headless")

    def test_cli_rc1_on_lint_error_and_rc2_on_missing(self):
        with tempfile.TemporaryDirectory() as td:
            bp = os.path.join(td, "bad.json")
            d = good_8d()
            d["d4"]["reproduced"] = False
            io.open(bp, "w", encoding="utf-8").write(json.dumps(d, ensure_ascii=False))
            self.assertEqual(self.run_cli("lint", "--report", bp).returncode, 1)
        self.assertEqual(self.run_cli("lint", "--report", "missing_x.json").returncode, 2)
        self.assertEqual(self.run_cli().returncode, 2)

    def test_selftest_rc0(self):
        self.assertEqual(self.run_cli("--selftest").returncode, 0)


if __name__ == "__main__":
    unittest.main()
