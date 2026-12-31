#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v10.2.0 文本诚信筛查锁（F112）——--text-triage + tortured-phrase 样本词表。"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402


class F112_Lexicon(unittest.TestCase):
    def test_builtin_lexicon_loads(self):
        lex = vr.load_triage_lexicon()
        self.assertEqual(lex["source"], "builtin")
        self.assertEqual(lex["path_source"], "builtin")
        self.assertGreaterEqual(lex["n"], 30)
        self.assertTrue(all(p.get("phrase_norm") for p in lex["phrases"]))
        normed = {p["phrase_norm"] for p in lex["phrases"]}
        self.assertIn("bosom peril", normed)
        self.assertIn("counterfeit consciousness", normed)

    def test_custom_lexicon_shapes_and_errors(self):
        with tempfile.TemporaryDirectory() as d:
            p1 = os.path.join(d, "a.json")
            json.dump({"phrases": [{"phrase": "Fake  Phrase", "intended": "real"}]},
                      open(p1, "w"))
            l1 = vr.load_triage_lexicon(p1)
            self.assertEqual(l1["n"], 1)
            self.assertEqual(l1["path_source"], "custom")
            self.assertEqual(l1["phrases"][0]["phrase_norm"], "fake phrase")
            p2 = os.path.join(d, "b.json")
            json.dump(["phrase one", "phrase two"], open(p2, "w"))
            self.assertEqual(vr.load_triage_lexicon(p2)["n"], 2)
            p3 = os.path.join(d, "c.json")
            json.dump({"phrase three": "intended"}, open(p3, "w"))
            self.assertEqual(vr.load_triage_lexicon(p3)["phrases"][0]["intended"],
                             "intended")
            for bad in ('{"phrases": []}', "[]", '["ab"]', '{"phrases": "x"}',
                        "[1, 2]"):
                pb = os.path.join(d, "bad.json")
                open(pb, "w").write(bad)
                with self.assertRaises(ValueError):
                    vr.load_triage_lexicon(pb)
            with self.assertRaises(OSError):
                vr.load_triage_lexicon(os.path.join(d, "missing.json"))


class F112_Scan(unittest.TestCase):
    def _lex(self, items):
        return {"phrases": [{"phrase": p, "phrase_norm": vr._f112_norm_phrase(p),
                             "intended": i, "note": ""} for p, i in items]}

    def test_case_whitespace_normalization_and_boundaries(self):
        lex = self._lex([("bosom peril", "breast cancer"),
                         ("web of things", "Internet of Things")])
        txt = "We study BOSOM   PERIL\nand the web of things in medicine."
        tri = vr.scan_text_triage(txt, lex)
        self.assertEqual(tri["n_hits"], 2)
        self.assertEqual(tri["n_distinct"], 2)
        self.assertEqual({h["phrase"] for h in tri["hits"]},
                         {"bosom peril", "web of things"})
        h = next(x for x in tri["hits"] if x["phrase"] == "bosom peril")
        self.assertEqual(h["intended"], "breast cancer")
        self.assertIn("bosom peril", h["contexts"][0])
        # 词边界：不得命中单词内子串
        tri2 = vr.scan_text_triage("mybosom perilous webpage of thingsx", lex)
        self.assertEqual(tri2["n_hits"], 0)
        # 多处命中计数与排序
        txt2 = "bosom peril bosom peril web of things"
        tri3 = vr.scan_text_triage(txt2, lex)
        self.assertEqual(tri3["n_hits"], 3)
        self.assertEqual(tri3["hits"][0]["phrase"], "bosom peril")
        self.assertEqual(tri3["hits"][0]["count"], 2)
        self.assertEqual(tri3["hits"][0]["contexts"][0].count("bosom peril") >= 1, True)

    def test_pure_and_render(self):
        lex = self._lex([("bosom peril", "breast cancer")])
        txt = "a bosom peril | test"
        tri = vr.scan_text_triage(txt, lex)
        md = vr.render_triage_md(tri, {"file": "paper.md", "lexicon_source": "builtin"})
        self.assertIn("# 文本诚信筛查报告（F112", md)
        self.assertIn("命中 1 处 / 1 类短语", md)
        self.assertIn("breast cancer", md)
        self.assertIn("bosom peril", md)
        empty = vr.render_triage_md(vr.scan_text_triage("clean prose", lex),
                                    {"file": "clean.md"})
        self.assertIn("（无命中）", empty)
        # 畸形输入稳健
        self.assertIsInstance(vr.render_triage_md(None, None), str)
        self.assertIsInstance(vr.render_triage_md({"hits": [1, None]}, {}), str)


