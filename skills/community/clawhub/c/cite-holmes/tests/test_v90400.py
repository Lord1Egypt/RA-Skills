#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v9.4.0 格式合规审计锁（F104）——GB/T 7714-2025 结构合规。

锁面：类型标识显式/推断/非法；必备/建议要素齐全度与扣分；等级与 compliant；
别名；纯函数；verify_one 携带 format_audit；--format-audit 注记/汇总/sidecar/
JSON 汇总；默认零改动；follower/缓存重建；--corpus 不转发提示；SKILL/预算/双副本。"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402

_FULL_J = {"title": "A Paper Title Here", "authors": "Smith A, Doe B",
           "source": "Journal of Tests", "year": 2023, "volume": "10",
           "issue": "2", "pages": "100-110", "doi": "10.1000/abc"}


class F104_Type(unittest.TestCase):
    def test_explicit_markers(self):
        for mk, base in (("[J]", "J"), ("[M/OL]", "M"), ("[EB/OL]", "EB"),
                         ("[D]", "D"), ("[C]", "C"), ("[S]", "S")):
            a = vr.build_format_audit(dict(_FULL_J, raw="X. T%s. Y, 2023." % mk),
                                      {"title": "A Paper Title Here",
                                       "year": 2023, "tier": "journal"})
            self.assertEqual(a["type"], base, mk)
            self.assertTrue(a["type_marker_ok"], mk)
            self.assertFalse(a["type_inferred"])

    def test_invalid_marker_deducts_and_falls_back(self):
        ref = dict(_FULL_J, type_marker="[Q]")
        a = vr.build_format_audit(ref, {"title": ref["title"],
                                        "year": 2023, "doi": "10.1000/abc",
                                        "source": "Journal of Tests",
                                        "tier": "journal"})
        self.assertFalse(a["type_marker_ok"])
        self.assertEqual(a["type"], "J")  # 推断回退
        self.assertTrue(any(d["level"] == "marker" for d in a["deductions"]))
        # 审计必修2：非法类型标识不得判 compliant（90 分也封顶 partial）
        self.assertFalse(a["compliant"])
        self.assertNotEqual(a["grade"], "compliant")

    def test_inferred_types_from_kind(self):
        a = vr.build_format_audit(
            {"title": "Book One", "authors": "A", "year": 2020,
             "isbn": "978-0-306-40615-7"}, {"title": "Book One", "year": 2020,
                                            "tier": ""})
        self.assertEqual(a["type"], "M")
        self.assertTrue(a["type_inferred"])
        b = vr.build_format_audit(
            {"title": "Preprint X", "arxiv": "2103.12345", "year": 2021},
            {"title": "Preprint X", "year": 2021, "arxiv": "2103.12345",
             "tier": "preprint"})
        self.assertEqual(b["type"], "EB")
        c = vr.build_format_audit(
            {"title": "Web Page Y", "url": "https://example.org/p", "year": 2024},
            {"title": "Web Page Y", "year": 2024,
             "url": "https://example.org/p", "tier": "web"})
        self.assertEqual(c["type"], "EB")


