#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""deck_check.py 回归测试（纯标准库 unittest）。

运行：python tests/test_deck_check.py
"""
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
import deck_check as dc  # noqa: E402

DEMO = os.path.join(ROOT, "examples", "demo_deck_outline.md")


def run_main(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = dc.main(argv)
    return rc, out.getvalue(), err.getvalue()


TABLE_TMPL = """| 页码 | 内容 | 时间 | 要点 |
|------|------|------|------|
{rows}
"""


class DeckCheckTest(unittest.TestCase):
    def setUp(self):
        # 整个测试进程共用一个 tests/ 下的临时目录（进程退出时带重试统一清理，不写系统临时目录）
        self.dir = _TEST_TMP_DIR

    def tearDown(self):
        pass  # 统一在进程退出时清理（避免 Windows 文件句柄瞬时占用导致逐用例静默残留）

    def _deck(self, rows):
        p = os.path.join(self.dir, "deck.md")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(TABLE_TMPL.format(rows="\n".join(rows)))
        return p

    def test_untimed_backup_and_qa_exempt(self):
        rows = [
            "| 1 | 研究背景 | 60s | 项目背景与意义 |",
            "| 2 | 方案设计 | 60s | 系统总体方案 |",
            "| 3 | 系统测试与演示 | 120s | 实测误差 3% 数据曲线 |",
            "| 4 | 总结与展望 | 60s | 工作总结 |",
            "| 11 | 致谢与 Q&A |  | 感谢聆听 |",
            "| 12 | Backup 参数明细 |  | " + "补充对比参数与实验条件说明，" * 12 + " |",
        ]
        p = self._deck(rows)
        rc, out, err = run_main([p, "--format", "json", "--lang", "zh"])
        self.assertEqual(rc, 0, out + err)
        d = json.loads(out)
        f = d["files"][0]
        self.assertEqual(f["untimedSlides"], [11, 12])
        codes = [i["code"] for i in f["issues"]]
        self.assertNotIn("SLIDE_NO_TIME", codes)
        self.assertNotIn("SLIDE_TEXT", codes)
        self.assertIn("BACKUP_SLIDES", codes)
        self.assertEqual(d["summary"]["fail"], 0)

    def test_explicitly_timed_backup_counts_total_not_td_numerator(self):
        base = [
            "| 1 | 研究背景 | 60s | 背景 |",
            "| 2 | 方案设计 | 60s | 方案 |",
            "| 3 | 系统测试与演示 | 120s | 实测误差 3% |",
            "| 4 | 总结 | 60s | 总结 |",
        ]
        p_no = self._deck(base + ["| 11 | Q&A |  | 问答 |"])
        rc1, out1, _ = run_main([p_no, "--format", "json"])
        self.assertEqual(rc1, 0, out1)
        self.assertNotIn("SHARE_LOW", [i["code"] for i in json.loads(out1)["files"][0]["issues"]])
        p_timed = self._deck(base + ["| 11 | Q&A | 60s | 问答 |"])
        rc2, out2, _ = run_main([p_timed, "--format", "json"])
        d2 = json.loads(out2)
        codes2 = [i["code"] for i in d2["files"][0]["issues"]]
        self.assertIn("SHARE_LOW", codes2)  # 360s total, 120s td -> 33.3% < 35%
        self.assertNotIn("SLIDE_NO_TIME", codes2)

    def test_backup_slides_param_and_invalid_rc2(self):
        rows = [
            "| 1 | 背景 | 60s | 背景 |",
            "| 2 | 测试演示 | 120s | 测试 |",
            "| 3 | 总结 | 60s | 总结 |",
            "| 11 | 补充参数表 |  | 数据明细 |",
        ]
        p = self._deck(rows)
        rc, out, _ = run_main([p, "--backup-slides", "11", "--format", "json"])
        self.assertEqual(rc, 0, out)
        self.assertEqual(json.loads(out)["files"][0]["untimedSlides"], [11])
        rc2, _o, err = run_main([p, "--backup-slides", "abc"])
        self.assertEqual(rc2, 2)
        self.assertNotIn("Traceback", err)

    def test_backup_slide_metric_conflict_still_checked(self):
        rows = [
            "| 1 | 方案 | 60s | 实测误差 2% |",
            "| 2 | 测试与演示 | 120s | 测试数据 |",
            "| 3 | 总结 | 60s | 小结 |",
            "| 11 | Backup 指标明细 |  | 补充条件误差 5% |",
        ]
        p = self._deck(rows)
        rc, out, _ = run_main([p, "--format", "json"])
        self.assertEqual(rc, 0, out)
        codes = [i["code"] for i in json.loads(out)["files"][0]["issues"]]
        self.assertIn("DECK_SPEC_CONFLICT", codes)

    def test_timed_backup_with_test_keyword_not_in_td_numerator(self):
        base = [
            "| 1 | 背景 | 60s | 背景 |",
            "| 2 | 方案 | 60s | 方案 |",
            "| 3 | 测试演示 | 120s | 测试数据 |",
            "| 4 | 总结 | 60s | 总结 |",
        ]
        p_clean = self._deck(base + ["| 12 | 附录：测试结果汇总 |  | 补充表格 |"])
        rc1, out1, _ = run_main([p_clean, "--format", "json"])
        self.assertEqual(rc1, 0, out1)
        self.assertNotIn("SHARE_LOW", [i["code"] for i in json.loads(out1)["files"][0]["issues"]])
        p_timed = self._deck(base + ["| 12 | 附录：测试结果汇总 | 100s | 补充表格 |"])
        rc2, out2, _ = run_main([p_timed, "--format", "json"])
        self.assertEqual(rc2, 1, out2)  # total=400s, td must stay 120s -> 30% < 35%
        codes2 = [i["code"] for i in json.loads(out2)["files"][0]["issues"]]
        self.assertIn("SHARE_LOW", codes2)

    def test_demo_passes(self):
        rc, out, err = run_main(["--demo"])
        self.assertEqual(rc, 0, out + err)
        self.assertIn("FAIL 0", out)
        self.assertIn("43.6%", out)  # 240s / 550s = 43.636%

    def test_time_overflow_detected(self):
        p = self._deck(["| 1 | 背景 | 2min | x |", "| 2 | 系统测试 | 4min | y |", "| 3 | 实物演示 | 4min | z |"])
        # 2+4+4 = 10min，加一页超到 10m30s
        p2 = self._deck(["| 1 | 背景 | 2.5min | x |", "| 2 | 系统测试 | 4min | y |", "| 3 | 实物演示 | 4min | z |"])
        self.assertIsNotNone(p)
        rc, out, _ = run_main([p2])
        self.assertEqual(rc, 1)
        self.assertIn("TIME_OVERFLOW", out)

    def test_buffer_warn_and_strict(self):
        # 合计 590s（9m50s），未超 600s 但余量 <30s
        p = self._deck(["| 1 | 背景 | 150s | x |", "| 2 | 系统测试 | 120s | y |", "| 3 | 实物演示 | 320s | z |"])
        rc, out, _ = run_main([p])
        self.assertEqual(rc, 0)
        self.assertIn("TIME_TIGHT", out)
        rc_s, _, _ = run_main([p, "--strict"])
        self.assertEqual(rc_s, 1)

    def test_share_low_and_no_demo_switch(self):
        # 测试+演示只有 60s，总 300s = 20% <35%
        rows = ["| 1 | 背景 | 60s | x |", "| 2 | 硬件 | 60s | x |", "| 3 | 软件 | 60s | x |", "| 4 | 测试 | 40s | x |", "| 5 | 演示 | 20s | x |", "| 6 | 总结 | 60s | x |"]
        p = self._deck(rows)
        rc, out, _ = run_main([p])
        self.assertEqual(rc, 1)
        self.assertIn("SHARE_LOW", out)
        rc_nd, out2, _ = run_main([p, "--no-demo"])
        self.assertEqual(rc_nd, 0, out2)
        self.assertIn("SHARE_SKIP", out2)

    def test_missing_slide_time_fails(self):
        p = self._deck(["| 1 | 背景 | 60s | x |", "| 2 | 系统测试 | 待定 | y |"])
        rc, out, _ = run_main([p])
        self.assertEqual(rc, 1)
        self.assertIn("SLIDE_NO_TIME", out)

    def test_section_block_format_and_bullet_limit(self):
        md = """# 我的答辩

