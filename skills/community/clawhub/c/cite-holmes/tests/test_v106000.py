#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v10.6.0 引文清单风险画像锁（F116 --bibliography-audit）。"""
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


def _r(i, **kw):
    d = {"index": i, "title": "A Reasonable Paper Title", "authors": "Smith A",
         "year": 2023, "source": "Journal X", "doi": "10.1000/abc",
         "pmid": "", "arxiv": "", "url": "", "isbn": "", "verdict": "verified",
         "checks": {}}
    d.update(kw)
    return d


class F116_Flags(unittest.TestCase):
    def test_clean_entry_zero_risk(self):
        a = vr.bibliography_audit([_r(1)], year_now=2026)
        self.assertEqual(a["n_entries"], 1)
        e = a["entries"][0]
        self.assertEqual((e["risk"], e["level"], e["flags"]), (0, "low", []))
        self.assertEqual(a["flag_counts"], {})
        self.assertEqual((a["high"], a["medium"], a["low"]), (0, 0, 1))

    def test_structural_flags(self):
        cases = [
            ({"title": ""}, "missing_title"),
            ({"title": "Untitled"}, "placeholder_title"),
            ({"title": "Short"}, "short_title"),
            ({"authors": ""}, "missing_authors"),
            ({"authors": "Unknown"}, "placeholder_author"),
            ({"year": ""}, "missing_year"),
            ({"year": 2099}, "future_year"),
            ({"year": 1700}, "implausible_year"),
            ({"year": "in press"}, "malformed_year"),
            ({"source": ""}, "missing_venue"),
            ({"doi": "", "pmid": "", "arxiv": "", "url": "", "isbn": ""},
             "missing_identifier"),
            ({"doi": "not-a-doi"}, "malformed_doi"),
            ({"pmid": "PMID: abc"}, "malformed_pmid"),
            ({"arxiv": "arXiv:xyz123"}, "malformed_arxiv"),
            ({"url": "ftp://example.org/x"}, "malformed_url"),
            ({"checks": {"retraction": {"retracted": True}}}, "retracted"),
            ({"checks": {"openalex_cross": {"is_retracted": True}}}, "retracted"),
            ({"verdict": "invalid"}, "invalid_verdict"),
            ({"verdict": "unreachable"}, "unreachable_verdict"),
            ({"verdict": "unverified"}, "unverified_verdict"),
            ({"verdict": "partial"}, "partial_verdict"),
        ]
        for kw, fl in cases:
            e = vr.bibliography_audit([_r(1, **kw)], year_now=2026)["entries"][0]
            self.assertIn(fl, e["flags"], (kw, e))
            self.assertGreater(e["risk"], 0, (kw, e))
            self.assertGreaterEqual(e["risk"], vr._F116_RISK_WEIGHTS[fl], kw)

    def test_score_levels_and_cap(self):
        # 多条高权重旗标封顶 100 → high
        bad = _r(1, title="Untitled", authors="", year="", source="", doi="",
                  pmid="", arxiv="", url="", isbn="", verdict="invalid",
                  checks={"retraction": {"retracted": True}})
        e = vr.bibliography_audit([bad], year_now=2026)["entries"][0]
        self.assertEqual(e["risk"], 100)
        self.assertEqual(e["level"], "high")
        # 20-49 medium：missing_title(25)
        m = vr.bibliography_audit([_r(1, title="")], year_now=2026)["entries"][0]
        self.assertEqual((m["risk"], m["level"]), (25, "medium"))
        # low：partial(5)+missing_venue(5) = 10
        l = vr.bibliography_audit([_r(1, source="", verdict="partial")],
                                  year_now=2026)["entries"][0]
        self.assertEqual((l["risk"], l["level"]), (10, "low"))

    def test_refs_merge_and_malformed(self):
        res = [{"index": 1, "title": "A Reasonable Paper Title",
                "doi": "10.1000/abc", "verdict": "verified"}]
        refs = [{"index": 1, "authors": "Smith A", "year": 2023,
                 "source": "Journal X"}]
        e = vr.bibliography_audit(res, refs=refs, year_now=2026)["entries"][0]
        self.assertEqual(e["flags"], [])
        e2 = vr.bibliography_audit(res, refs=None, year_now=2026)["entries"][0]
        self.assertIn("missing_authors", e2["flags"])
        self.assertIn("missing_year", e2["flags"])
        self.assertIn("missing_venue", e2["flags"])
        # 畸形输入不崩
        self.assertEqual(vr.bibliography_audit(None)["n_entries"], 0)
        self.assertEqual(vr.bibliography_audit([None, "x"])["n_entries"], 0)
        self.assertEqual(vr.bibliography_audit([{}])["n_entries"], 1)

    def test_top_risky_order_cap_and_counts(self):
        rs = [_r(i, doi="10.1000/ok%d" % i) for i in range(1, 26)]
        rs[0] = _r(1, title="", authors="")        # 35
        rs[5] = _r(6, doi="bad", title="")         # 25+15=40
        a = vr.bibliography_audit(rs, year_now=2026)
        self.assertEqual(len(a["top_risky"]), 20)
        risks = [e["risk"] for e in a["top_risky"]]
        self.assertEqual(risks, sorted(risks, reverse=True))
        self.assertEqual(a["top_risky"][0]["index"], 6)
        self.assertEqual(a["top_risky"][1]["index"], 1)
        self.assertEqual(a["flag_counts"]["missing_title"], 2)
        self.assertEqual(a["entries"][0]["index"], 1)