class F104_Score(unittest.TestCase):
    def test_complete_journal_compliant(self):
        a = vr.build_format_audit(_FULL_J, {"title": _FULL_J["title"],
                                            "year": 2023, "tier": "journal"})
        self.assertEqual(a["missing_required"], [])
        self.assertEqual(a["deductions"], [])
        self.assertEqual(a["score"], 100)
        self.assertEqual(a["grade"], "compliant")
        self.assertTrue(a["compliant"])

    def test_missing_authors_partial_and_deducted(self):
        ref = dict(_FULL_J)
        del ref["authors"]
        a = vr.build_format_audit(ref, {"title": ref["title"], "year": 2023,
                                        "tier": "journal"})
        self.assertIn("作者", a["missing_required"])
        self.assertEqual(a["score"], 85)
        self.assertEqual(a["grade"], "partial")
        self.assertFalse(a["compliant"])

    def test_missing_recommended_deductions(self):
        ref = {"title": "Only Core Fields Paper", "authors": "Smith A",
               "source": "J Test", "year": 2023}
        a = vr.build_format_audit(ref, {"title": ref["title"], "year": 2023,
                                        "tier": "journal"})
        self.assertEqual(a["missing_required"], [])
        # 缺 卷/期/页/DOI 各 −5
        self.assertEqual(a["score"], 80)
        self.assertEqual(a["grade"], "partial")

    def test_empty_non_compliant_and_floor(self):
        a = vr.build_format_audit({}, {})
        self.assertEqual(a["grade"], "non_compliant")
        self.assertEqual(a["score"], 20)  # J 规则：必缺 60 + 建议 20
        self.assertIn("题名", a["missing_required"])

    def test_ebol_requires_year_url_title(self):
        a = vr.build_format_audit(
            {"title": "Online Report", "year": 2024,
             "url": "https://example.org/r"},
            {"title": "Online Report", "year": 2024,
             "url": "https://example.org/r", "tier": "web"})
        self.assertEqual(a["missing_required"], [])
        self.assertEqual(a["grade"], "compliant")
        b = vr.build_format_audit(
            {"title": "Online Report", "url": "https://example.org/r"},
            {"title": "Online Report", "url": "https://example.org/r",
             "tier": "web"})
        self.assertIn("年", b["missing_required"])  # 审计必修3：EB 缺年不再合规
        self.assertFalse(b["compliant"])

    def test_aliases_and_invalid_doi_url(self):
        ref = {"title": "Alias Paper", "author": "Li M", "journal": "J Alias",
               "year": "2022", "page": "1-9", "doi": "https://doi.org/10.1000/xy"}
        self.assertEqual(ref["author"], "Li M")
        a = vr.build_format_audit(
            dict(ref), {"title": ref["title"], "year": 2022,
                        "tier": "journal"})
        self.assertNotIn("作者", a["missing_required"])
        self.assertNotIn("DOI", a["missing_recommended"])
        bad = vr.build_format_audit(
            {"title": "Bad DOI Paper", "authors": "A", "source": "J",
             "year": 2022, "doi": "10.1/x"},
            {"title": "Bad DOI Paper", "year": 2022, "tier": "journal"})
        self.assertIn("DOI", bad["missing_recommended"])

    def test_pure_and_deterministic(self):
        ref = dict(_FULL_J)
        out = {"title": ref["title"], "year": 2023, "tier": "journal"}
        before = json.dumps([ref, out], sort_keys=True)
        a = vr.build_format_audit(ref, out)
        b = vr.build_format_audit(ref, out)
        self.assertEqual(a, b)
        self.assertEqual(json.dumps([ref, out], sort_keys=True), before)