## Slide 1: Background
Time: 1min
- point one
- point two

## Slide 7: System Testing
Time: 4min
- a
- b
- c
- d
- e
- f
- g

## Slide 8: Live Demo
Time: 4min
- demo step
"""
        p = os.path.join(self.dir, "sec.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write(md)
        rc, out, _ = run_main([p, "--max-bullets", "5"])
        self.assertEqual(rc, 0, out)  # 只有 bullets WARN，rc=0
        self.assertIn("SLIDE_BULLETS", out)
        # 9 分钟总时长 <= 10 分钟，测试+演示 8/9 = 88.9% >=35%
        rc2, out2, _ = run_main([p, "--max-bullets", "8"])
        self.assertEqual(rc2, 0)
        self.assertNotIn("SLIDE_BULLETS", out2)

    def test_explicit_test_demo_slides(self):
        p = self._deck(["| 1 | 背景 | 100s | x |", "| 2 | 核心实现 | 100s | x |", "| 3 | 结果 | 100s | x |"])
        rc_auto, out_auto, _ = run_main([p])
        self.assertEqual(rc_auto, 1)  # 关键词识别只有「结果」不含测试/演示，td=0
        rc_exp, out_exp, _ = run_main([p, "--test-demo-slides", "2,3"])
        self.assertEqual(rc_exp, 0, out_exp)
        self.assertIn("66.7%", out_exp)

    def test_thesis_cross_check_warn_only(self):
        th = os.path.join(self.dir, "thesis.md")
        with open(th, "w", encoding="utf-8") as f:
            f.write("实测精度 ±0.5℃，电压 3.3V。\n")
        p = self._deck(["| 1 | 测试数据 | 60s | 精度 ±0.9℃，电压 3.3V |"])
        rc, out, _ = run_main([p, "--thesis", th])
        self.assertEqual(rc, 0)  # 0.9 不在论文中 → WARN 不阻断
        self.assertIn("THESIS_NUM_DIFF", out)
        self.assertIn("±0.9℃", out)
        self.assertNotIn("3.3V`", out)  # 3.3V 在论文中出现，不报

    def test_input_errors_rc2_no_traceback(self):
        rc, _o, e = run_main([os.path.join(self.dir, "missing.md")])
        self.assertEqual(rc, 2)
        self.assertNotIn("Traceback", e)
        bad = os.path.join(self.dir, "bad.md")
        with open(bad, "w", encoding="utf-8") as f:
            f.write("没有任何表格或幻灯片标题的普通散文。\n")
        rc, _o, e = run_main([bad])
        self.assertEqual(rc, 2)
        self.assertNotIn("Traceback", e)
        self.assertIn("[ERROR]", e)

    def test_json_out_and_en_lang(self):
        outp = os.path.join(self.dir, "out_r.json")
        rc, _o, _e = run_main(["--demo", "--lang", "en", "--format", "json", "--out", outp])
        self.assertEqual(rc, 0)
        with open(outp, encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual(d["summary"]["fail"], 0)


    def test_table_time_column_not_stolen_from_body(self):
        md = """| 页码 | 标题 | 要点 | 时长 |
