#!/usr/bin/env python3
"""脚本单元测试。从技能根目录运行: python3 -m unittest scripts.test_scripts -v"""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import check_fidelity as fid  # noqa: E402
import lint_ai_tells as lint  # noqa: E402
import style_profile as sp  # noqa: E402
import ai_check as zq  # noqa: E402

AI_PARA = ("夜色渐深，城市的喧嚣仿佛在这一刻静止。她眼中闪过一丝复杂的情绪，嘴角勾起一抹苦涩的笑意。"
           "这不是她想要的生活，而是命运强加给她的枷锁。值得一提的是，她心中涌起一阵失落。"
           "有的路走了就无法回头，有的话说了就无法收回，有的人错过了就无法再见。")
HUMAN_PARA = ("老周把烟掐了，烟头在鞋底碾了两下才扔进垃圾桶。“你妈知道你回来？”“没说。”“嗯。”"
              "灶上的水开了，呜呜地响，他也不去管。")
LONG_HUMAN = "\n\n".join(["老周把烟掐了。第%d天，林晓回来了，手里拎着两盒点心。" % i for i in range(1, 8)])
AI_LONG = "\n\n".join(["夜色仿佛静止了。", "她仿佛听见了什么。", "空气仿佛凝固了。", "他仿佛没看见她。",
                          "时间仿佛在这一刻停住了。"])   # 「仿佛」复现 5 次，触发高频短语规则


def write_tmp(text):
    f = tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False)
    f.write(text)
    f.close()
    return f.name


class LintTest(unittest.TestCase):
    def test_ai_paragraph_hits_core_rules(self):
        compiled = lint.compile_rules(sp.load_rules())
        names = {h["rule"] for h in lint.lint_paragraph(AI_PARA, compiled, "general")}
        for expected in ("对偶否定句「不是A而是B」", "解说腔", "「有的…有的…」排比", "情绪直接命名", "模板化神态"):
            self.assertIn(expected, names)

    def test_human_paragraph_scores_lower(self):
        compiled = lint.compile_rules(sp.load_rules())
        ai = sum(h["weight"] for h in lint.lint_paragraph(AI_PARA, compiled, "general"))
        human = sum(h["weight"] for h in lint.lint_paragraph(HUMAN_PARA, compiled, "general"))
        self.assertGreaterEqual(ai, 10)
        self.assertLessEqual(human, 1)

    def test_genre_weight_changes_score(self):
        compiled = lint.compile_rules(sp.load_rules())
        par = AI_PARA + "这一刻，她终于明白了。"
        g = sum(h["weight"] for h in lint.lint_paragraph(par, compiled, "general"))
        r = sum(h["weight"] for h in lint.lint_paragraph(par, compiled, "romance"))
        w = sum(h["weight"] for h in lint.lint_paragraph(par, compiled, "webnovel"))
        self.assertGreater(r, g)
        self.assertLess(w, g)

    def test_whitelist_suppresses_false_positive(self):
        compiled = lint.compile_rules(sp.load_rules())
        hits = lint.lint_paragraph("他似乎没听见，继续往前走。", compiled, "general")
        self.assertEqual([h for h in hits if h["id"] == "simile_buffer"], [])

    def test_ngram_repetition_detected(self):
        rep = lint.analyze(AI_LONG)
        self.assertTrue(any("仿佛" in r["rule"] for r in rep["structural"]))

    def test_uniform_paragraphs_flagged_unless_webnovel(self):
        paras = "\n\n".join(["甲" * 60, "乙" * 61, "丙" * 59, "丁" * 60, "戊" * 62, "己" * 58, "庚" * 60])
        self.assertTrue(any("段落长度" in s["rule"] for s in lint.analyze(paras)["structural"]))
        self.assertFalse(any("段落长度" in s["rule"] for s in lint.analyze(paras, genre="webnovel")["structural"]))

    def test_custom_rules_file(self):
        custom = {"rules": [{"id": "x", "name": "测试规则", "regex": "测试", "weight": 7, "category": "x",
                             "genre_weight": {}}],
                  "cliche4": "不存在", "cliche4_weight": {"general": 0}, "whitelist": [], "ngram": {
                      "min_len": 2, "max_len": 4, "min_count": 99, "per_kilo": 99, "stop": []},
                  "stats_thresholds": {"dialogue_ratio_low": 0, "sentence_cv_low": 0, "para_cv_low": 0,
                                       "dash_per_kilo": 99, "di_per_kilo": 99}}
        rep = lint.analyze("这是一段测试文字。", rules=custom)
        self.assertEqual(rep["all"][0]["score"], 7)

    def test_main_json_and_md(self):
        path = write_tmp(AI_PARA + "\n\n" + HUMAN_PARA)
        md = path + ".md"
        try:
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = lint.main([path, "--json", "--md", md])
            self.assertEqual(rc, 0)
            rep = json.loads(buf.getvalue().split("\n报告已写入")[0])
            self.assertEqual(rep["paragraphs"], 2)
            self.assertEqual(rep["level"], "高")
            self.assertTrue(Path(md).exists() and "AI 味体检报告" in Path(md).read_text(encoding="utf-8"))
        finally:
            os.unlink(path)
            os.unlink(md)