class F104_AuditFixes(unittest.TestCase):
    """v9.4.0 审计必修回归锁：标题内 [C]/[US] 不抢占真标识/显式裸码归一/
    D·S·P 核心必需项/markdown 解析保留类型标识与作者/别名/BibTeX 映射/缓存
    异常隔离/渲染畸形输入/年份与作者边界。"""

    def test_title_brackets_do_not_hijack_marker(self):
        ref = dict(_FULL_J, raw="Smith A. Study of vitamin [C] metabolism[J]. "
                                "J Test, 2023, 10(2): 100-110.")
        a = vr.build_format_audit(ref, {"title": ref["title"], "year": 2023,
                                        "tier": "journal"})
        self.assertEqual(a["type"], "J")
        self.assertEqual(a["type_marker"], "[J]")
        self.assertTrue(a["type_marker_ok"])
        self.assertFalse(a["type_inferred"])
        self.assertTrue(a["compliant"])
        ref2 = dict(_FULL_J, raw="Smith A. A [US] survey of things[J]. "
                                 "J Test, 2023.")
        b = vr.build_format_audit(ref2, {"title": ref2["title"], "year": 2023,
                                         "tier": "journal"})
        self.assertEqual(b["type_marker"], "[J]")
        self.assertTrue(b["type_marker_ok"])
        self.assertTrue(b["compliant"])

    def test_explicit_fields_accept_bare_and_lowercase(self):
        out = {"title": "A Paper Title Here", "year": 2023, "tier": "journal"}
        for fld, val, base, mk in (
                ("gbt_type", "D", "D", "[D]"),
                ("type_marker", "J", "J", "[J]"),
                ("format_type", "EB/OL", "EB", "[EB/OL]"),
                ("gbt_type", "j", "J", "[J]"),
                ("type_marker", "[j]", "J", "[J]"),
                ("gbt_type", "M/CD", "M", "[M/CD]")):
            a = vr.build_format_audit(dict(_FULL_J, **{fld: val}), out)
            self.assertEqual(a["type"], base, (fld, val))
            self.assertEqual(a["type_marker"], mk, (fld, val))
            self.assertTrue(a["type_marker_ok"], (fld, val))
            self.assertFalse(a["type_inferred"], (fld, val))
        bad = vr.build_format_audit(dict(_FULL_J, gbt_type="Q"), out)
        self.assertFalse(bad["type_marker_ok"])
        self.assertFalse(bad["compliant"])

    def test_core_required_rules_for_d_s_p(self):
        out = {"year": 2022, "tier": ""}
        d = vr.build_format_audit(
            {"title": "A Thesis Title Here", "authors": "Zhang S",
             "year": 2022, "gbt_type": "D"}, out)
        self.assertIn("学位授予单位", d["missing_required"])
        self.assertFalse(d["compliant"])
        s = vr.build_format_audit(
            {"title": "A Standard Title", "year": 2022, "gbt_type": "S"}, out)
        self.assertIn("标准号", s["missing_required"])
        self.assertFalse(s["compliant"])
        p = vr.build_format_audit(
            {"title": "A Patent Title", "year": 2022, "gbt_type": "P"}, out)
        self.assertIn("专利号", p["missing_required"])
        self.assertFalse(p["compliant"])
        ok_p = vr.build_format_audit(
            {"title": "A Patent Title", "year": 2022, "patent_no": "CN123456A",
             "authors": "Li M", "gbt_type": "P"}, out)
        self.assertEqual(ok_p["missing_required"], [])
        self.assertTrue(ok_p["compliant"])

    def test_markdown_parse_keeps_marker_and_authors(self):
        doc = ("参考文献\n\n"
               "[1] Zhang S. A Thesis on Testing Methods[D]. Beijing: "
               "Peking University, 2022.\n"
               "[2] 中华医学会儿科学分会,等. 儿童毛细支气管炎管理临床实践指南"
               "(2024版)[J]. 中华儿科杂志, 2024, 62(11): 1030-1042. "
               "PMID: 39429074.\n"
               "[3] GB/T 7714-2025 信息与文献 参考文献著录规则[S]. "
               "北京: 中国标准出版社, 2025.\n")
        refs = vr.parse_markdown_refs(doc)
        by_mk = {r.get("type_marker"): r for r in refs}
        self.assertIn("[D]", by_mk)
        self.assertIn("[J]", by_mk)
        self.assertIn("Zhang S", by_mk["[D]"].get("authors", ""))
        self.assertIn("中华医学会", by_mk["[J]"].get("authors", ""))
        fa = vr.build_format_audit(by_mk["[D]"],
                                   {"title": by_mk["[D]"]["title"],
                                    "year": 2022, "tier": ""})
        self.assertEqual(fa["type"], "D")
        self.assertFalse(fa["type_inferred"])
        self.assertNotIn("作者", fa["missing_required"])
        self.assertNotIn("题名", fa["missing_required"])

    def test_pages_alias_and_bibtex_fields(self):
        a = vr.build_format_audit(
            {"title": "Alias Page Paper", "authors": "Li M", "source": "J",
             "year": 2022, "volume": "3", "issue": "4", "page_number": "1-9",
             "doi": "10.1000/xy"}, {"title": "Alias Page Paper", "year": 2022,
                                    "tier": "journal"})
        self.assertNotIn("页码", a["missing_recommended"])
        self.assertEqual(a["grade"], "compliant")
        refs = vr.parse_bibtex(
            "@article{k1, title={A BibTeX Article Title}, author={Smith, A and Doe, B},"
            " journal={J Test}, year={2023}, volume={10}, number={2},"
            " pages={100--110}, publisher={Test Press}, isbn={978-0-306-40615-7},"
            " doi={10.1000/abc}}")
        r = refs[0]
        self.assertEqual((r.get("volume"), r.get("issue"), r.get("pages")),
                         ("10", "2", "100--110"))
        self.assertEqual(r.get("publisher"), "Test Press")
        self.assertEqual(r.get("isbn"), "978-0-306-40615-7")

    def test_cache_hit_exception_isolation(self):
        import contextlib
        import io
        import unittest.mock as mk
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "r.json")
            json.dump([{"title": "Cached Paper Title", "doi": "10.1000/cch",
                        "year": 2023, "source": "J", "authors": "A"}],
                      open(refs, "w", encoding="utf-8"))
            cached = {"index": 1, "title": "Cached Paper Title", "url": "",
                      "doi": "10.1000/cch", "pmid": "", "arxiv": "",
                      "source": "J", "year": 2023, "tier": "journal",
                      "semantic": "", "verdict": "verified", "http_status": 200,
                      "note": "", "needs_human_check": False, "checks": {},
                      "semantic_audit": None,
                      "format_audit": {"type": "J", "score": 0,
                                       "grade": "non_compliant",
                                       "deductions": [], "missing_required": []}}
            with mk.patch.object(vr, "_dc_get", return_value=(cached, 1.0)), \
                    mk.patch.object(vr, "build_field_audit",
                                    side_effect=RuntimeError("boom")), \
                    mk.patch.object(vr, "verify_one",
                                    side_effect=AssertionError("不应重验")):
                with contextlib.redirect_stdout(io.StringIO()):
                    vr.main_with_args([
                        "--refs", refs, "--workers", "1",
                        "--cache-path", os.path.join(d, "c.sqlite3"),
                        "--out", os.path.join(d, "o.md"),
                        "--json-out", os.path.join(d, "o.json")])
            j = json.load(open(os.path.join(d, "o.json"), encoding="utf-8"))
            r0 = j["results"][0]
            # field_audit 失败置空；format_audit 仍应被重建（非缓存的 OLD 值）
            self.assertEqual(r0["field_audit"], {})
            self.assertIsInstance(r0["format_audit"], dict)
            self.assertEqual(r0["format_audit"].get("type"), "J")
            self.assertNotEqual(r0["format_audit"].get("score"), 0)

    def test_render_and_summary_malformed_inputs(self):
        md = vr.render_format_md([
            {"index": 1, "title": "Bad\nTitle | Pipe", "format_audit": {
                "type": "J", "type_marker": "", "type_marker_ok": None,
                "score": "abc", "grade": "unknown", "deductions": "bad",
                "missing_required": []}},
            {"index": 2, "title": "Missing FA", "format_audit": "bad"},
            "not a dict",
        ])
        self.assertIn("Bad Title \\| Pipe", md)
        self.assertNotIn("Bad\nTitle", md)
        self.assertIn("构建失败", md)
        sm = vr.build_format_summary([
            {"format_audit": {"grade": "unknown", "score": "abc"}},
            {"format_audit": {"grade": "compliant", "score": 90}},
            {"format_audit": {}},
        ])
        self.assertEqual((sm["n"], sm["compliant"], sm["non_compliant"],
                          sm["n_failed"]), (2, 1, 1, 1))
        self.assertEqual(sm["avg_score"], 45.0)

    def test_year_and_author_edge_values(self):
        a = vr.build_format_audit(
            {"title": "Edge Year Paper", "authors": [None, ""], "source": "J",
             "year": "0.0", "doi": "10.1000/abc"},
            {"title": "Edge Year Paper", "year": "0.0", "tier": "journal"})
        self.assertIn("作者", a["missing_required"])
        self.assertIn("年", a["missing_required"])


