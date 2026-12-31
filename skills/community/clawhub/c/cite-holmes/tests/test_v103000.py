#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v10.3.0 近重复参考文献合并建议锁（F113）——--dedupe-list。"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402


def _r(i, title="", doi="", pmid="", arxiv="", verdict="partial", year=2023,
       authors="", source="J", pages="1-9"):
    return {"index": i, "title": title, "doi": doi, "pmid": pmid, "arxiv": arxiv,
            "verdict": verdict, "year": year, "authors": authors, "source": source,
            "pages": pages, "url": "", "checks": {}}


class F113_Cluster(unittest.TestCase):
    def test_same_doi_variants_and_canonical_rank(self):
        res = [
            _r(1, "A Study Of Things", doi="10.1000/ABC", verdict="partial"),
            _r(2, "A Study Of Things", doi="https://doi.org/10.1000/abc",
               verdict="verified"),
            _r(3, "A Study Of Things", doi="doi:10.1000/abc.", verdict="verified",
               authors="Smith A", pages="1-9"),
        ]
        d = vr.cluster_duplicate_refs(res)
        self.assertEqual(d["n_groups"], 1)
        self.assertEqual(d["n_redundant"], 2)
        g = d["groups"][0]
        self.assertEqual(g["canonical_index"], 3)  # verified + 字段更全
        self.assertEqual(sorted(m["index"] for m in g["members"]), [1, 2, 3])
        self.assertIn("同 DOI", g["reasons"])

    def test_same_pmid_arxiv_and_exact_title(self):
        res = [
            _r(1, "Title One Long Enough Here", pmid="12345678"),
            _r(2, "Different Title Text", pmid="12345678"),
            _r(3, "Arxiv Paper One Title", arxiv="2103.12345"),
            _r(4, "Arxiv Paper One Title", arxiv="2103.12345"),
            _r(5, "Exact Title Match Study", doi="10.1000/x1"),
            _r(6, "Exact title match study!", doi="10.1000/x2"),
        ]
        d = vr.cluster_duplicate_refs(res)
        self.assertEqual(d["n_groups"], 3)
        reasons = [set(g["reasons"]) for g in d["groups"]]
        self.assertIn("同 PMID", reasons[0])
        self.assertIn("同 arXiv", reasons[1])
        self.assertIn("题名完全相同", reasons[2])

    def test_fuzzy_title_with_guard(self):
        res = [
            _r(1, "Deep Learning for Medical Image Segmentation",
               doi="10.1000/a", year=2023, authors="Smith A"),
            _r(2, "Deep Learning for Medical Image Segmentation of Tumors",
               doi="10.1000/b", year=2023, authors="Smith A"),
        ]
        d = vr.cluster_duplicate_refs(res, sim_threshold=0.8)
        self.assertEqual(d["n_groups"], 1)
        g = d["groups"][0]
        self.assertTrue(any(x.startswith("近似题名(") for x in g["reasons"]))
        self.assertIsNotNone(g["max_title_sim"])
        # 不同作者+不同年份 → 不合并（即使题名相近）
        res2 = [
            _r(1, "Deep Learning for Medical Image Segmentation",
               doi="10.1000/a", year=2020, authors="Smith A"),
            _r(2, "Deep Learning for Medical Image Segmentation of Tumors",
               doi="10.1000/b", year=2024, authors="Jones B"),
        ]
        self.assertEqual(vr.cluster_duplicate_refs(res2, sim_threshold=0.8)["n_groups"], 0)
        # 短题名不做模糊合并
        res3 = [_r(1, "Short Title A", doi="10.1000/a"),
                _r(2, "Short Title B", doi="10.1000/b")]
        self.assertEqual(vr.cluster_duplicate_refs(res3, sim_threshold=0.8)["n_groups"], 0)

    def test_no_duplicates_pure_and_malformed(self):
        res = [_r(1, "Alpha Paper Title"), _r(2, "Beta Paper Title")]
        before = json.dumps(res, sort_keys=True)
        d = vr.cluster_duplicate_refs(res)
        self.assertEqual((d["n_groups"], d["n_redundant"]), (0, 0))
        self.assertEqual(vr.cluster_duplicate_refs([])["n_groups"], 0)
        self.assertEqual(json.dumps(res, sort_keys=True), before)
        d2 = vr.cluster_duplicate_refs([None, "x", _r(1, "One"), _r(2, "Two")])
        self.assertEqual(d2["n_groups"], 0)
        d3 = vr.cluster_duplicate_refs(None)
        self.assertEqual(d3["n_groups"], 0)


