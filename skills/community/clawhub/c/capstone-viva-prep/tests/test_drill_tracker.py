#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""drill_tracker.py 回归测试（纯标准库 unittest，零第三方依赖）。"""
import atexit
import io
import shutil
import stat
import time
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))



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
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import drill_tracker as dt  # noqa: E402


def run_main(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = dt.main(argv)
    return rc, out.getvalue(), err.getvalue()


class DrillTrackerTest(unittest.TestCase):
    def setUp(self):
        # 整个测试进程共用一个 tests/ 下的临时目录（进程退出时带重试统一清理，不写系统临时目录）
        self.dir = _TEST_TMP_DIR

    def tearDown(self):
        pass  # 统一在进程退出时清理（避免 Windows 文件句柄瞬时占用导致逐用例静默残留）

    def _csv(self, name, rows, header="题号,轮次,结论,证据,没埋雷\n"):
        p = os.path.join(self.dir, name)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(header + "\n".join(rows) + ("\n" if rows else ""))
        return p

    def test_demo_pool_and_exit_semantics(self):
        rc, out, err = run_main(["--demo", "--lang", "zh"])
        self.assertEqual(rc, 0, out + err)
        self.assertIn("Q2", out)
        # JSON 结构核对
        rc_j, out_j, _ = run_main(["--demo", "--lang", "zh", "--format", "json"])
        d = json.loads(out_j)
        self.assertEqual(d["pool"], ["Q2"], d["pool"])
        q1 = next(q for q in d["questions"] if q["qid"] == "Q1")
        self.assertFalse(q1["inPool"])
        self.assertEqual(q1["clearedExits"], 1)
        self.assertIn("exit_cleared", q1["events"])
        self.assertIn("streak_reset", q1["events"])  # Q1 第3轮 3,4,4 曾打断连续达标
        q2 = next(q for q in d["questions"] if q["qid"] == "Q2")
        self.assertTrue(q2["inPool"])  # Q2 第3轮 (2,4,4) 均分 3.33 但轴分 2 入池
        # --fail-if-pool 开关
        self.assertEqual(run_main(["--demo", "--fail-if-pool"])[0], 1)

    def test_exact_thresholds_and_axis_rules(self):
        # (3,3,3) 精确均值 3.0 且最低轴 3 → 不入池；(2,4,4) 均分 3.33 但最低轴 2 → 入池
        p = self._csv("t1.csv", ["Q1,1,3,3,3", "Q2,1,2,4,4"])
        rep = dt.compute(dt.parse_log(p, "zh"), "zh")
        self.assertEqual(rep["pool"], ["Q2"], rep["pool"])
        # 在池后 (3,5,5) 均分 4.33 但最低轴 3（未达「无轴 <=3」）→ 不能出池、连续计数清零
        p2 = self._csv("t2.csv", [
            "Q1,1,2,2,2",       # 入池
            "Q1,2,4,4,4",       # 达标第 1 次
            "Q1,3,3,5,5",       # 均值 4.33 但轴 3 → 不清池且清零连续计数
            "Q1,4,4,4,4",       # 达标第 1 次（重新计）
            "Q1,5,5,4,4",       # 达标第 2 次 → 出池
        ])
        rep2 = dt.compute(dt.parse_log(p2, "zh"), "zh")
        q1 = rep2["questions"][0]
        self.assertFalse(q1["inPool"])
        self.assertEqual(q1["clearedExits"], 1)
        self.assertEqual(q1["events"].count("streak_reset"), 1)
        # 入池门槛以精确总分为准：4+2+3=9 均值恰为 3.0，但含轴 2 → 仍入池
        p3 = self._csv("t3.csv", ["Q1,1,4,2,3"])
        self.assertEqual(dt.compute(dt.parse_log(p3, "zh"), "zh")["pool"], ["Q1"])

    def test_add_appends_atomically_and_rejects_bad_input(self):
        p = os.path.join(self.dir, "append.csv")
        rc1, _o, _e = run_main([p, "--add", "Q7", "--round", "1", "--scores", "2,3,4"])
        self.assertEqual(rc1, 0)
        self.assertTrue(os.path.exists(p))
        before = open(p, "rb").read()
        # 非法分数：拒绝且不改动原文件字节
        rc_bad, _ob, eb = run_main([p, "--add", "Q7", "--round", "2", "--scores", "6,4,4"])
        self.assertEqual(rc_bad, 2)
        self.assertNotIn("Traceback", eb)
        self.assertEqual(open(p, "rb").read(), before)
        # 合法追加后进入复练池判定
        rc2, out2, _ = run_main([p, "--add", "Q7", "--round", "2", "--scores", "4,4,5"])
        self.assertEqual(rc2, 0, out2)
        # 禁止把 --add 写到随包默认 demo 文件上
        rc_d, _od, _ = run_main(["--demo", "--add", "Q9", "--round", "1", "--scores", "4,4,4"])
        self.assertEqual(rc_d, 2)
        self.assertFalse(os.path.exists(p + ".tmp"))

    def test_duplicate_round_last_wins_warn(self):
        p = self._csv("dup.csv", [
            "Q1,1,2,2,2",   # 首次记录会入池
            "Q1,1,5,4,4",   # 更正同一轮成绩（取最后一条）→ 不入池
        ])
        rc, out, _ = run_main([p, "--lang", "zh"])
        self.assertEqual(rc, 0, out)
        self.assertIn("DUP_ROUND", out)
        self.assertIn("不在池", out)
        self.assertEqual(run_main([p, "--strict"])[0], 1)

    def test_input_errors_rc2_no_traceback(self):
        rc, _o, e = run_main([os.path.join(self.dir, "none.csv")])
        self.assertEqual(rc, 2)
        self.assertNotIn("Traceback", e)
        # 缺列
        p_no = self._csv("badhead.csv", ["Q1,1,4,4"], header="题号,轮次,结论,证据\n")
        self.assertEqual(run_main([p_no])[0], 2)
        # 分数非整数/越界
        for bad in ("Q1,1,4.5,4,4", "Q1,0,4,4,4", "Q1,1,abc,4,4"):
            pb = self._csv("badrow.csv", [bad])
            rcb, _o, eb = run_main([pb])
            self.assertEqual(rcb, 2, bad)
            self.assertNotIn("Traceback", eb)
        # 非 csv 扩展
        ptxt = os.path.join(self.dir, "x.md")
        open(ptxt, "w", encoding="utf-8").write("Q1,1,4,4,4\n")
        self.assertEqual(run_main([ptxt])[0], 2)

    def test_en_output_pure_english(self):
        p_en = os.path.join(os.path.dirname(ROOT), "..", "..", "intl", "capstone-viva-prep", "examples", "demo_drill_history.csv")
        rc, out, _ = run_main(["--demo", "--lang", "en"])
        self.assertEqual(rc, 0, out)
        self.assertIn("Re-drill", out)
        self.assertIn("Current re-drill pool", out)
        self.assertNotRegex(out, r"[一-龥]")
        if os.path.isfile(p_en):
            # 国际版英文 CSV 表头同样被识别
            rows = dt.parse_log(p_en, "en")
            self.assertEqual(len(rows), 10)
        # 英文 DUP_ROUND 消息也不含中文
        pd = self._csv("dup_en.csv", ["Q1,1,2,2,2", "Q1,1,3,3,3"])
        out_e = run_main([pd, "--lang", "en"])[1]
        self.assertIn("DUP_ROUND", out_e)
        self.assertNotRegex(out_e, r"[一-龥]")


    def test_from_refs_markdown_and_add_loop(self):
        import zipfile as _zf
        md = """# Report

## Introduction
Prior calibration work is widely adopted [1]. Sensor drift is discussed in [2,3].
More context on humidity bias appears here [2].

## References
[1] Smith J. Calibration of humidity sensors[J]. Sensors, 2021.
[2] Jones A. Drift compensation methods[J]. IEEE Sensors, 2022.
[3] Lee B. Humidity bias review[J]. Measurement, 2023.
[4] Ghost C. Uncited bibliography entry[J]. Local Journal, 2019.
"""
        mp = os.path.join(self.dir, "paper.md")
        with open(mp, "w", encoding="utf-8", newline="\n") as f:
            f.write(md)
        rc, out, _ = run_main(["--from-refs", mp, "--lang", "en"])
        self.assertEqual(rc, 0, out)
        self.assertIn("LIT-4", out)
        self.assertIn("Prior calibration work is widely adopted [1].", out)
        self.assertNotRegex(out, r"[一-龥]")

        rj = run_main(["--from-refs", mp, "--lang", "en", "--format", "json"])
        data = json.loads(rj[1])
        self.assertEqual(data["total"], 4)
        self.assertEqual(data["notCitedInBody"], 1)

        # docx variant
        xp = os.path.join(self.dir, "paper.docx")
        doc_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                   '<w:p><w:r><w:t>Background uses prior art [1].</w:t></w:r></w:p>'
                   '<w:p><w:r><w:t>References</w:t></w:r></w:p>'
                   '<w:p><w:r><w:t>[1] Smith J. Calibration study, 2021.</w:t></w:r></w:p>'
                   '</w:body></w:document>').encode("utf-8")
        with _zf.ZipFile(xp, "w") as zf:
            zf.writestr("word/document.xml", doc_xml)
        rx, outx, _ = run_main(["--from-refs", xp, "--lang", "zh"])
        self.assertEqual(rx, 0, outx)
        self.assertIn("Background uses prior art [1].", outx)

        # loop into drill CSV via --add LIT-1
        csvp = os.path.join(self.dir, "drill_log.csv")
        ra, _oa, ea = run_main([csvp, "--add", "LIT-1", "--round", "1", "--scores", "2,3,4", "--lang", "en"])
        self.assertEqual(ra, 0, ea)
        rp, outp, _ = run_main([csvp, "--lang", "en"])
        self.assertEqual(rp, 0)
        self.assertIn("LIT-1", outp)  # in pool since min axis 2

    def test_from_refs_errors_rc2(self):
        self.assertEqual(run_main(["--from-refs", os.path.join(self.dir, "no.md")])[0], 2)
        empty_md = os.path.join(self.dir, "no_refs.md")
        with open(empty_md, "w", encoding="utf-8") as f:
            f.write("Just some body text without bibliography.\n")
        self.assertEqual(run_main(["--from-refs", empty_md])[0], 2)
        self.assertEqual(run_main(["--from-refs", empty_md, "--add", "Q1"])[0], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
