#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.0.0 测试：引用错误分类学与契约统一（深评 DEEP2 遗留五项）。

F76 错误码 severity 三级+E_YEAR_DRIFT（VeriCite 分类学对齐）/
F77 上下文警告渲染去重（C1）/F78 撤稿跨模式契约（P2-新⑤）/
F79 默认报告不落 CWD（深评事故建议）/F80 年份只认独立 token（P2-新③）。

全部 sealed（mock/tmpdir，零网络）。"""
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
from _mocks import fresh_engine_state  # noqa: E402


class F76_TaxonomySeverity(unittest.TestCase):
    def test_every_code_has_severity(self):
        meta = vr.ERROR_CODE_META
        self.assertGreaterEqual(len(meta), 13)
        for c, m in meta.items():
            self.assertIn(m.get("severity"), ("P0", "P1", "P2"), c)
            self.assertTrue(m.get("zh"), c)
            self.assertTrue(m.get("grill"), c)
        # P0 集=身份级失败五码（VeriCite 不存在/张冠李戴/拼接）
        p0 = {c for c, m in meta.items() if m["severity"] == "P0"}
        self.assertEqual(
            p0,
            {"E_DOI_NOT_FOUND", "E_TITLE_MISMATCH", "E_ARXIV_NOT_FOUND",
             "E_PMID_NOT_FOUND", "E_STITCHED"},
        )

    def test_year_drift_code_derived(self):
        r = {"verdict": "partial", "title": "T",
             "note": "DOI 元数据核验一致（相似度 1.00）；年份不符（声称 2019 vs DOI 登记 2022）",
             "checks": {}}
        self.assertIn("E_YEAR_DRIFT", vr.derive_error_codes(r))

    def test_explain_shows_severity(self):
        out = vr.explain_ref({"verdict": "invalid", "doi": "10.9999/x",
                              "note": "DOI 在 DOI.org 不存在（404）→ 疑似编造引用",
                              "checks": {}})
        self.assertIn("[P0]", out)

    def test_glossary_taxonomy_mapping(self):
        g = open(os.path.join(SK, "references", "GLOSSARY.md"),
                 encoding="utf-8").read()
        self.assertIn("severity 三级", g)
        self.assertIn("VeriCite", g)
        self.assertIn("E_YEAR_DRIFT", g)


class F77_ContextWarnDedup(unittest.TestCase):
    def test_same_marker_warns_once(self):
        # C1 实锤形态：同一 [1] 在两句话里引用→锚词警告只渲染一次
        doc = (
            "## 正文\n\n第一句论证引用文献[1]。第二句继续引用同一文献[1]。\n\n"
            "## 参考文献\n1. Classification criteria for autoinflammatory "
            "recurrent fevers. Annals of the Rheumatic Diseases, 2019. "
            "10.1136/annrheumdis-2019-215048\n"
        )
        with tempfile.TemporaryDirectory() as td:
            dp = os.path.join(td, "d.md")
            open(dp, "w", encoding="utf-8").write(doc)
            out = os.path.join(td, "r.md")
            vr.main_with_args(["--check-document", dp, "--offline", "--out", out])
            md = open(out, encoding="utf-8").read()
        warn = [l for l in md.splitlines() if l.startswith("- ⚠️ [1]")]
        self.assertLessEqual(len(warn), 1,
                             f"同编号警告重复渲染: {warn}")


class F78_RetractionContract(unittest.TestCase):
    def _retracted_result(self, idx):
        return {"index": idx, "title": "T", "url": "", "doi": "10.1/x",
                "pmid": "", "arxiv": "", "source": "", "year": None,
                "tier": "journal", "semantic": "", "verdict": "partial",
                "http_status": 200, "note": "论文已撤稿（Crossref）",
                "needs_human_check": True,
                "checks": {"retraction": {"retracted": True}}}

    def _run(self, strict=False):
        refs = [{"title": "T", "doi": "10.1/x"}]
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "refs.json")
            json.dump(refs, open(p, "w", encoding="utf-8"))
            out = os.path.join(td, "r.md")
            args = ["--refs", p, "--out", out, "--cache-path",
                    os.path.join(td, "dc.sqlite3"), "--workers", "1"]
            if strict:
                args.append("--strict")
            with unittest.mock.patch.object(
                    vr, "verify_one", side_effect=lambda *a, **k: self._retracted_result(1)):
                rc = vr.main_with_args(args)
        return rc

    def test_strict_blocks_retraction(self):
        self.assertEqual(self._run(strict=True), 1,
                         "strict 下撤稿必须阻断（与 check-paper 口径对齐）")

    def test_default_warns_but_allows(self):
        self.assertEqual(self._run(strict=False), 0)


class F79_DefaultOutNotCwd(unittest.TestCase):
    def test_default_out_next_to_input(self):
        with tempfile.TemporaryDirectory() as td:
            src = os.path.join(td, "refs.json")
            json.dump([{"title": "A Paper About Topic X", "doi": "10.1000/x"}],
                      open(src, "w", encoding="utf-8"))
            cwd0 = os.getcwd()
            with unittest.mock.patch.object(
                    vr, "verify_one",
                    side_effect=lambda ref, i, off, to, med=False: {
                        "index": i, "title": "T", "url": "", "doi": "10.1000/x",
                        "pmid": "", "arxiv": "", "source": "", "year": None,
                        "tier": "journal", "semantic": "", "verdict": "verified",
                        "http_status": 200, "note": "", "needs_human_check": False,
                        "checks": {}}):
                os.chdir(td)
                try:
                    vr.main_with_args(["--refs", src, "--offline"]
                                      if False else
                                      ["--refs", src, "--workers", "1",
                                       "--cache-path", os.path.join(td, "dc.sqlite3")])
                finally:
                    os.chdir(cwd0)
            self.assertTrue(os.path.isfile(os.path.join(td, "verify_report.md")),
                            "默认报告应落输入同目录")
            self.assertFalse(os.path.exists(os.path.join(cwd0, "verify_report.md")),
                             "默认报告不得落 CWD")


class F80_YearIndependentToken(unittest.TestCase):
    def test_doi_digits_not_year(self):
        doc = ("## 参考文献\n1. Some paper about hearing loss outcomes with "
               "cochlear implants in children. 10.1007/s12070-020-01849-2\n")
        refs = vr.parse_markdown_refs(doc)
        self.assertEqual(len(refs), 1)
        self.assertIsNone(refs[0].get("year"),
                          f"DOI 内部数字被当年份: {refs[0].get('year')}")

    def test_explicit_year_still_works(self):
        doc = ("## 参考文献\n1. Some paper about hearing loss outcomes in "
               "children. Indian J Otolaryngol Head Neck Surg, 2020, 72(3): 1-8. "
               "10.1007/s12070-020-01849-2\n")
        refs = vr.parse_markdown_refs(doc)
        self.assertEqual(refs[0].get("year"), 2020)


class F79b_ExplicitOutProgrammatic(unittest.TestCase):
    def test_grill_respects_explicit_out_via_main_with_args(self):
        # v7.0.0 自审计锁：main_with_args 程序化调用形态下显式 --out 必须生效
        # （sys.argv 哨兵会失真——argparse None-default 才是正确判定）
        with tempfile.TemporaryDirectory() as td:
            rep = os.path.join(td, "rpt.json")
            json.dump(
                {
                    "results": [
                        {"index": 1, "verdict": "invalid", "title": "T",
                         "doi": "10.9999/x",
                         "note": "DOI 在 DOI.org 不存在（404）→ 疑似编造引用",
                         "checks": {}}
                    ],
                    "scorecard": {"score": 10, "grade": "D"},
                },
                open(rep, "w", encoding="utf-8"),
            )
            custom = os.path.join(td, "custom_grill.md")
            rc = vr.main_with_args(["--grill", rep, "--out", custom])
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.isfile(custom),
                            "显式 --out 在程序化调用下必须被尊重")
            default_g = rep.rsplit(".", 1)[0] + "_grill.md"
            self.assertFalse(os.path.isfile(default_g),
                             "显式 --out 时不得另写默认 grill 文件")


if __name__ == "__main__":
    unittest.main()