class F116_AuditFixes(unittest.TestCase):
    def test_title_sentinel_missing_and_retracted_truthy(self):
        a = vr.bibliography_audit([
            {"index": 1, "title": "(无标题)", "doi": "10.1000/a",
             "verdict": "unverified"}], year_now=2026)
        self.assertIn("missing_title", a["entries"][0]["flags"])
        self.assertNotIn("short_title", a["entries"][0]["flags"])
        e1 = vr.bibliography_audit([
            _r(1, checks={"retraction": {"retracted": "true"}})], year_now=2026)["entries"][0]
        self.assertIn("retracted", e1["flags"])
        e2 = vr.bibliography_audit([
            _r(1, retracted="yes")], year_now=2026)["entries"][0]
        self.assertIn("retracted", e2["flags"])
        # 单独撤稿/无效判定 → high
        self.assertEqual(e1["level"], "high")
        e3 = vr.bibliography_audit([_r(1, verdict="invalid")], year_now=2026)["entries"][0]
        self.assertEqual(e3["level"], "high")

    def test_refs_positional_alignment(self):
        res = [{"index": 1, "title": "", "verdict": "partial"},
               {"index": 2, "title": "Second Paper Title", "verdict": "partial"}]
        refs = [{"index": 9, "authors": "Alpha A", "year": 2021,
                 "source": "J1", "doi": "10.1000/a"},
                {"index": 9, "authors": "Beta B", "year": 2022,
                 "source": "J2", "doi": "10.1000/b"}]
        a = vr.bibliography_audit(res, refs=refs, year_now=2026)
        e1, e2 = a["entries"]
        self.assertNotIn("missing_authors", e1["flags"])
        self.assertNotIn("missing_year", e1["flags"])
        self.assertIn("missing_title", e1["flags"])  # 空题名哨兵归一为缺失
        self.assertNotIn("missing_title", e2["flags"])  # res 题名可回退
        self.assertNotIn("missing_authors", e2["flags"])
        # 稀疏 index 不丢元数据
        a2 = vr.bibliography_audit(res, refs=[{"index": 5, "authors": "A",
                                               "year": 2021, "source": "J"}],
                                   year_now=2026)
        self.assertNotIn("missing_authors", a2["entries"][0]["flags"])

    def test_identifier_year_placeholder_edges(self):
        cases = [
            ({"pmid": "12345678"}, False, "malformed_pmid"),
            ({"pmid": "123"}, True, "malformed_pmid"),
            ({"doi": "(10.1000/abc)"}, False, "malformed_doi"),
            ({"arxiv": "2313.12345"}, True, "malformed_arxiv"),
            ({"arxiv": "https://export.arxiv.org/abs/2301.12345"}, False,
             "malformed_arxiv"),
            ({"year": "2023a"}, False, "malformed_year"),
            ({"year": "-2023"}, True, "malformed_year"),
            ({"title": "Todo sobre la inmunoterapia"}, False, "placeholder_title"),
            ({"title": "免疫治疗研究进展"}, False, "short_title"),
        ]
        for kw, expect, fl in cases:
            e = vr.bibliography_audit([_r(1, **kw)], year_now=2026)["entries"][0]
            self.assertEqual(fl in e["flags"], expect, (kw, e["flags"]))
        # 畸形 results/year_now
        self.assertEqual(vr.bibliography_audit(5)["n_entries"], 0)
        self.assertEqual(vr.bibliography_audit("x")["n_entries"], 0)
        e = vr.bibliography_audit([_r(1, year=2026)], year_now=True)["entries"][0]
        self.assertNotIn("future_year", e["flags"])
        # Top20 披露
        rs = [_r(i, title="", doi="10.1000/%d" % i) for i in range(1, 26)]
        a = vr.bibliography_audit(rs, year_now=2026)
        md = vr.render_biblio_audit_md(a)
        self.assertIn("共 25 条", md)
        self.assertIn("&lt;", md) if "<" in md else None


class F116_Render(unittest.TestCase):
    def test_render_and_malformed(self):
        a = vr.bibliography_audit([
            _r(1, title="Bad <script> | Pipe", doi="not-a-doi", verdict="invalid")],
            year_now=2026)
        md = vr.render_biblio_audit_md(a)
        self.assertIn("# 引文清单风险画像（F116）", md)
        self.assertIn("风险旗标分布", md)
        self.assertIn("&lt;script&gt;", md)
        self.assertIn("Bad &lt;script&gt; \\| Pipe", md)
        self.assertNotIn("<script>", md)
        empty = vr.render_biblio_audit_md({"n_entries": 0})
        self.assertIn("（无风险旗标）", empty)
        self.assertIn("（无条目）", empty)
        self.assertIsInstance(vr.render_biblio_audit_md(None), str)
        self.assertIsInstance(vr.render_biblio_audit_md({
            "flag_counts": {"x": 1}, "top_risky": [None, {"flags": []}]}), str)


