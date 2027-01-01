#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v9.2.0 可恢复性候选锁（F102）——CiteResolve 吸收。

锁面：Crossref/OpenAlex 双源题名检索解析/相似度阈值≥0.75/DOI 去重合并来源/
排序限额/短题名空返/annotate_recover 只碰 invalid/unverified 且判定零改写/
render 表格/CLI --recover 离线跳过（不联网零候选）/SKILL 行/预算双副本。"""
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


class Resp:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.body


_CR = json.dumps({"message": {"items": [
    {"DOI": "10.1000/real-one", "title": ["A Great Paper About Things"],
     "issued": {"date-parts": [[2023, 1]]}},
    {"DOI": "10.1000/real-two", "title": ["Unrelated Other Work"],
     "issued": {"date-parts": [[2020]]}},
]}}).encode()


class F102_SearchParse(unittest.TestCase):
    def test_crossref_parse(self):
        with unittest.mock.patch.object(vr.urllib.request, "urlopen",
                                        side_effect=lambda req, timeout=None: Resp(_CR)):
            out = vr.crossref_title_search("A Great Paper About Things", 3, 5)
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0]["doi"], "10.1000/real-one")
        self.assertEqual(out[0]["year"], 2023)
        self.assertEqual(out[0]["source"], "crossref")

    def test_crossref_network_error_empty(self):
        def boom(req, timeout=None):
            raise OSError("x")
        with unittest.mock.patch.object(vr.urllib.request, "urlopen", side_effect=boom):
            self.assertEqual(vr.crossref_title_search("Some Long Paper Title"), [])

    def test_crossref_short_title_empty(self):
        self.assertEqual(vr.crossref_title_search("abc", 3, 5), [])

    def test_openalex_parse_strips_https_doi(self):
        rec = {"results": [
            {"display_name": "A Great Paper About Things",
             "publication_year": 2023, "doi": "https://doi.org/10.1000/real-one"},
        ]}
        with unittest.mock.patch.object(vr, "_openalex_fetch", return_value=rec):
            out = vr.openalex_title_search("A Great Paper About Things", 3, 5)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["doi"], "10.1000/real-one")
        self.assertEqual(out[0]["source"], "openalex")


class F102_RecoverCandidates(unittest.TestCase):
    def test_dedupe_merge_source_and_sorted(self):
        cr = [{"source": "crossref", "doi": "10.1000/a",
               "title": "A Great Paper About Things", "year": 2023}]
        oa = [{"source": "openalex", "doi": "10.1000/a",
               "title": "A Great Paper About Things", "year": 2023},
              {"source": "openalex", "doi": "10.1000/b",
               "title": "A Great Paper About Things Truly", "year": 2024}]
        with unittest.mock.patch.object(vr, "crossref_title_search", return_value=cr), \
                unittest.mock.patch.object(vr, "openalex_title_search", return_value=oa):
            cands = vr.recover_candidates({"title": "A Great Paper About Things"})
        self.assertEqual(cands[0]["doi"], "10.1000/a")
        self.assertIn("crossref", cands[0]["source"])
        self.assertIn("openalex", cands[0]["source"])
        self.assertGreaterEqual(cands[0]["score"], 0.99)
        self.assertTrue(all(c["score"] >= 0.75 for c in cands))

    def test_low_similarity_filtered(self):
        cr = [{"source": "crossref", "doi": "10.1000/x",
               "title": "Completely Different Work", "year": 2020}]
        with unittest.mock.patch.object(vr, "crossref_title_search", return_value=cr), \
                unittest.mock.patch.object(vr, "openalex_title_search", return_value=[]):
            self.assertEqual(vr.recover_candidates({"title": "A Great Paper About Things"}), [])

    def test_short_or_empty_title_empty(self):
        self.assertEqual(vr.recover_candidates({"title": "abc"}), [])
        self.assertEqual(vr.recover_candidates({}), [])
        self.assertEqual(vr.recover_candidates(None), [])

    def test_limit_three(self):
        cands = [{"source": "crossref", "doi": f"10.1000/{i}",
                  "title": "A Great Paper About Things", "year": 2023}
                 for i in range(6)]
        with unittest.mock.patch.object(vr, "crossref_title_search", return_value=cands), \
                unittest.mock.patch.object(vr, "openalex_title_search", return_value=[]):
            out = vr.recover_candidates({"title": "A Great Paper About Things"})
        self.assertEqual(len(out), 3)


class F102_AnnotateRender(unittest.TestCase):
    def test_annotate_recover_only_invalid_unverified(self):
        results = [
            {"index": 1, "title": "A Great Paper About Things", "verdict": "invalid"},
            {"index": 2, "title": "A Great Paper About Things", "verdict": "verified"},
            {"index": 3, "title": "A Great Paper About Things", "verdict": "unverified"},
            {"index": 4, "title": "A Great Paper About Things", "verdict": "partial"},
        ]
        fake = [{"source": "crossref", "doi": "10.1000/a",
                 "title": "A Great Paper About Things", "year": 2023, "score": 1.0}]
        with unittest.mock.patch.object(vr, "recover_candidates", return_value=fake):
            st = vr.annotate_recover(results, 5)
        self.assertEqual(st["n_searched"], 2)
        self.assertEqual(st["n_with_candidates"], 2)
        self.assertIn("recovery_candidates", results[0])
        self.assertNotIn("recovery_candidates", results[1])
        self.assertIn("recovery_candidates", results[2])
        self.assertNotIn("recovery_candidates", results[3])
        # 判定零改写
        self.assertEqual(results[0]["verdict"], "invalid")
        self.assertEqual(results[2]["verdict"], "unverified")

    def test_render_md(self):
        results = [{"index": 1, "title": "Old Title", "verdict": "invalid",
                    "recovery_candidates": [
                        {"source": "crossref+openalex", "doi": "10.1000/a",
                         "title": "Real Paper", "year": 2023, "score": 0.95}]}]
        md = vr.render_recover_md(results)
        self.assertIn("可恢复性候选（F102）", md)
        self.assertIn("10.1000/a", md)
        self.assertIn("| 1 | Old Title | Real Paper |", md)
        self.assertIn("不改变任何判定", md)

    def test_render_md_no_candidates(self):
        md = vr.render_recover_md([{"index": 1, "verdict": "invalid"}])
        self.assertIn("候选 0 条", md)
        self.assertNotIn("| # | 原题名", md)


class F102_AuditFixes(unittest.TestCase):
    """审计必修回归锁：JSON 落盘时序/解析健壮/HTTPError 不熔断/mailto/429/
    corpus 声明/strict。"""

    def test_online_cli_json_and_recover_md(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "A Great Paper About Things",
                        "doi": "10.1/bad"}], open(refs, "w", encoding="utf-8"))

            def fake_verify(ref, i, offline, timeout, medical=False):
                return {"index": i, "title": ref.get("title", ""), "url": "",
                        "doi": "10.1/bad", "pmid": "", "arxiv": "",
                        "source": "J", "year": 2023, "tier": "journal",
                        "semantic": "", "verdict": "invalid",
                        "http_status": None, "note": "bad doi",
                        "needs_human_check": False, "checks": {},
                        "semantic_audit": None}
            fake = [{"source": "crossref+openalex", "doi": "10.1000/real",
                     "title": "A Great Paper About Things", "year": 2023,
                     "score": 1.0}]
            buf = io.StringIO()
            with unittest.mock.patch.object(
                    vr, "verify_one", side_effect=fake_verify), \
                    unittest.mock.patch.object(vr, "recover_candidates",
                                               return_value=fake):
                with contextlib.redirect_stdout(buf):
                    rc = vr.main_with_args(["--refs", refs, "--recover",
                                            "--no-cache", "--out",
                                            os.path.join(d, "r.md"),
                                            "--json-out",
                                            os.path.join(d, "r.json")])
            self.assertIn(rc, (0, 1))
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            self.assertIn("recovery_candidates", j["results"][0])
            self.assertEqual(j["results"][0]["recovery_candidates"][0]["doi"],
                             "10.1000/real")
            self.assertTrue(os.path.isfile(os.path.join(d, "r.recover.md")))
            self.assertIn("[recover]", buf.getvalue())

    def test_offline_no_recover_md_file(self):
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "A Great Paper About Things", "doi": "10.1/bad"}],
                      open(refs, "w", encoding="utf-8"))
            rc = vr.main_with_args(["--refs", refs, "--offline", "--recover",
                                    "--out", os.path.join(d, "r.md"),
                                    "--json-out", os.path.join(d, "r.json")])
            self.assertFalse(os.path.isfile(os.path.join(d, "r.recover.md")))

    def test_malformed_crossref_responses_safe(self):
        cases = [b"[]", b'{"message": {"items": {"a": 1}}}',
                 b'{"message": {"items": "str"}}',
                 b'{"message": {"items": [{"DOI": "10.1/x", "title": ["T"], "issued": ["bad"]}]}}',
                 b'{"message": {"items": [{"DOI": "10.1/x", "title": ["T"], '
                 b'"issued": {"date-parts": {"a": 1}}}]}}',
                 b'{"message": {"items": [{"DOI": "10.1/x", "title": ["T"], '
                 b'"issued": {"date-parts": "2023-01-01"}}]}}']
        for body in cases:
            with unittest.mock.patch.object(
                    vr.urllib.request, "urlopen",
                    side_effect=lambda req, timeout=None, b=body: Resp(b)), \
                    unittest.mock.patch.object(vr, "_f102_rate_wait",
                                               return_value=None):
                out = vr.crossref_title_search("A Great Paper About Things")
            self.assertIsInstance(out, list)
        # date-parts 字符串不得解析出 year=2
        body = json.dumps({"message": {"items": [{
            "DOI": "10.1/x", "title": ["T"],
            "issued": {"date-parts": "2023-01-01"}}]}}).encode()
        with unittest.mock.patch.object(
                vr.urllib.request, "urlopen",
                side_effect=lambda req, timeout=None: Resp(body)), \
                unittest.mock.patch.object(vr, "_f102_rate_wait",
                                           return_value=None):
            out = vr.crossref_title_search("A Great Paper About Things")
        self.assertEqual(out[0]["year"], None)

    def test_openalex_httperror_not_circuit_breaker(self):
        import urllib.error
        calls = []

        class FakeHTTPError(urllib.error.HTTPError):
            pass

        err = urllib.error.HTTPError("http://x", 429, "Too Many", {}, None)
        with unittest.mock.patch.object(vr, "_openalex_fetch",
                                        side_effect=err), \
                unittest.mock.patch.object(vr, "_cb_record",
                                           side_effect=lambda url, failed: calls.append(failed)):
            out = vr.openalex_title_search("A Great Paper About Things")
        self.assertEqual(out, [])
        self.assertEqual(calls, [False], "HTTPError 不得记传输失败")

    def test_crossref_mailto_polite(self):
        seen = []
        body = json.dumps({"message": {"items": []}}).encode()
        old_mail = vr._OPTS.get("mailto")
        try:
            vr._OPTS["mailto"] = "tester@example.org"
            with unittest.mock.patch.object(
                    vr.urllib.request, "urlopen",
                    side_effect=lambda req, timeout=None: (
                        seen.append(str(getattr(req, "full_url", req))),
                        Resp(body))[1]), \
                    unittest.mock.patch.object(vr, "_f102_rate_wait",
                                               return_value=None):
                vr.crossref_title_search("A Great Paper About Things")
        finally:
            if old_mail is None:
                vr._OPTS.pop("mailto", None)
            else:
                vr._OPTS["mailto"] = old_mail
        self.assertIn("mailto=", seen[0])

    def test_annotate_short_title_not_counted_searched(self):
        results = [{"index": 1, "title": "abc", "verdict": "invalid"}]
        st = vr.annotate_recover(results, 5)
        self.assertEqual(st["n_searched"], 0)
        self.assertEqual(st["n_with_candidates"], 0)

    def test_corpus_recover_warning(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            cd = os.path.join(d, "c")
            os.makedirs(cd)
            with open(os.path.join(cd, "a.json"), "w", encoding="utf-8") as f:
                json.dump([{"title": "T", "doi": "10.1/x"}], f)
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                vr.main_with_args(["--corpus", cd, "--offline", "--recover",
                                   "--out", os.path.join(d, "r.md"),
                                   "--json-out", os.path.join(d, "r.json")])
            self.assertIn("[corpus] --recover", err.getvalue())

    def test_dedupe_exact_merged_source(self):
        cr = [{"source": "crossref", "doi": "10.1000/a",
               "title": "A Great Paper About Things", "year": 2023}]
        oa = [{"source": "openalex", "doi": "10.1000/a",
               "title": "A Great Paper About Things", "year": 2023}]
        with unittest.mock.patch.object(vr, "crossref_title_search", return_value=cr), \
                unittest.mock.patch.object(vr, "openalex_title_search", return_value=oa):
            cands = vr.recover_candidates({"title": "A Great Paper About Things"})
        self.assertEqual(len(cands), 1)
        self.assertEqual(cands[0]["source"], "crossref+openalex")
        self.assertEqual(cands[0]["score"], 1.0)


class F102_CLI(unittest.TestCase):
    def test_offline_skip_and_flag_in_help(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "A Great Paper About Things", "doi": "10.1/bad"}],
                      open(refs, "w", encoding="utf-8"))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = vr.main_with_args(["--refs", refs, "--offline", "--recover",
                                        "--out", os.path.join(d, "r.md"),
                                        "--json-out", os.path.join(d, "r.json")])
            self.assertIn(rc, (0, 1))
            self.assertIn("[recover] 离线模式跳过", buf.getvalue())
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            self.assertNotIn("recovery_candidates", j["results"][0])

    def test_skill_rows_and_version(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        zh = open(os.path.join(SK, "SKILL_ZH.md"), encoding="utf-8").read()
        self.assertIn("--recover", en)
        self.assertIn("--recover", zh)
        self.assertEqual(vr.VERSION, "10.7.0")
        sys.path.insert(0, HERE)
        import skill_budget
        self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])
        self.assertLessEqual(len(zh.splitlines()), skill_budget.BUD["zh"])

    def test_budget_and_dual_copy(self):
        import hashlib
        from pathlib import Path
        for f in ("ch_registry.py", "ch_cli.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")


if __name__ == "__main__":
    unittest.main(verbosity=2)
