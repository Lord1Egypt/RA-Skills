#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Unit tests for brief_check.py (stdlib only, temp files inside tests/)."""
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
import brief_check as bc


def _cleanup_tmp():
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


_TMP_ROOT = tempfile.mkdtemp(prefix="_ut_", dir=HERE)
atexit.register(_cleanup_tmp)


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = bc.main(argv)
    return code, out.getvalue(), err.getvalue()


class BriefCheckTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="bf_", dir=_TMP_ROOT)

    def _write(self, name, text):
        p = os.path.join(self.dir, name)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        return p

    def test_ledger_demo_exit_codes_and_json(self):
        rc, out, _ = run_cli(["--ledger-demo", "--format", "json"])
        self.assertEqual(rc, 0, out)
        self.assertEqual(json.loads(out)["risk"]["level"], "green")
        rc2, out2, _ = run_cli(["--ledger-demo", "red", "--format", "json"])
        self.assertEqual(rc2, 1, out2)
        self.assertEqual(json.loads(out2)["risk"]["level"], "red")
        rc3, out3, _ = run_cli(["--ledger-demo", "red", "--fail-on", "none", "--format", "json"])
        self.assertEqual(rc3, 0, out3)
        self.assertEqual(json.loads(out3)["summary"]["fail"], 0)
        rc4, out4, _ = run_cli(["--ledger-demo", "--lang", "en", "--format", "json"])
        self.assertEqual(rc4, 0)
        self.assertEqual(json.loads(out4)["risk"]["level"], "green")

    def test_ledger_yellow_orange_thresholds(self):
        h = "日期,关卡,承诺事项,截止日,状态,验收物,核心\n"
        y = self._write("y.csv", h + "2026-03-20,3,调试传感器,2026-03-22,未完成,,是\n")
        rc, out, _ = run_cli(["--ledger", y, "--today", "2026-04-01", "--defense", "2026-06-01", "--format", "json"])
        self.assertEqual(rc, 0, out)
        self.assertEqual(json.loads(out)["risk"]["level"], "yellow")
        o = self._write("o.csv", h + "2026-03-10,3,调试传感器,2026-03-17,未完成,,是\n")
        rc2, out2, _ = run_cli(["--ledger", o, "--today", "2026-04-01", "--defense", "2026-06-01", "--format", "json"])
        self.assertEqual(rc2, 0, out2)
        self.assertEqual(json.loads(out2)["risk"]["level"], "orange")
        rc3, _, _ = run_cli(["--ledger", o, "--today", "2026-04-01", "--defense", "2026-06-01", "--fail-on", "orange"])
        self.assertEqual(rc3, 1)

    def test_ledger_consecutive_missed_skips_future_inprogress(self):
        h = "日期,关卡,承诺事项,截止日,状态,验收物,核心\n"
        body = (h + "2026-03-15,3,完成A模块,2026-03-20,未完成,,是\n"
                + "2026-03-20,3,完成B模块,2026-03-24,未完成,,是\n"
                + "2026-03-28,3,下周做C模块,2026-04-10,进行中,,否\n")
        p = self._write("c.csv", body)
        rc, out, _ = run_cli(["--ledger", p, "--today", "2026-04-01", "--defense", "2026-06-01", "--format", "json"])
        self.assertEqual(rc, 0, out)
        r = json.loads(out)["risk"]
        self.assertEqual(r["consecutiveMissed"], 2)
        self.assertEqual(r["maxDelayDays"], 12)  # 12<=14 so yellow alone, orange via consec>=2
        self.assertEqual(r["level"], "orange")

    def test_ledger_evidence_missing_downgrades_done_and_red(self):
        h = "日期,关卡,承诺事项,截止日,状态,验收物,核心\n"
        p = self._write("ev.csv", h + "2026-03-20,3,跑通核心控制闭环,2026-03-25,已完成,,是\n")
        rc, out, _ = run_cli(["--ledger", p, "--today", "2026-04-01", "--defense", "2026-05-01", "--format", "json"])
        self.assertEqual(rc, 1, out)
        d = json.loads(out)
        self.assertIn("LEDGER_EVIDENCE_MISSING", out)
        self.assertTrue(d["risk"]["coreUnfinished"])
        self.assertEqual(d["risk"]["level"], "red")
        self.assertEqual(d["stats"]["effectiveDone"], 0)

    def test_ledger_markdown_and_core_flag(self):
        md = ("| 承诺事项 | 状态 | 截止日 |\n|---|---|---|\n"
              "| 写文献综述 | 未完成 | 2026-03-20 |\n")
        p = self._write("m.md", md)
        rc, out, _ = run_cli(["--ledger", p, "--today", "2026-04-01", "--defense", "2026-04-15", "--core-unfinished", "--format", "json"])
        self.assertEqual(rc, 1, out)
        self.assertEqual(json.loads(out)["risk"]["level"], "red")

    def test_ledger_input_errors_rc2_no_traceback(self):
        rc, _o, err = run_cli(["--ledger", os.path.join(self.dir, "missing.csv")])
        self.assertEqual(rc, 2)
        self.assertNotIn("Traceback", err)
        p = self._write("ok.csv", "承诺事项,截止日,状态\n任务A,2026-03-20,未完成\n")
        rc2, _o2, err2 = run_cli(["--ledger", p, "--today", "not-a-date"])
        self.assertEqual(rc2, 2)
        self.assertNotIn("Traceback", err2)
        empty = self._write("empty.csv", "承诺事项,截止日,状态\n")
        rc3, _o3, err3 = run_cli(["--ledger", empty])
        self.assertEqual(rc3, 2)
        self.assertNotIn("Traceback", err3)

    def test_demo_passes_and_json_structure(self):
        c, out, _ = run_cli(["--demo", "--lang", "zh"])
        self.assertEqual(c, 0, out)
        self.assertIn("WARN 0", out)
        cj, outj, _ = run_cli(["--demo", "--lang", "en", "--format", "json"])
        self.assertEqual(cj, 0, outj)
        d = json.loads(outj)
        self.assertEqual(d["summary"]["gaps"], 0)
        self.assertGreaterEqual(d["summary"]["total"], 4)

    def test_english_gap_detection_and_strict_rc(self):
        brief = self._write("brief_en.md", (
            "1. Students must submit a project proposal by week 4.\n"
            "2. The system shall include unit testing and evaluation metrics.\n"
            "3. The final report must cite no fewer than 25 references.\n"
        ))
        # plan mentions proposal + testing, but completely omits references/25
        plan = self._write("plan_en.md", (
            "We will submit the project proposal early. We will carry out unit testing and evaluation metrics."
        ))
        c, out, _ = run_cli([brief, "--plan", plan, "--lang", "en"])
        self.assertEqual(c, 0, out)  # default WARN does not fail
        self.assertIn("BRIEF_PLAN_GAP", out)
        self.assertIn("25", out)
        self.assertEqual(run_cli([brief, "--plan", plan, "--lang", "en", "--strict"])[0], 1)
        self.assertNotRegex(out, r"[一-龥]")

    def test_list_only_without_plan_and_docx_input(self):
        brief = self._write("b.md", "1. 学生必须提交开题报告。\n2. 论文参考文献不得少于 15 篇。\n")
        c, out, _ = run_cli([brief, "--lang", "zh"])
        self.assertEqual(c, 0, out)
        self.assertIn("B1", out)
        self.assertIn("未做计划对照", out)

        # synthetic .docx brief
        import zipfile
        xp = os.path.join(self.dir, "b.docx")
        xml_doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                   '<w:p><w:r><w:t>1. Students must submit a proposal by week 2.</w:t></w:r></w:p>'
                   '<w:p><w:r><w:t>2. The thesis shall be at least 8000 words.</w:t></w:r></w:p>'
                   '</w:body></w:document>').encode("utf-8")
        with zipfile.ZipFile(xp, "w") as zf:
            zf.writestr("word/document.xml", xml_doc)
        c2, out2, _ = run_cli([xp, "--lang", "en"])
        self.assertEqual(c2, 0, out2)
        self.assertIn("8000", out2)

    def test_errors_rc2_no_traceback(self):
        self.assertEqual(run_cli([os.path.join(self.dir, "missing.md")])[0], 2)
        empty_b = self._write("empty_b.md", "Hello world. This is a casual greeting with no requirements.\n")
        c, _o, err = run_cli([empty_b, "--lang", "en"])
        self.assertEqual(c, 2)
        self.assertIn("[ERROR]", err)
        self.assertNotIn("Traceback", err)


    def test_numeric_threshold_shortfall_vs_higher_target(self):
        brief = self._write("num_brief.md", "1. 毕业设计论文正文不得少于 15000 字。\n")
        # plan promises 5000 chars (below minimum, and never repeats 15000)
        p_low = self._write("plan_low.md", "论文写作计划：论文正文写 5000 字左右。")
        c, out, _ = run_cli([brief, "--plan", p_low, "--lang", "zh", "--format", "json"])
        self.assertEqual(c, 0, out)
        d = json.loads(out)
        self.assertEqual(d["summary"]["gaps"], 1, d)
        # text mode carries dedicated code
        _c2, out_t, _ = run_cli([brief, "--plan", p_low, "--lang", "zh"])
        self.assertIn("BRIEF_NUM_SHORTFALL", out_t)

        # plan promises 18000 chars without quoting 15000 -> meets min threshold
        p_high = self._write("plan_high.md", "论文写作计划：毕业论文正文预计完成 18000 字。")
        c3, out3, _ = run_cli([brief, "--plan", p_high, "--lang", "zh"])
        self.assertEqual(c3, 0, out3)
        self.assertIn("WARN 0", out3)

        # English references minimum shortfall
        eb = self._write("eb.md", "3. The thesis must cite no fewer than 25 references.\n")
        ep_low = self._write("ep_low.md", "We will review references and include 5 references in the thesis report.")
        _ce, oe, _ = run_cli([eb, "--plan", ep_low, "--lang", "en"])
        self.assertIn("BRIEF_NUM_SHORTFALL", oe)
        self.assertNotRegex(oe, r"[一-龥]")


if __name__ == "__main__":
    unittest.main(verbosity=2)