class F104_Wiring(unittest.TestCase):
    def test_verify_one_carries_format_audit_offline(self):
        r = vr.verify_one({"title": "Paper", "doi": "10.1000/abc", "source": "J",
                           "year": 2023}, 1, True, 5.0)
        fa = r.get("format_audit")
        self.assertIsInstance(fa, dict)
        self.assertIn("score", fa)
        self.assertEqual(r["verdict"], "partial")  # offline 封顶不变
        self.assertNotIn("格式审计", r.get("note") or "")

    def test_cli_format_flag_note_summary_sidecar(self):
        import contextlib
        import io
        import unittest.mock as mk
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "r.json")
            json.dump([{"title": "A Paper", "doi": "10.1000/abc"}],
                      open(refs, "w", encoding="utf-8"))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = vr.main_with_args([
                    "--refs", refs, "--offline", "--format-audit",
                    "--out", os.path.join(d, "o.md"),
                    "--json-out", os.path.join(d, "o.json")])
            self.assertIn(rc, (0, 1))
            out = buf.getvalue()
            self.assertIn("[format-audit]", out)
            self.assertIn("合规报告", out)
            j = json.load(open(os.path.join(d, "o.json"), encoding="utf-8"))
            self.assertIn("format_summary", j)
            self.assertIn("avg_score", j["format_summary"])
            r0 = j["results"][0]
            self.assertIn("格式审计", r0.get("note") or "")
            self.assertIn("format_audit", r0)
            side = open(os.path.join(d, "o.FORMAT.md"), encoding="utf-8").read()
            self.assertIn("格式合规审计", side)
            self.assertIn("A Paper", side)

    def test_cli_default_no_format_note_or_sidecar(self):
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "r.json")
            json.dump([{"title": "A Paper", "doi": "10.1000/abc"}],
                      open(refs, "w", encoding="utf-8"))
            vr.main_with_args(["--refs", refs, "--offline",
                               "--out", os.path.join(d, "o.md"),
                               "--json-out", os.path.join(d, "o.json")])
            j = json.load(open(os.path.join(d, "o.json"), encoding="utf-8"))
            r0 = j["results"][0]
            self.assertIn("format_audit", r0)  # 结构字段始终在
            self.assertNotIn("格式审计", r0.get("note") or "")
            self.assertNotIn("format_summary", j)
            self.assertFalse(os.path.isfile(os.path.join(d, "o.FORMAT.md")))

    def test_cli_note_append_and_fail_counter(self):
        import contextlib
        import io
        import unittest.mock as mk
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "r.json")
            json.dump([{"title": "P1", "doi": "10.1/a"},
                       {"title": "P2", "doi": "10.1/b"}],
                      open(refs, "w", encoding="utf-8"))

            def fake(ref, i, off, to, med=False):
                if i == 2:
                    return {"index": 2, "title": "P2", "url": "", "doi": "10.1/b",
                            "pmid": "", "arxiv": "", "source": "", "year": None,
                            "tier": "-", "semantic": "", "verdict": "unverified",
                            "http_status": None, "note": "前序", "needs_human_check": False,
                            "checks": {}, "semantic_audit": None}
                return {"index": 1, "title": "P1", "url": "", "doi": "10.1/a",
                        "pmid": "", "arxiv": "", "source": "J", "year": 2023,
                        "tier": "journal", "semantic": "", "verdict": "verified",
                        "http_status": 200, "note": "前序", "needs_human_check": False,
                        "checks": {}, "semantic_audit": None,
                        "format_audit": {"type": "J", "type_marker": "",
                                         "type_marker_ok": None, "type_inferred": True,
                                         "missing_required": ["题名"],
                                         "missing_recommended": [],
                                         "deductions": [{"field": "题名", "points": 20,
                                                         "level": "required"}],
                                         "score": 80, "grade": "partial",
                                         "compliant": False}}
            err = io.StringIO()
            buf = io.StringIO()
            with mk.patch.object(vr, "verify_one", side_effect=fake):
                with contextlib.redirect_stdout(buf), \
                        contextlib.redirect_stderr(err):
                    rc = vr.main_with_args(["--refs", refs, "--offline",
                                            "--format-audit",
                                            "--out", os.path.join(d, "o.md"),
                                            "--json-out", os.path.join(d, "o.json")])
            self.assertIn(rc, (0, 1))
            j = json.load(open(os.path.join(d, "o.json"), encoding="utf-8"))
            h0 = j["results"][0]["note"]
            self.assertTrue(h0.startswith("前序；格式审计"))
            self.assertIn("format_audit 缺失", err.getvalue())
            self.assertIn("部分合规 1", buf.getvalue())

    def test_corpus_format_notice(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            json.dump([{"title": "P1", "doi": "10.1/a"}],
                      open(os.path.join(d, "a.json"), "w", encoding="utf-8"))
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                vr.main_with_args(["--corpus", d, "--format-audit", "--offline",
                                   "--out", os.path.join(d, "c.md")])
            self.assertIn("--format-audit 在语料库模式不转发", err.getvalue())

    def test_follower_cache_source_wired(self):
        src = open(os.path.join(SK, "scripts", "ch_cli.py"),
                   encoding="utf-8").read()
        self.assertIn("build_format_audit(refs[j - 1], r)", src)
        self.assertIn("build_format_audit(ref, r)", src)


class F104_Integration(unittest.TestCase):
    def test_skill_rows_budget_and_dual_copy(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        self.assertIn("--format-audit", en)
        zh_p = os.path.join(SK, "SKILL_ZH.md")
        if os.path.exists(zh_p):  # 包态可缺席（policy②：自洽降级）
            zh = open(zh_p, encoding="utf-8").read()
            self.assertIn("--format-audit", zh)
        try:
            sys.path.insert(0, HERE)
            import skill_budget
        except ImportError:  # 包态无 dev-only 预算模块
            skill_budget = None
        if skill_budget is not None:
            self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])
            if os.path.exists(zh_p):
                self.assertLessEqual(len(zh.splitlines()),
                                     skill_budget.BUD["zh"])
        import hashlib
        from pathlib import Path
        for f in ("ch_verify.py", "ch_cli.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")

    def test_version_pin(self):
        self.assertEqual(vr.VERSION, "10.7.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
