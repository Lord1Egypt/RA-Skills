#!/usr/bin/env python3
"""四个脚本的单元测试。运行: python3 -m unittest test_scripts -v"""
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


if __name__ == "__main__":
    unittest.main()