class StyleProfileTest(unittest.TestCase):
    def test_stats_basic(self):
        s = sp.text_stats(HUMAN_PARA)
        self.assertGreater(s["dialogue_char_ratio"], 0)
        self.assertEqual(s["paragraphs"], 1)

    def test_distance_zero_for_identical(self):
        s = sp.text_stats(HUMAN_PARA)
        self.assertEqual(sp.profile_distance(s, s)["overall"], 0)

    def test_distance_flags_different(self):
        a, b = sp.text_stats(HUMAN_PARA), sp.text_stats(AI_PARA)
        self.assertGreater(sp.profile_distance(a, b)["overall"], 0.3)

    def test_top_ngrams(self):
        self.assertTrue(any(g == "仿佛" for g, _ in sp.top_ngrams(AI_LONG)))

    def test_top_ngrams_empty_for_fresh_text(self):
        self.assertEqual(sp.top_ngrams(HUMAN_PARA), [])


class AiCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.log = str(Path(self.tmp.name) / "检测结果.jsonl")
        self.env = mock.patch.dict(os.environ, {"NOVEL_HUMANIZE_LOG": self.log})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def test_record_and_compare(self):
        path = write_tmp("正文")
        try:
            with redirect_stdout(io.StringIO()):
                zq.main([path, "--record", "--ai", "0.85", "--suspect", "0.10", "--note", "改前", "--source", "朱雀"])
                zq.main([path, "--record", "--ai", "0.08", "--note", "改后"])
                buf = io.StringIO()
                with redirect_stdout(buf):
                    zq.main([path, "--compare"])
            out = buf.getvalue()
            self.assertIn("95% → 最近一轮 8%", out)
            recs = zq.load_records(self.log, Path(path).stem)
            self.assertEqual([r["round"] for r in recs], [1, 2])
            self.assertEqual(recs[0]["source"], "朱雀")
            self.assertEqual(recs[1]["source"], "手工录入")
        finally:
            os.unlink(path)

    def test_record_requires_ai(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            zq.main([write_tmp("x"), "--record"])

    def test_bare_call_gives_key_free_guidance(self):
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            rc = zq.main(["/dev/null"])
        self.assertEqual(rc, 2)
        self.assertIn("不需要 API key", err.getvalue())
        self.assertIn("--record", err.getvalue())

    def test_no_network_stack(self):
        self.assertFalse(hasattr(zq, "urllib"))
        self.assertFalse(hasattr(zq, "call_api"))
        self.assertFalse(hasattr(zq, "detect_file"))
        self.assertFalse(hasattr(zq, "ZHUQUE_API_KEY"))


ORIGINAL = ("老周把烟掐了。林晓站在门口，手里拎着两盒点心，3 盒。医生说《活着》好看。\n\n"
            "“吃饭没？”\n\n“车上吃了。”\n\n老周没接话。林晓把粥盛出来。")
REVISED_OK = ("老周把烟掐了。林晓站在门口，手里拎着两盒点心，3 盒。医生说《活着》好看。\n\n"
              "“吃饭没？”\n\n“车上吃了。”\n\n老周没接话。林晓把粥盛出来，热气糊了她一脸。")
REVISED_BAD = ("老周把烟掐了。林晓站在门口，手里拎着两盒点心。医生说好看。\n\n"
               "“吃饭没？”\n\n“车上吃了。”\n\n老周没接话。林晓把粥盛出来。")


class FidelityTest(unittest.TestCase):
    def test_pass_when_factual_items_kept(self):
        rep = fid.check(ORIGINAL, REVISED_OK)
        self.assertTrue(rep["passed"], rep["hard_failures"])

    def test_detects_lost_number_book_and_length(self):
        rep = fid.check(ORIGINAL, REVISED_BAD, max_drift=0.05)
        self.assertFalse(rep["passed"])
        self.assertEqual(rep["hard_failures"]["数字丢失"], ["3"])
        self.assertEqual(rep["hard_failures"]["书名号内容变化"], ["活着"])
        self.assertIn("字数偏差超限", rep["hard_failures"])

    def test_detects_lost_name(self):
        rep = fid.check(ORIGINAL, REVISED_OK.replace("林晓", "她"), names={"林晓", "老周"})
        self.assertIn("林晓", rep["hard_failures"]["人名丢失"])

    def test_auto_names_finds_both(self):
        self.assertTrue({"林晓", "老周"} <= fid.auto_names(ORIGINAL))

    def test_auto_names_verb_not_absorbed(self):
        # 「陈磊说道」不能被贪成「陈磊说」；代词开头的「他仿佛」不是人名
        text = "陈磊说道。陈磊低下头。他仿佛没看见。他仿佛走了。"
        self.assertEqual(fid.auto_names(text), {"陈磊"})

    def test_common_words_not_new_names(self):
        rep = fid.check(ORIGINAL, REVISED_OK + "\n\n其实没吃。母亲没应。其实他也不知道。母亲看着他。")
        self.assertNotIn("疑似新增人名", rep["soft_warnings"])

    def test_ngram_ignores_names(self):
        text = "\n\n".join(["陈青把车停在门口。", "陈青没接话。", "陈青进屋看了一眼。", "陈青说吃了。"])
        self.assertEqual(sp.top_ngrams(text, extra_stop=fid.auto_names(text)), [])

    def test_flags_new_name(self):
        rep = fid.check(ORIGINAL, REVISED_OK + "\n\n王姐探头。王姐笑了。")
        self.assertIn("王姐", rep["soft_warnings"]["疑似新增人名"])

    def test_main_exit_codes(self):
        o, r = write_tmp(ORIGINAL), write_tmp(REVISED_BAD)
        try:
            with redirect_stdout(io.StringIO()):
                self.assertEqual(fid.main([o, r, "--max-drift", "0.05"]), 1)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(fid.main([o, write_tmp(REVISED_OK)]), 0)
        finally:
            os.unlink(o)
            os.unlink(r)


class RobustnessTest(unittest.TestCase):
    """对应 v1.0.3 评测修复项：规则转义、体裁豁免、短样本、数字仲裁、错误容错。"""

    def test_whitelist_regex_has_no_double_escape(self):
        rules = sp.load_rules()
        ctx = [w["context"] for w in rules["whitelist"] if w["rule"] == "para_moral"][0]
        self.assertEqual(ctx, r"[？?]\s*$")
        c = lint.compile_rules(rules)
        self.assertEqual([h for h in lint.lint_paragraph("他知道吗？", c, "general")
                          if h["id"] == "para_moral"], [])
        self.assertTrue(any(h["id"] == "para_moral"
                            for h in lint.lint_paragraph("他知道，一切都结束了。", c, "general")))

    def test_mystery_sentence_cv_exempt(self):
        uniform = "\n\n".join(["甲" * 60, "乙" * 61, "丙" * 59, "丁" * 60, "戊" * 62, "己" * 58])
        general = lint.analyze(uniform, genre="general")["structural"]
        mystery = lint.analyze(uniform, genre="mystery")["structural"]
        self.assertTrue(any("句长过于均匀" in s["rule"] for s in general))
        self.assertFalse(any("句长过于均匀" in s["rule"] for s in mystery))

    def test_short_sample_is_flagged(self):
        rep = lint.analyze(HUMAN_PARA)
        self.assertTrue(rep["short_sample"])
        self.assertIn("仅供参考", rep["sample_note"])
        self.assertFalse(lint.analyze(HUMAN_PARA * 20)["short_sample"])

    def test_added_number_soft_by_default_strict_on_demand(self):
        draft = REVISED_OK + "\n\n她花了5块钱。"
        rep = fid.check(ORIGINAL, draft, max_drift=0.3)
        self.assertTrue(rep["passed"])
        self.assertTrue(any("新增数字" in k for k in rep["soft_warnings"]))
        strict = fid.check(ORIGINAL, draft, max_drift=0.3, strict_numbers=True)
        self.assertFalse(strict["passed"])
        self.assertTrue(any("5" in n for n in strict["hard_failures"]["数字新增"]))

    def test_safe_io_missing_file_has_actionable_message(self):
        import safe_io
        text, err = safe_io.read_text("/tmp/nonexistent_novel_12345.txt")
        self.assertIsNone(text)
        self.assertIn("不存在", err)
        self.assertIn("备份", err)

    def test_safe_io_bad_json_has_line_hint(self):
        import safe_io
        p = write_tmp('{"rules": [}')
        try:
            data, err = safe_io.read_json(p)
            self.assertIsNone(data)
            self.assertIn("不是合法 JSON", err)
            self.assertIn("第 1 行", err)
        finally:
            os.unlink(p)

    def test_jsonl_bad_lines_skipped(self):
        import safe_io
        p = write_tmp('{"title":"稿","ai_ratio":0.4,"suspect_ratio":0.1}\n坏行\n{"title":"稿"}\n')
        try:
            with redirect_stderr(io.StringIO()):
                rows, err = safe_io.read_jsonl(p)
            self.assertIsNone(err)
            self.assertEqual(len(rows), 2)
        finally:
            os.unlink(p)

    def test_ai_check_tolerates_bad_jsonl(self):
        import safe_io  # noqa: F401  (导入以确认模块可用)
        log = write_tmp('{"title":"稿","ai_ratio":0.4,"suspect_ratio":0.1}\n坏行\n'
                        '{"title":"稿","ai_ratio":0.1,"suspect_ratio":0}\n')
        try:
            with mock.patch.dict(os.environ, {"NOVEL_HUMANIZE_LOG": log}), \
                    redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                recs = zq.load_records(log, "稿")
            self.assertEqual(len(recs), 2)
        finally:
            os.unlink(log)

    def test_custom_rules_merge_defaults(self):
        p = write_tmp(json.dumps({"rules": [{"id": "x", "name": "测试", "regex": "测试", "weight": 7}]}))
        try:
            rules, note = sp.load_rules_file(p)
            self.assertFalse(note)
            self.assertEqual(len(rules["rules"]), 1)
            self.assertIn("stats_thresholds", rules)
            self.assertIn("whitelist", rules)
        finally:
            os.unlink(p)

    def test_custom_rules_bad_regex_reported(self):
        p = write_tmp(json.dumps({"rules": [{"id": "x", "name": "测试", "regex": "[", "weight": 7}]}))
        try:
            rules, err = sp.load_rules_file(p)
            self.assertIsNone(rules)
            self.assertIn("regex 非法", err)
        finally:
            os.unlink(p)


class BatchLintTest(unittest.TestCase):
    """v1.0.4：批量体检，纯标准库、不并发、结果可复现。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name) / "稿件"
        (self.d / "sub").mkdir(parents=True)
        (self.d / "a.txt").write_text(AI_PARA, encoding="utf-8")
        (self.d / "b.txt").write_text(HUMAN_PARA, encoding="utf-8")
        (self.d / "sub" / "c.md").write_text(AI_LONG, encoding="utf-8")
        (self.d / "ignore.log").write_text("不是稿件", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_batch_summary_and_exit_code(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = lint.main(["--batch", str(self.d)])
        self.assertEqual(rc, 0)
        text = out.getvalue()
        self.assertIn("批量体检", text)
        self.assertIn("汇总（按机器味指数降序）", text)
        for name in ("a.txt", "b.txt", "c.md"):
            self.assertIn(name, text)
        self.assertNotIn("ignore.log", text)
        self.assertEqual(err.getvalue(), "")

    def test_batch_json_stdout_is_pure_and_md_written(self):
        md = Path(self.tmp.name) / "汇总.md"
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(io.StringIO()):
            rc = lint.main(["--batch", str(self.d), "--json", "--md", str(md)])
        self.assertEqual(rc, 0)
        data = json.loads(out.getvalue())
        self.assertEqual(data["files_found"], 3)
        self.assertEqual(data["failed"], 0)
        self.assertEqual(sorted(r["file"] for r in data["results"]),
                         sorted(str(p) for p in (self.d / "a.txt", self.d / "b.txt", self.d / "sub" / "c.md")))
        self.assertIn("批量 AI 味体检报告", md.read_text(encoding="utf-8"))

    def test_batch_missing_dir_is_error(self):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = lint.main(["--batch", str(self.d / "nope")])
        self.assertEqual(rc, 2)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("批量目录不存在", err.getvalue())

    def test_batch_file_limit(self):
        d = Path(self.tmp.name) / "many"
        d.mkdir()
        for i in range(101):
            (d / ("f%d.txt" % i)).write_text("正文", encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = lint.main(["--batch", str(d)])
        self.assertEqual(rc, 2)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("超过上限 100", err.getvalue())

    def test_batch_bad_utf8_file_reported_but_others_continue(self):
        bad = self.d / "bad.txt"
        bad.write_bytes(b"\xff\xfe\x00AI")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = lint.main(["--batch", str(self.d)])
        self.assertEqual(rc, 2)
        self.assertIn("UTF-8", err.getvalue())
        self.assertIn("b.txt", out.getvalue())
        self.assertIn("成功 3", out.getvalue())


class BoundaryTest(unittest.TestCase):
    """v1.0.4：单文件 20MB 硬上限。"""

    def test_oversized_file_rejected_with_actionable_message(self):
        import safe_io
        p = write_tmp("正文")
        try:
            with mock.patch.object(safe_io, "MAX_FILE_BYTES", 4):
                text, err = safe_io.read_text(p, "稿件")
                out, stderr = io.StringIO(), io.StringIO()
                with redirect_stdout(out), redirect_stderr(stderr):
                    rc = lint.main([p])
            self.assertIsNone(text)
            self.assertIn("超过大小上限", err)
            self.assertIn("拆分", err)
            self.assertEqual(rc, 2)
            self.assertEqual(out.getvalue(), "")
            self.assertIn("拆分", stderr.getvalue())
        finally:
            os.unlink(p)


class EntryErrorTest(unittest.TestCase):
    """v1.0.4：四个入口的错误/退出码/stdout 纯净性一致。"""

    def bad_utf8(self):
        f = tempfile.NamedTemporaryFile("wb", suffix=".txt", delete=False)
        f.write(b"\xff\xfe\x00AI")
        f.close()
        return f.name

    def test_lint_bad_utf8(self):
        p = self.bad_utf8()
        try:
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                rc = lint.main([p])
            self.assertEqual(rc, 2)
            self.assertEqual(out.getvalue(), "")
            self.assertIn("UTF-8", err.getvalue())
        finally:
            os.unlink(p)

    def test_fidelity_bad_utf8(self):
        p = self.bad_utf8()
        try:
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                rc = fid.main([p, p])
            self.assertEqual(rc, 2)
            self.assertEqual(out.getvalue(), "")
            self.assertIn("UTF-8", err.getvalue())
        finally:
            os.unlink(p)

    def test_profile_bad_utf8(self):
        p = self.bad_utf8()
        try:
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                rc = sp.main([p])
            self.assertEqual(rc, 2)
            self.assertEqual(out.getvalue(), "")
            self.assertIn("UTF-8", err.getvalue())
        finally:
            os.unlink(p)

    def test_ai_check_bad_log_is_error_not_empty_records(self):
        raw = tempfile.NamedTemporaryFile("wb", suffix=".jsonl", delete=False)
        raw.write(b"\xff\xfe\x00")
        raw.close()
        p = write_tmp("正文")
        try:
            for args in ([p, "--compare"], [p, "--record", "--ai", "0.4"]):
                out, err = io.StringIO(), io.StringIO()
                with mock.patch.dict(os.environ, {"NOVEL_HUMANIZE_LOG": raw.name}), \
                        redirect_stdout(out), redirect_stderr(err):
                    rc = zq.main(args)
                self.assertEqual(rc, 2)
                self.assertEqual(out.getvalue(), "")
                self.assertIn("UTF-8", err.getvalue())
        finally:
            os.unlink(raw.name)
            os.unlink(p)

    def test_ai_check_keyerror_row_skipped_to_stderr(self):
        p = write_tmp("正文")
        title = Path(p).stem
        log = write_tmp('{"title":"%s","round":1}\n'
                        '{"title":"%s","ai_ratio":0.1,"suspect_ratio":0}\n' % (title, title))
        try:
            out, err = io.StringIO(), io.StringIO()
            with mock.patch.dict(os.environ, {"NOVEL_HUMANIZE_LOG": log}), \
                    redirect_stdout(out), redirect_stderr(err):
                rc = zq.main([p, "--compare"])
            self.assertEqual(rc, 0)
            self.assertIn("跳过字段不完整", err.getvalue())
            self.assertIn("最近一轮", out.getvalue())
        finally:
            os.unlink(log)
            os.unlink(p)

    def test_lint_bad_rules_json_keeps_stdout_clean(self):
        p = write_tmp("正文")
        bad = write_tmp('{"rules": [}')
        try:
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                rc = lint.main([p, "--rules", bad])
            self.assertEqual(rc, 2)
            self.assertEqual(out.getvalue(), "")
            self.assertIn("不是合法 JSON", err.getvalue())
        finally:
            os.unlink(p)
            os.unlink(bad)


if __name__ == "__main__":
    unittest.main()