|------|------|------|------|
| 1 | 系统方案 | 实测响应时间 2s，误差 ±1% | 60s |
| 2 | 系统测试 | 每组采样耗时 5s | 120s |
"""
        p = os.path.join(self.dir, "late_time.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write(md)
        slides = dc.parse_slides(dc.read_lines(p), "zh")
        self.assertEqual([s.seconds for s in slides], [60.0, 120.0], slides)
        self.assertIn("2s", slides[0].body)  # 正文里的 2s 不被吃掉

    def test_section_time_word_in_bullet_not_swallowed(self):
        md = """## Slide 1: 硬件方案
时间：60s
- 定时器采样时间设为 5s，连续采集 10 组

## Slide 2: 系统测试
Time: 120s
- 响应测试每组 30s
"""
        p = os.path.join(self.dir, "sec_time.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write(md)
        slides = dc.parse_slides(dc.read_lines(p), "zh")
        self.assertEqual([s.seconds for s in slides], [60.0, 120.0], slides)
        self.assertEqual(slides[0].bullets, 1)
        self.assertIn("5s", slides[0].body)
        md2 = md + "\n## Slide 3: 补充\n- 工作电压 5V，脉冲宽度 10s\n"
        with open(p, "w", encoding="utf-8") as f:
            f.write(md2)
        s3 = dc.parse_slides(dc.read_lines(p), "zh")[-1]
        self.assertIsNone(s3.seconds)  # 普通正文句里的 10s 不当页时长

    def test_deck_internal_metric_conflict_warn(self):
        md = """## Slide 3: 参数方案