class F116_CLI(unittest.TestCase):
    def test_cli_sidecar_json_and_default_off(self):
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "refs.json")
            json.dump([{"title": "A Reasonable Paper Title", "doi": "10.1000/abc",
                        "authors": "Smith A", "year": 2023, "source": "J"},
                       {"title": "", "doi": "not-a-doi"}],
                      open(rp, "w", encoding="utf-8"))
            out, jp = os.path.join(d, "r.md"), os.path.join(d, "r.json")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = vr.main_with_args(["--refs", rp, "--offline",
                                        "--bibliography-audit", "--out", out,
                                        "--json-out", jp])
            self.assertEqual(rc, 0)
            self.assertIn("[biblio] 风险画像 2 条", buf.getvalue())
            sp = os.path.join(d, "r.BIB_AUDIT.md")
            self.assertTrue(os.path.isfile(sp))
            self.assertIn("F116", open(sp, encoding="utf-8").read())
            j = json.load(open(jp, encoding="utf-8"))
            self.assertEqual(j["bibliography_audit"]["n_entries"], 2)
            self.assertGreaterEqual(j["bibliography_audit"]["high"], 1)
            # 默认无 sidecar/键
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                vr.main_with_args(["--refs", rp, "--offline",
                                   "--out", os.path.join(d, "n.md"),
                                   "--json-out", os.path.join(d, "n.json")])
            self.assertFalse(os.path.exists(os.path.join(d, "n.BIB_AUDIT.md")))
            # 归档碰撞守卫（sidecar 路径）
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                rc = vr.main_with_args(["--refs", rp, "--offline",
                                        "--bibliography-audit",
                                        "--archive-db",
                                        os.path.join(d, "r.BIB_AUDIT.md"),
                                        "--out", out])
            self.assertEqual(rc, 2)
            self.assertIn("bibliography-audit", err.getvalue())
            # describe 清单含新旗标
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                vr.main_with_args(["--describe"])
            caps = {f["flag"] for f in json.loads(buf.getvalue())["flags"]}
            self.assertIn("--bibliography-audit", caps)
            jn = json.load(open(os.path.join(d, "n.json"), encoding="utf-8"))
            self.assertNotIn("bibliography_audit", jn)

    def test_bundle_includes_sidecar_and_corpus_notice(self):
        import zipfile
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "refs.json")
            json.dump([{"title": "A Reasonable Paper Title", "doi": "10.1000/abc"}],
                      open(rp, "w", encoding="utf-8"))
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = vr.main_with_args(["--refs", rp, "--offline",
                                        "--bibliography-audit", "--bundle",
                                        "--out", os.path.join(d, "r.md"),
                                        "--json-out", os.path.join(d, "r.json")])
            self.assertEqual(rc, 0)
            with zipfile.ZipFile(os.path.join(d, "r.bundle.zip")) as zf:
                self.assertIn("r.BIB_AUDIT.md", zf.namelist())
            # refs-dir 批量仍可算（单批范围）；corpus 提示不转发
            cdir = os.path.join(d, "corpus")
            os.makedirs(cdir)
            open(os.path.join(cdir, "a.json"), "w", encoding="utf-8").write(
                json.dumps([{"title": "A Reasonable Paper Title",
                             "doi": "10.1000/abc"}]))
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                rc = vr.main_with_args(["--corpus", cdir, "--offline",
                                        "--bibliography-audit",
                                        "--out", os.path.join(d, "c.md")])
            self.assertEqual(rc, 0)
            self.assertIn("--bibliography-audit 在语料库模式不转发", err.getvalue())
            # stream 忽略提示
            sp = os.path.join(d, "in.jsonl")
            open(sp, "w", encoding="utf-8").write(json.dumps(
                {"title": "A Reasonable Paper Title", "doi": "10.1000/abc"}) + "\n")
            err2 = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err2):
                rc = vr.main_with_args(["--stream", sp, "--offline",
                                        "--bibliography-audit",
                                        "--stream-out", os.path.join(d, "o.jsonl")])
            self.assertEqual(rc, 0)
            self.assertIn("--bibliography-audit", err2.getvalue())

    def test_skill_and_budget(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        zh = open(os.path.join(SK, "SKILL_ZH.md"), encoding="utf-8").read()
        self.assertIn("--bibliography-audit", en)
        self.assertIn("--bibliography-audit", zh)
        try:
            sys.path.insert(0, HERE)
            import skill_budget
        except ImportError:
            skill_budget = None
        if skill_budget is not None:
            self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])
            self.assertLessEqual(len(zh.splitlines()), skill_budget.BUD["zh"])
        import hashlib
        from pathlib import Path
        for f in ("ch_graph.py", "ch_cli.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")

    def test_version_pin(self):
        self.assertEqual(vr.VERSION, "10.7.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