class F113_Render(unittest.TestCase):
    def test_render_and_escape(self):
        res = [_r(1, "Paper A | Pipe", doi="10.1000/a", verdict="partial"),
               _r(2, "Paper A | Pipe", doi="10.1000/a", verdict="verified")]
        d = vr.cluster_duplicate_refs(res)
        md = vr.render_dedupe_md(d)
        self.assertIn("# 近重复参考文献合并建议（F113）", md)
        self.assertIn("组数 1；冗余条目 1", md)
        self.assertIn("Paper A \\| Pipe", md)
        self.assertIn("建议保留 #2", md)
        self.assertIn("同 DOI", md)
        empty = vr.render_dedupe_md({"n_groups": 0, "n_redundant": 0, "groups": []})
        self.assertIn("（未发现重复/近重复条目）", empty)
        self.assertIsInstance(vr.render_dedupe_md(None), str)
        self.assertIsInstance(vr.render_dedupe_md({"groups": [1, {"members": [None]}]}), str)


class F113_CLI(unittest.TestCase):
    def test_cli_sidecar_json_summary_and_default_off(self):
        refs = [_r(1, "A Study Of Things", doi="10.1000/abc", verdict="partial"),
                _r(2, "A Study Of Things", doi="10.1000/abc", verdict="verified")]
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "refs.json")
            json.dump([{"title": "A Study Of Things", "doi": "10.1000/abc"},
                       {"title": "A Study Of Things", "doi": "10.1000/abc"},
                       {"title": "Other Paper Title", "doi": "10.1000/xyz"}],
                      open(rp, "w", encoding="utf-8"))
            out = os.path.join(d, "r.md")
            jp = os.path.join(d, "r.json")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = vr.main_with_args(["--refs", rp, "--offline", "--dedupe-list",
                                        "--out", out, "--json-out", jp])
            self.assertEqual(rc, 0)
            self.assertIn("[dedupe] 重复/近重复组 1（冗余条目 1）", buf.getvalue())
            dd = os.path.join(d, "r.DEDUPE.md")
            self.assertTrue(os.path.isfile(dd))
            self.assertIn("F113", open(dd, encoding="utf-8").read())
            j = json.load(open(jp, encoding="utf-8"))
            self.assertIn("dedupe_suggestions", j)
            self.assertEqual(j["dedupe_suggestions"]["n_groups"], 1)
            # 默认无 sidecar/键
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                vr.main_with_args(["--refs", rp, "--offline",
                                   "--out", os.path.join(d, "n.md"),
                                   "--json-out", os.path.join(d, "n.json")])
            self.assertFalse(os.path.exists(os.path.join(d, "n.DEDUPE.md")))
            jn = json.load(open(os.path.join(d, "n.json"), encoding="utf-8"))
            self.assertNotIn("dedupe_suggestions", jn)

    def test_bundle_includes_dedupe_sidecar(self):
        import zipfile
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "refs.json")
            json.dump([{"title": "Same Title Paper", "doi": "10.1000/abc"}],
                      open(rp, "w", encoding="utf-8"))
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = vr.main_with_args(["--refs", rp, "--offline", "--dedupe-list",
                                        "--bundle", "--out",
                                        os.path.join(d, "r.md"),
                                        "--json-out", os.path.join(d, "r.json")])
            self.assertEqual(rc, 0)
            with zipfile.ZipFile(os.path.join(d, "r.bundle.zip")) as zf:
                self.assertIn("r.DEDUPE.md", zf.namelist())