Time: 40s
- 系统采样率 100 Hz

## Slide 7: 系统测试
Time: 120s
- 实测采样率 50 Hz

## Slide 8: 实物演示
Time: 120s
- 演示画面稳定
"""
        p = os.path.join(self.dir, "conflict.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write(md)
        rc, out, _ = run_main([p, "--lang", "zh"])
        self.assertEqual(rc, 0, out)  # WARN 不阻断
        self.assertIn("DECK_SPEC_CONFLICT", out)
        rc_s, _o, _ = run_main([p, "--strict"])
        self.assertEqual(rc_s, 1)
        md_ok = md.replace("50 Hz", "100 Hz")
        with open(p, "w", encoding="utf-8") as f:
            f.write(md_ok)
        self.assertNotIn("DECK_SPEC_CONFLICT", run_main([p, "--lang", "zh"])[1])

    def test_max_line_chars_optional(self):
        long_line = "这是一段特别长的演示说明文字用来测试单行拆行提醒是否只在显式开启参数后才触发"
        p = self._deck(["| 1 | 背景 | 60s | " + long_line + " |", "| 2 | 测试 | 60s | 短 |", "| 3 | 演示 | 120s | 短 |"])
        self.assertNotIn("SLIDE_LONG_LINE", run_main([p, "--lang", "zh"])[1])
        out = run_main([p, "--lang", "zh", "--max-line-chars", "20"])[1]
        self.assertIn("SLIDE_LONG_LINE", out)
        self.assertEqual(run_main([p, "--max-line-chars", "-1"])[0], 2)

    def test_deck_conflict_en_clean(self):
        md = """## Slide 3: Specs
Time: 40s
- Response time 2.0 s