class F112_CLI(unittest.TestCase):
    def _run(self, args):
        buf, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            rc = vr.main_with_args(args)
        return rc, buf.getvalue(), err.getvalue()

    def test_cli_hits_sidecar_json_summary(self):
        with tempfile.TemporaryDirectory() as d:
            doc = os.path.join(d, "paper.md")
            open(doc, "w", encoding="utf-8").write(
                "This paper relies on bosom peril screening and counterfeit consciousness.")
            out = os.path.join(d, "triage.md")
            jp = os.path.join(d, "triage.json")
            rc, so, se = self._run(["--text-triage", doc, "--out", out,
                                    "--json-out", jp])
            self.assertEqual(rc, 0)
            self.assertIn("[text-triage] 命中 2 处（2 类短语", so)
            md = open(out, encoding="utf-8").read()
            self.assertIn("bosom peril", md)
            self.assertIn("breast cancer", md)
            j = json.load(open(jp, encoding="utf-8"))
            self.assertEqual(j["version"], vr.VERSION)
            tt = j["text_triage"]
            self.assertEqual(tt["n_hits"], 2)
            self.assertEqual(tt["lexicon_source"], "builtin")
            self.assertEqual(tt["source_file"], "paper.md")

    def test_cli_default_out_strict_and_custom_lexicon(self):
        with tempfile.TemporaryDirectory() as d:
            doc = os.path.join(d, "paper.txt")
            open(doc, "w", encoding="utf-8").write("nothing suspicious here")
            rc, so, _ = self._run(["--text-triage", doc])
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.isfile(os.path.join(d, "paper_triage.md")))
            # 命中 + --strict → rc=1
            doc2 = os.path.join(d, "bad.txt")
            open(doc2, "w", encoding="utf-8").write("uses bosom peril approach")
            rc2, _, _ = self._run(["--text-triage", doc2, "--strict",
                                   "--out", os.path.join(d, "bad.md")])
            self.assertEqual(rc2, 1)
            # 自定义词表
            lexp = os.path.join(d, "lex.json")
            json.dump({"phrases": ["custom odd phrase"]}, open(lexp, "w"))
            doc3 = os.path.join(d, "c.txt")
            open(doc3, "w", encoding="utf-8").write("This has a Custom Odd Phrase inside.")
            rc3, so3, _ = self._run(["--text-triage", doc3, "--triage-lexicon", lexp,
                                     "--out", os.path.join(d, "c.md")])
            self.assertEqual(rc3, 0)
            self.assertIn("命中 1 处", so3)

    def test_cli_errors(self):
        with tempfile.TemporaryDirectory() as d:
            rc, _, se = self._run(["--text-triage", os.path.join(d, "nope.md")])
            self.assertEqual(rc, 2)
            self.assertIn("文本读取失败", se)
            bad = os.path.join(d, "x.pdf")
            open(bad, "wb").write(b"%PDF-1.4")
            rc2, _, se2 = self._run(["--text-triage", bad])
            self.assertEqual(rc2, 2)
            doc = os.path.join(d, "a.txt")
            open(doc, "w").write("bosom peril")
            rc3, _, se3 = self._run(["--text-triage", doc, "--triage-lexicon",
                                     os.path.join(d, "nolex.json"),
                                     "--out", os.path.join(d, "o.md")])
            self.assertEqual(rc3, 2)
            self.assertIn("词表加载失败", se3)