class F113_AuditFixes(unittest.TestCase):
    """v10.3.0 审计必修回归锁：真实结果形状+refs 补字段/同名守卫与保护前缀/
    非拉丁归一/作者解析/标识符归一/上限披露/HTML转义/corpus·stream 提示。"""

    def _real(self, i, title, doi, year, verdict="partial"):
        # verify_one 真实结果形状：无 authors/volume/issue/pages
        return {"index": i, "title": title, "doi": doi, "pmid": "", "arxiv": "",
                "source": "J", "year": year, "verdict": verdict, "checks": {}}

    def test_real_result_shape_guard_uses_refs(self):
        t1 = "Deep Learning for Medical Image Segmentation and Classification"
        t2 = "Deep Learning for Medical Image Segmentation and Classification of Tumors"
        res = [self._real(1, t1, "10.1000/a", 2015),
               self._real(2, t2, "10.1000/b", 2024)]
        # 无 refs：年份冲突且无作者 → 不合并不放行
        d0 = vr.cluster_duplicate_refs(res, sim_threshold=0.9)
        self.assertEqual(d0["n_groups"], 0)
        # refs 提供同作者 → 年份冲突但作者匹配 → 合并
        refs_same = [{"authors": "Smith A"}, {"authors": "Smith A"}]
        d1 = vr.cluster_duplicate_refs(res, sim_threshold=0.9, refs=refs_same)
        self.assertEqual(d1["n_groups"], 1)
        # refs 作者不同 → 不合
        refs_diff = [{"authors": "Smith A"}, {"authors": "Jones B"}]
        d2 = vr.cluster_duplicate_refs(res, sim_threshold=0.9, refs=refs_diff)
        self.assertEqual(d2["n_groups"], 0)

    def test_canonical_completeness_from_refs(self):
        res = [self._real(1, "Same Work Title", "10.1000/x", 2023),
               self._real(2, "Same Work Title", "10.1000/x", 2023)]
        refs = [{"doi": "10.1000/x"},
                {"doi": "10.1000/x", "authors": "Smith A", "volume": "10",
                 "issue": "2", "pages": "1-9"}]
        d = vr.cluster_duplicate_refs(res, refs=refs)
        self.assertEqual(d["n_groups"], 1)
        self.assertEqual(d["groups"][0]["canonical_index"], 2)

    def test_exact_title_guard_and_protected_prefix(self):
        # 同名不同年/不同作者 → 不合
        res = [{"index": 1, "title": "A Study Of Identical Titles", "doi": "10.1/a",
                "year": 2010, "authors": "Smith A", "verdict": "partial"},
               {"index": 2, "title": "A Study Of Identical Titles", "doi": "10.1/b",
                "year": 2022, "authors": "Jones B", "verdict": "partial"}]
        self.assertEqual(vr.cluster_duplicate_refs(res)["n_groups"], 0)
        # 同名同年 → 合并
        res2 = [{"index": 1, "title": "A Study Of Identical Titles", "doi": "10.1/a",
                 "year": 2022, "verdict": "partial"},
                {"index": 2, "title": "A Study Of Identical Titles", "doi": "10.1/b",
                 "year": 2022, "verdict": "partial"}]
        self.assertEqual(vr.cluster_duplicate_refs(res2)["n_groups"], 1)
        # Correction/Erratum 等前缀题名不自动按题名合并（即使同年同作者）
        for pre in ("Correction to:", "Erratum:", "Retraction:", "Editorial:"):
            res3 = [{"index": 1, "title": pre + " Deep Learning Study", "doi": "10.1/a",
                     "year": 2022, "authors": "Smith A"},
                    {"index": 2, "title": pre + " Deep Learning Study", "doi": "10.1/b",
                     "year": 2022, "authors": "Smith A"}]
            self.assertEqual(vr.cluster_duplicate_refs(res3)["n_groups"], 0, pre)

    def test_non_latin_normalization(self):
        res = [{"index": 1, "title": "COVID-19: клиническое исследование",
                "doi": "10.1/a", "year": 2021},
               {"index": 2, "title": "COVID-19: эпидемиология",
                "doi": "10.1/b", "year": 2021}]
        self.assertEqual(vr.cluster_duplicate_refs(res)["n_groups"], 0,
                         "不同俄文标题不应归一后误合并")
        res2 = [{"index": 1, "title": "COVID-19: клиническое исследование",
                 "doi": "10.1/a", "year": 2021},
                {"index": 2, "title": "COVID-19: клиническое исследование",
                 "doi": "10.1/b", "year": 2021}]
        self.assertEqual(vr.cluster_duplicate_refs(res2)["n_groups"], 1)
        # 中文短题名（汉字为主，长度口径减半）同年可合并
        res3 = [{"index": 1, "title": "深度学习研究", "doi": "10.1/a", "year": 2022},
                {"index": 2, "title": "深度学习研究", "doi": "10.1/b", "year": 2022}]
        self.assertEqual(vr.cluster_duplicate_refs(res3)["n_groups"], 1)

    def test_author_parsing_formats(self):
        e1 = vr._f113_author_entries("Smith, John")
        e2 = vr._f113_author_entries("Smith J")
        e3 = vr._f113_author_entries("John Smith")
        self.assertTrue(vr._f113_author_match(e1, e2), (e1, e2))
        self.assertTrue(vr._f113_author_match(e1, e3), (e1, e3))
        self.assertFalse(vr._f113_author_match(
            vr._f113_author_entries("Smith A"),
            vr._f113_author_entries("Smith B")))
        self.assertFalse(vr._f113_author_match(
            vr._f113_author_entries("John Smith"),
            vr._f113_author_entries("John Doe")))

    def test_identifier_normalization(self):
        res = [{"index": 1, "title": "T1", "doi": "10.1000/ABC ."},
               {"index": 2, "title": "T2", "doi": "10.1000/abc"},
               {"index": 3, "title": "T3", "doi": "10.1000/abc)."},
               {"index": 4, "title": "T4", "doi": "(doi:10.1000/abc)"},
               {"index": 5, "title": "T5", "pmid": "PMID: 123"},
               {"index": 6, "title": "T6", "pmid": "123"},
               {"index": 7, "title": "T7", "arxiv": "2103.12345v1"},
               {"index": 8, "title": "T8", "arxiv": "2103.12345"}]
        d = vr.cluster_duplicate_refs(res)
        self.assertEqual(d["n_groups"], 3, d["groups"])
        canon = sorted(g["canonical_index"] for g in d["groups"])
        self.assertEqual(canon, [1, 5, 7])

    def test_limits_and_modes_disclosed(self):
        # >400 且 ≤3000 → blocked；>3000 → skipped 且报告披露
        res500 = [{"index": i, "title": "Unique Title Word%04d Study" % i,
                   "doi": "10.1000/%d" % i, "verdict": "partial"}
                  for i in range(1, 502)]
        d = vr.cluster_duplicate_refs(res500)
        self.assertEqual(d["fuzzy_mode"], "blocked")
        self.assertIn("按题名首词分桶", vr.render_dedupe_md(d))
        res_big = [{"index": i, "title": "Unique Title Word%04d Study" % i,
                    "doi": "10.1000/%d" % i, "verdict": "partial"}
                   for i in range(1, 3004)]
        d2 = vr.cluster_duplicate_refs(res_big)
        self.assertEqual(d2["fuzzy_mode"], "skipped")
        self.assertIn("超过模糊聚类上限", vr.render_dedupe_md(d2))

    def test_render_html_escape_and_none_index(self):
        md = vr.render_dedupe_md({"n_groups": 1, "n_redundant": 1, "groups": [{
            "canonical_index": None,
            "canonical_title": "Same <script>alert(1)</script> & Title",
            "members": [{"index": "1|x", "title": "A <b>B</b>", "doi": "10.1/a",
                         "verdict": "partial"},
                        {"index": None, "title": "C", "doi": "10.1/a",
                         "verdict": "partial"}],
            "reasons": ["同 DOI"]}]})
        self.assertNotIn("<script>", md)
        self.assertIn("&lt;script&gt;", md)
        self.assertIn("&amp;", md)
        self.assertIn("1\\|x", md)
        self.assertIn("#?", md)

    def test_corpus_and_stream_notice(self):
        import unittest.mock  # noqa: F401
        with tempfile.TemporaryDirectory() as d:
            cdir = os.path.join(d, "corpus")
            os.makedirs(cdir)
            json.dump([{"title": "A Paper Title", "doi": "10.1000/abc"}],
                      open(os.path.join(cdir, "a.json"), "w"))
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                vr.main_with_args(["--corpus", cdir, "--offline", "--dedupe-list",
                                   "--out", os.path.join(d, "c.md")])
            self.assertIn("--dedupe-list 在语料库模式不转发", err.getvalue())
            inp = os.path.join(d, "in.jsonl")
            open(inp, "w").write(json.dumps(
                {"title": "A Paper Title", "doi": "10.1000/abc"}) + "\n")
            err2 = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err2):
                vr.main_with_args(["--stream", inp, "--stream-out",
                                   os.path.join(d, "s.jsonl"), "--offline",
                                   "--dedupe-list", "--out",
                                   os.path.join(d, "x.md")])
            self.assertIn("--dedupe-list", err2.getvalue())
            self.assertIn("不适用", err2.getvalue())

    def test_cli_does_not_modify_refs_file(self):
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "refs.json")
            json.dump([{"title": "Same Work Title", "doi": "10.1000/x"},
                       {"title": "Same Work Title", "doi": "10.1000/x"}],
                      open(rp, "w", encoding="utf-8"))
            before = open(rp, "rb").read()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                vr.main_with_args(["--refs", rp, "--offline", "--dedupe-list",
                                   "--out", os.path.join(d, "r.md"),
                                   "--json-out", os.path.join(d, "r.json")])
            self.assertEqual(open(rp, "rb").read(), before)


class F113_Integration(unittest.TestCase):
    def test_skill_and_budget(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        self.assertIn("--dedupe-list", en)
        zh_p = os.path.join(SK, "SKILL_ZH.md")
        if os.path.exists(zh_p):
            self.assertIn("--dedupe-list", open(zh_p, encoding="utf-8").read())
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
        for f in ("ch_graph.py", "ch_cli.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")

    def test_version_pin(self):
        self.assertEqual(vr.VERSION, "10.6.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