## Slide 7: System Testing
Time: 120s
- Response time 3.5 s
"""
        p = os.path.join(self.dir, "en_conf.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write(md)
        rc, out, _ = run_main([p, "--lang", "en", "--no-demo"])
        self.assertEqual(rc, 0, out)
        self.assertIn("DECK_SPEC_CONFLICT", out)
        self.assertNotRegex(out, r"[一-龥]")


    def test_baseline_demo_and_missing_on_backup_slide(self):
        import json as _j
        ex = os.path.join(os.path.dirname(HERE), "examples")
        demo_md = os.path.join(ex, "demo_baseline_deck.md")
        demo_bl = os.path.join(ex, "demo_baseline.json")
        rc, out, _ = run_main([demo_md, "--baseline", demo_bl, "--format", "json", "--lang", "en"])
        self.assertEqual(rc, 0, out)
        b_iss = [i for i in _j.loads(out)["files"][0]["issues"] if i["code"].startswith("BASELINE_")]
        self.assertEqual([i["code"] for i in b_iss], ["BASELINE_SUMMARY"], b_iss)
        # omit overshoot from talk slides, place it on an untimed Backup slide -> no Must missing
        rows = [
            "| 1 | Background | 60s | Motor drive background |",
            "| 2 | System testing and demo | 180s | Speed error 1.6% and response time 420 ms |",
            "| 3 | Live demo | 120s | Live motor speed demo |",
            "| 4 | Summary | 60s | Summary of results |",
            "| 12 | Backup parameters |  | Overshoot 3.8% extra table |",
        ]
        p_ok = self._deck(rows)
        rc2, out2, _ = run_main([p_ok, "--baseline", demo_bl, "--format", "json", "--lang", "en"])
        codes2 = [i["code"] for i in _j.loads(out2)["files"][0]["issues"]]
        self.assertNotIn("BASELINE_MISSING", codes2, codes2)
        # same without backup slide -> Must missing WARN for overshoot
        p_miss = self._deck(rows[:-1])
        rc3, out3, _ = run_main([p_miss, "--baseline", demo_bl, "--format", "json", "--lang", "en"])
        self.assertEqual(rc3, 0)
        self.assertIn("BASELINE_MISSING", [i["code"] for i in _j.loads(out3)["files"][0]["issues"]])

    def test_baseline_threshold_cell_does_not_mask_measured(self):
        import json as _j
        csv_p = os.path.join(self.dir, "deck_trace_thresh.csv")
        with open(csv_p, "w", encoding="utf-8", newline="\n") as f:
            f.write("ID,Priority,Requirement,Keywords,Target,Measured\nR1,Must,Speed error,speed error,<=2%,1.6%\n")
        # markdown table row with target cell <=2% and measured cell 3.2% in same window
        lines = [
            "| 页码 | 内容 | 时间 | 要点 |",
            "|---|---|---|---|",
            "| 1 | 背景 | 60s | 研究背景 |",
            "| 2 | 测试演示 | 180s | speed error <=2% 实测 3.2% |",
            "| 3 | 总结 | 60s | 小结 |",
        ]
        p = self._deck(lines)
        rc, out, _ = run_main([p, "--baseline", csv_p, "--format", "json", "--lang", "en"])
        self.assertEqual(rc, 1, out)
        codes = [i["code"] for i in _j.loads(out)["files"][0]["issues"]]
        self.assertIn("BASELINE_TARGET_MISS", codes)

    def test_baseline_slide_target_miss_csv_and_bad_input(self):
        import json as _j, os as _os
        csv_p = os.path.join(self.dir, "deck_trace.csv")
        with open(csv_p, "w", encoding="utf-8", newline="\n") as f:
            f.write("ID,Priority,Requirement,Keywords,Target,Measured\n"
                    "R1,Must,Speed error,speed error,<=2%,1.6%\n")
        bad_p = self._deck([
            "| 1 | Background | 60s | Background |",
            "| 2 | System testing and demo | 180s | Speed error 2.9% under full load |",
            "| 3 | Summary | 60s | Summary |",
        ])
        rc, out, _ = run_main([bad_p, "--baseline", csv_p, "--format", "json", "--lang", "en"])
        self.assertEqual(rc, 1, out)
        codes = [i["code"] for i in _j.loads(out)["files"][0]["issues"]]
        self.assertIn("BASELINE_TARGET_MISS", codes)
        self.assertIn("BASELINE_DRIFT", codes)
        self.assertEqual(run_main([bad_p, "--baseline", _os.path.join(self.dir, "absent.json")])[0], 2)

if __name__ == "__main__":
    unittest.main(verbosity=2)
