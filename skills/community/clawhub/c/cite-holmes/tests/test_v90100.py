#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v9.1.0 源类型感知字段核验锁（F101）——CiteAnchor source-aware 吸收。

锁面：源类型推断七类（dataset/preprint/book/guideline/journal/web/unknown）——
DOI 前缀/主机/source 词形/official 层；必有面+建议面表；score 完备度；
verify_one 始终带 field_audit（在线离线同）；--field-audit 注记仅旗标模式
（默认零 note 改动）；纯函数不改判定；SKILL/预算/双副本。"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402


def _out(**kw):
    base = {"title": "A Study", "year": 2023, "doi": "", "pmid": "",
            "arxiv": "", "url": "", "source": "J", "tier": "journal"}
    base.update(kw)
    return base


class F101_Kind(unittest.TestCase):
    def _kind(self, ref=None, **kw):
        return vr.build_field_audit(ref or {}, _out(**kw))["kind"]

    def test_dataset_by_doi_prefix(self):
        self.assertEqual(self._kind(doi="10.5281/zenodo.123"), "dataset")
        self.assertEqual(self._kind(doi="10.5061/dryad.abc"), "dataset")

    def test_dataset_by_host(self):
        self.assertEqual(self._kind(url="https://zenodo.org/record/1"),
                         "dataset")

    def test_preprint_by_arxiv_and_prefix_and_host(self):
        self.assertEqual(self._kind(arxiv="2103.12345", doi="",
                                    tier="preprint"), "preprint")
        self.assertEqual(self._kind(doi="10.1101/2023.01.01.123"), "preprint")
        self.assertEqual(self._kind(url="https://www.medrxiv.org/content/x"),
                         "preprint")

    def test_book_by_isbn_and_host(self):
        self.assertEqual(vr.build_field_audit({"isbn": "978-0-306-40615-7"},
                                              _out(doi="", tier=""))["kind"],
                         "book")
        self.assertEqual(self._kind(url="https://openlibrary.org/works/OL1"),
                         "book")

    def test_guideline_by_host_and_source(self):
        self.assertEqual(self._kind(url="https://www.who.int/publications/x",
                                    tier=""), "guideline")
        self.assertEqual(self._kind(source="中华医学会急性胰腺炎诊治指南",
                                    doi="", tier=""), "guideline")

    def test_journal_and_web_and_unknown(self):
        self.assertEqual(self._kind(doi="10.1000/x", tier="journal"), "journal")
        self.assertEqual(self._kind(doi="", pmid="12345678", tier=""), "journal")
        self.assertEqual(self._kind(doi="", url="https://example.com/p",
                                    tier="blog"), "web")
        self.assertEqual(self._kind(doi="", url="", tier=""), "unknown")


class F101_Fields(unittest.TestCase):
    def test_journal_missing_required(self):
        a = vr.build_field_audit({}, _out(year=None))
        self.assertEqual(a["kind"], "journal")
        self.assertIn("年份", a["missing_required"])
        self.assertTrue(a["missing_required"])

    def test_web_missing_url_not_web(self):
        # 无 url 无标识符 → unknown（不是 web）
        a = vr.build_field_audit({}, _out(doi="", source="", tier=""))
        self.assertEqual(a["kind"], "unknown")
        self.assertTrue(a["missing_required"])

    def test_score_and_recommended(self):
        ok = vr.build_field_audit({}, _out(year=2023, doi="10.1000/x"))
        self.assertEqual(ok["kind"], "journal")
        self.assertEqual(ok["missing_required"], [])
        self.assertIn("作者", ok["missing_recommended"])
        self.assertEqual(ok["score"], 1.0)
        bad = vr.build_field_audit({"authors": "Smith A"},
                                   _out(year=2023, doi="10.1000/x"))
        self.assertEqual(bad["missing_required"], [])
        self.assertNotIn("作者", bad["missing_recommended"])

    def test_preprint_required_with_arxiv(self):
        a = vr.build_field_audit({}, _out(doi="", arxiv="2103.12345",
                                          tier="preprint"))
        self.assertEqual(a["missing_required"], [])

    def test_pure_and_deterministic(self):
        ref = {"authors": "Smith A"}
        o = _out(year=2023, doi="10.1000/x")
        before = json.dumps([ref, o], sort_keys=True)
        a1 = vr.build_field_audit(ref, o)
        a2 = vr.build_field_audit(ref, o)
        self.assertEqual(a1, a2)
        self.assertEqual(json.dumps([ref, o], sort_keys=True), before)