class F112_AuditFixes(unittest.TestCase):
    """v10.2.0 审计必修回归锁：输出防覆盖/词表回退与 BOM/Unicode 边界/畸形扫描
    与 HTML 转义/文本上限/空路径与旗标提示/docx 链路。"""

    def _run(self, args):
        buf, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            rc = vr.main_with_args(args)
        return rc, buf.getvalue(), err.getvalue()

    def test_output_paths_cannot_overwrite_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            doc = os.path.join(d, "paper.md")
            open(doc, "w", encoding="utf-8").write("bosom peril study")
            orig = open(doc, encoding="utf-8").read()
            for args in (
                ["--text-triage", doc, "--out", doc],
                ["--text-triage", doc, "--json-out", doc],
            ):
                rc, _, se = self._run(args)
                self.assertEqual(rc, 2, args)
                self.assertIn("不得覆盖输入文档", se)
                self.assertEqual(open(doc, encoding="utf-8").read(), orig)
            lex = os.path.join(d, "lex.json")
            json.dump({"phrases": ["bosom peril"]}, open(lex, "w"))
            lex_orig = open(lex, encoding="utf-8").read()
            for args in (
                ["--text-triage", doc, "--triage-lexicon", lex, "--out", lex],
                ["--text-triage", doc, "--triage-lexicon", lex, "--json-out", lex],
            ):
                rc, _, se = self._run(args)
                self.assertEqual(rc, 2, args)
                self.assertIn("不得覆盖词表", se)
                self.assertEqual(open(lex, encoding="utf-8").read(), lex_orig)
            same = os.path.join(d, "same.md")
            rc, _, se = self._run(["--text-triage", doc, "--out", same,
                                   "--json-out", same])
            self.assertEqual(rc, 2)
            self.assertIn("不得与报告路径相同", se)

    def test_wheel_fallback_lexicon_and_bom_custom_lexicon(self):
        import unittest.mock as mk
        with mk.patch("builtins.open", side_effect=FileNotFoundError("no data")):
            lex = vr.load_triage_lexicon()
        self.assertEqual(lex["source"], "builtin-fallback")
        self.assertGreaterEqual(lex["n"], 10)
        self.assertEqual(lex["path_source"], "fallback")
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "bom.json")
            open(p, "w", encoding="utf-8-sig").write(
                json.dumps({"phrases": ["custom odd phrase"]}))
            l2 = vr.load_triage_lexicon(p)
            self.assertEqual(l2["n"], 1)

    def test_unicode_boundaries_and_punctuation_phrases(self):
        lex = {"phrases": [{"phrase": "bosom peril", "phrase_norm": "bosom peril",
                            "intended": "breast cancer"},
                           {"phrase": "-driven", "phrase_norm": "-driven",
                            "intended": "hyphen example"}]}
        self.assertEqual(vr.scan_text_triage("приветbosom peril", lex)["n_hits"], 0)
        self.assertEqual(vr.scan_text_triage("のbosom peril", lex)["n_hits"], 0)
        self.assertEqual(vr.scan_text_triage("αbosom peril", lex)["n_hits"], 0)
        # 中文紧邻不阻断（中文无空格夹排英文）
        self.assertEqual(vr.scan_text_triage("的bosom peril法", lex)["n_hits"], 1)
        # 首尾非词字符短语按边侧判定：-driven 在 data-driven 命中
        self.assertEqual(vr.scan_text_triage("data-driven model", lex)["n_hits"], 1)

    def test_scan_robustness_and_phrase_norm_recomputed(self):
        # phrase_norm 未归一时按 phrase 重新归一
        lex = {"phrases": [{"phrase": "bosom peril",
                            "phrase_norm": "BOSOM  PERIL"}]}
        self.assertEqual(vr.scan_text_triage("a bosom peril b", lex)["n_hits"], 1)
        # 仅 phrase_norm 字段
        lex2 = {"phrases": [{"phrase_norm": "BOSOM  PERIL"}]}
        self.assertEqual(vr.scan_text_triage("a bosom peril b", lex2)["n_hits"], 1)
        # 非 dict/字符串条目安全忽略；非 dict lexicon 安全返回 0
        self.assertEqual(vr.scan_text_triage("bosom peril", ["bosom peril"])
                         ["n_hits"], 0)
        self.assertEqual(vr.scan_text_triage("bosom peril",
                                             {"phrases": [None, 5, "bosom peril"]})
                         ["n_hits"], 1)

    def test_lexicon_limits_and_bad_shapes(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "long.json")
            json.dump({"phrases": ["x" * 300, "valid odd phrase"]}, open(p, "w"))
            l = vr.load_triage_lexicon(p)
            self.assertEqual(l["n"], 1)
            p2 = os.path.join(d, "many.json")
            json.dump({"phrases": ["phrase %d x" % i for i in range(5001)]},
                      open(p2, "w"))
            with self.assertRaises(ValueError):
                vr.load_triage_lexicon(p2)
            p3 = os.path.join(d, "num.json")
            json.dump({"phrases": [{"phrase": 123}]}, open(p3, "w"))
            with self.assertRaises(ValueError):
                vr.load_triage_lexicon(p3)

    def test_render_escapes_html_and_malformed_hits(self):
        md = vr.render_triage_md({"hits": [
            {"phrase": "<script>x", "intended": "a&b", "count": "<b>",
             "contexts": ["x|y <img>"]}], "n_hits": 1, "n_distinct": 1,
            "lexicon_size": 1}, {"file": "<f>", "lexicon_source": "builtin"})
        self.assertNotIn("<script>", md)
        self.assertIn("&lt;script&gt;", md)
        self.assertIn("a&amp;b", md)
        self.assertIn("x\\|y", md)
        self.assertIn("归一化文本", md)
        empty = vr.render_triage_md({"hits": [1, None]}, {})
        self.assertIn("（无命中）", empty)

    def test_cli_size_limit_empty_path_and_flags(self):
        with tempfile.TemporaryDirectory() as d:
            doc = os.path.join(d, "big.txt")
            open(doc, "w", encoding="utf-8").write("bosom peril " * 20)
            with unittest.mock.patch.object(vr, "_F112_MAX_TEXT", 10):
                rc, _, se = self._run(["--text-triage", doc,
                                       "--out", os.path.join(d, "o.md")])
            self.assertEqual(rc, 2)
            self.assertIn("文本过大", se)
            rc2, _, se2 = self._run(["--text-triage", "", "--out",
                                     os.path.join(d, "o2.md")])
            self.assertEqual(rc2, 2)
            self.assertIn("路径为空", se2)
            rc3, _, se3 = self._run(["--triage-lexicon",
                                     os.path.join(d, "x.json")])
            self.assertEqual(rc3, 2)
            self.assertIn("未配 --text-triage", se3)
            # --text-triage + --bundle 提示
            rc4, _, se4 = self._run(["--text-triage", doc, "--bundle",
                                     "--out", os.path.join(d, "o4.md")])
            self.assertEqual(rc4, 0)
            self.assertIn("不生成审计包", se4)

    def test_docx_input_via_text_triage(self):
        import zipfile
        with tempfile.TemporaryDirectory() as d:
            docx = os.path.join(d, "paper.docx")
            xml = ('<w:document xmlns:w="http://schemas.openxmlformats.org/'
                   'wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>'
                   'Study of bosom peril outcomes</w:t></w:r></w:p></w:body>'
                   '</w:document>')
            with zipfile.ZipFile(docx, "w") as z:
                z.writestr("word/document.xml", xml)
            out = os.path.join(d, "o.md")
            rc, so, _ = self._run(["--text-triage", docx, "--out", out])
            self.assertEqual(rc, 0)
            self.assertIn("命中 1 处", so)
            self.assertIn("bosom peril", open(out, encoding="utf-8").read())


class F112_Integration(unittest.TestCase):
    def test_skill_data_and_budget(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        self.assertIn("--text-triage", en)
        zh_p = os.path.join(SK, "SKILL_ZH.md")
        if os.path.exists(zh_p):
            self.assertIn("--text-triage", open(zh_p, encoding="utf-8").read())
        data_p = os.path.join(SK, "references", "data", "tortured_phrases.json")
        self.assertTrue(os.path.isfile(data_p))
        self.assertGreaterEqual(len(json.load(open(data_p))["phrases"]), 30)
        try:
            sys.path.insert(0, HERE)
            import skill_budget
        except ImportError:
            skill_budget = None
        if skill_budget is not None:
            self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])
            if os.path.exists(zh_p):
                self.assertLessEqual(len(open(zh_p, encoding="utf-8").read().splitlines()),
                                     skill_budget.BUD["zh"])
        import hashlib
        from pathlib import Path
        for f in ("ch_semantic.py", "ch_cli.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")

    def test_version_pin(self):
        self.assertEqual(vr.VERSION, "10.6.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