class F101_Wiring(unittest.TestCase):
    def test_verify_one_carries_field_audit(self):
        r = vr.verify_one({"title": "Paper", "doi": "10.1000/abc", "year": 2023,
                           "source": "J"}, 1, True, 5.0)
        fa = r.get("field_audit")
        self.assertIsInstance(fa, dict)
        self.assertEqual(fa.get("kind"), "journal")
        self.assertIn("score", fa)

    def test_verify_one_missing_year_reports(self):
        r = vr.verify_one({"title": "Paper", "doi": "10.1000/abc", "source": "J"},
                          1, True, 5.0)
        self.assertIn("年份", (r.get("field_audit") or {}).get(
            "missing_required", []))

    def test_cli_field_audit_flag_notes_and_summary(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "A Paper", "doi": "10.1/x", "source": "J"}],
                      open(refs, "w", encoding="utf-8"))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = vr.main_with_args(["--refs", refs, "--offline",
                                        "--field-audit", "--out",
                                        os.path.join(d, "r.md"),
                                        "--json-out", os.path.join(d, "r.json")])
            self.assertIn(rc, (0, 1))
            self.assertIn("[field-audit]", buf.getvalue())
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            r0 = j["results"][0]
            self.assertIn("字段审计", r0.get("note") or "")
            self.assertIn("field_audit", r0)

    def test_cli_without_flag_no_field_note(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "A Paper", "doi": "10.1/x", "source": "J"}],
                      open(refs, "w", encoding="utf-8"))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                vr.main_with_args(["--refs", refs, "--offline",
                                   "--out", os.path.join(d, "r.md"),
                                   "--json-out", os.path.join(d, "r.json")])
            self.assertNotIn("[field-audit]", buf.getvalue())
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            self.assertNotIn("字段审计", j["results"][0].get("note") or "")
            self.assertIn("field_audit", j["results"][0])  # 结构字段始终在

    def test_verify_one_note_unchanged_offline(self):
        # 默认模式：field_audit 不改 note/判定
        r = vr.verify_one({"title": "Paper", "doi": "10.1000/abc", "year": 2023,
                           "source": "J"}, 1, True, 5.0)
        self.assertEqual(r["verdict"], "partial")  # offline 封顶不变
        self.assertNotIn("字段审计", r.get("note") or "")


class F101_AuditFixes(unittest.TestCase):
    """审计必修回归锁：主机边界/非法标识符/年份/DOI URL 归一/tier preprint/并行跟随者/声明。"""

    def test_host_boundary_no_false_match(self):
        for bad_url in ("https://fakezenodo.org/x", "https://zenodo.org.evil.com/x",
                        "https://www.who.int.evil.com/x", "https://gov.cn.evil.com/x",
                        "https://notosf.io/x", "https://evilbooks.google.com/x"):
            fa = vr.build_field_audit({}, _out(doi="", url=bad_url, tier=""))
            self.assertIn(fa["kind"], ("web", "guideline", "unknown"),
                          f"{bad_url} → {fa['kind']} 误伤")

    def test_guideline_regex_specific(self):
        a = vr.build_field_audit({}, _out(doi="", source="Standard Journal",
                                          url="", tier=""))
        self.assertNotEqual(a["kind"], "guideline")
        b = vr.build_field_audit({}, _out(doi="", url="",
                                          source="临床诊疗指南", tier=""))
        # source 指南 且无 doi → 仍可判 guideline（无标识符时）
        self.assertEqual(b["kind"], "guideline")

    def test_invalid_doi_not_required_satisfied(self):
        fa = vr.build_field_audit({}, {"title": "Paper", "year": 2023,
                                       "doi": "10.1/abc", "pmid": "abc",
                                       "arxiv": "", "url": "", "source": "J",
                                       "tier": "journal"})
        self.assertIn("DOI/PMID/链接", fa["missing_required"])
        self.assertLess(fa["score"], 1.0)

    def test_year_zero_invalid(self):
        a = vr.build_field_audit({}, _out(doi="10.1000/x", year=0))
        self.assertIn("年份", a["missing_required"])
        b = vr.build_field_audit({}, _out(doi="10.1000/x", year="0"))
        self.assertIn("年份", b["missing_required"])
        c = vr.build_field_audit({}, _out(doi="10.1000/x", year="2023"))
        self.assertNotIn("年份", c["missing_required"])

    def test_doi_url_normalization(self):
        fa = vr.build_field_audit(
            {}, _out(doi="https://doi.org/10.5281/zenodo.123", tier="journal"))
        self.assertEqual(fa["kind"], "dataset")

    def test_tier_preprint_fallback(self):
        fa = vr.build_field_audit({}, _out(doi="", arxiv="",
                                           url="https://example.org/paper",
                                           tier="preprint"))
        self.assertEqual(fa["kind"], "preprint")

    def test_follower_rebuilds_field_audit(self):
        # 并行跟随者按各自引用重建 field_audit（源码形态锁）
        src = open(os.path.join(SK, "scripts", "ch_cli.py"), encoding="utf-8").read()
        self.assertIn("build_field_audit(refs[j - 1], r)", src)

    def test_field_audit_scope_declared(self):
        src = open(os.path.join(SK, "scripts", "ch_cli.py"), encoding="utf-8").read()
        self.assertIn("单批次作用域（--corpus 逐文件重入形态不转发）", src)
        zh = open(os.path.join(SK, "SKILL_ZH.md"), encoding="utf-8").read()
        self.assertIn("--corpus 不转发", zh)


class F101_Integration(unittest.TestCase):
    def test_skill_rows_and_budget(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        zh = open(os.path.join(SK, "SKILL_ZH.md"), encoding="utf-8").read()
        self.assertIn("--field-audit", en)
        self.assertIn("--field-audit", zh)
        sys.path.insert(0, HERE)
        import skill_budget
        self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])
        self.assertLessEqual(len(zh.splitlines()), skill_budget.BUD["zh"])

    def test_budget_and_dual_copy(self):
        import hashlib
        from pathlib import Path
        for f in ("ch_registry.py", "ch_verify.py", "ch_cli.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")

    def test_version_pin(self):
        self.assertEqual(vr.VERSION, "10.2.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
