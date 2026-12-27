#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v8.3.0 提交合规包锁（F93）——十项 checklist + READY/CONDITIONAL/NOT READY。

背景（2026-11/12 行业实锤）：arXiv 一年封禁新政+ICLR 2026 幻觉引用漏审实锤
→提交前引用合规自检刚需。锁面：三态结论逻辑/逐项状态语义（撤稿双通路/
语义否定/覆盖 n-a 诚实缺席）/纯计算不改判定/CLI 落盘+JSON 键/预算双副本。"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402


def _r(i, title, verdict, **kw):
    base = {"index": i, "title": title, "verdict": verdict, "note": "",
            "http_status": None, "needs_human_check": False, "checks": {},
            "error_codes": [], "tier": kw.pop("tier", "")}
    base.update(kw)
    return base


class F93_Verdicts(unittest.TestCase):
    def test_clean_batch_ready(self):
        results = [_r(1, "A", "verified", tier="journal")]
        c = vr.build_submission_compliance(results)
        self.assertEqual(c["verdict"], "READY")
        self.assertEqual(c["n_fail"], 0)
        self.assertEqual(c["schema"], "submission-compliance/1")

    def test_invalid_blocks(self):
        c = vr.build_submission_compliance([_r(1, "X", "invalid")])
        self.assertEqual(c["verdict"], "NOT READY")
        c1 = next(i for i in c["items"] if i["id"] == "C1")
        self.assertEqual(c1["status"], "fail")

    def test_warn_only_conditional(self):
        results = [_r(1, "A", "verified", tier="journal",
                      needs_human_check=True)]
        c = vr.build_submission_compliance(results)
        self.assertEqual(c["verdict"], "CONDITIONAL")

    def test_retraction_dual_path_detected(self):
        via_crossref = _r(1, "A", "partial",
                          checks={"retraction": {"retracted": True}})
        via_openalex = _r(2, "B", "partial",
                          checks={"openalex_cross": {"is_retracted": True}})
        for res in (via_crossref, via_openalex):
            c = vr.build_submission_compliance([res])
            c2 = next(i for i in c["items"] if i["id"] == "C2")
            self.assertEqual(c2["status"], "fail", f"第二通路漏检: {res['index']}")

    def test_semantic_negatives_fail(self):
        bad = _r(1, "A", "verified", tier="journal",
                 semantic_audit={"support": "contradicted"})
        soft = _r(2, "B", "verified", tier="journal",
                  semantic_audit={"support": "unclear"})
        c_bad = vr.build_submission_compliance([bad])
        self.assertEqual(c_bad["verdict"], "NOT READY")
        c_soft = vr.build_submission_compliance([soft])
        self.assertEqual(c_soft["verdict"], "CONDITIONAL")

    def test_doc_audit_na_when_absent(self):
        c = vr.build_submission_compliance([_r(1, "A", "verified", tier="journal")])
        for cid in ("C6", "C7"):
            it = next(i for i in c["items"] if i["id"] == cid)
            self.assertEqual(it["status"], "n/a", "无文档必须诚实 n/a 不虚构")

    def test_doc_unbound_fails_coverage(self):
        cd = {"n_unbound": 2, "coverage": 0.8, "n_uncited": 1, "n_low_anchor": 0}
        c = vr.build_submission_compliance([_r(1, "A", "verified", tier="journal")], cd)
        c6 = next(i for i in c["items"] if i["id"] == "C6")
        self.assertEqual(c6["status"], "fail")
        c7 = next(i for i in c["items"] if i["id"] == "C7")
        self.assertEqual(c7["status"], "pass")

    def test_p0_error_codes_fail(self):
        res = _r(1, "X", "invalid", error_codes=["E_DOI_NOT_FOUND"])
        c = vr.build_submission_compliance([res])
        c10 = next(i for i in c["items"] if i["id"] == "C10")
        self.assertEqual(c10["status"], "fail")


class F93_RenderAndWiring(unittest.TestCase):
    def test_md_render(self):
        c = vr.build_submission_compliance([_r(1, "X", "invalid")])
        md = vr.render_compliance_md(c)
        self.assertIn("提交合规包（F93）", md)
        self.assertIn("**结论：NOT READY**", md)
        self.assertIn("| C1 |", md)
        self.assertIn("机械层合规 ≠ 学术合规", md)

    def test_pure_computation_no_verdict_changes(self):
        res = _r(1, "A", "verified", tier="journal", needs_human_check=True)
        before = json.dumps(res, sort_keys=True, ensure_ascii=False)
        vr.build_submission_compliance([res])
        self.assertEqual(json.dumps(res, sort_keys=True, ensure_ascii=False), before)

    def test_cli_wiring(self):
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "T", "doi": "10.1/x"}],
                      open(refs, "w", encoding="utf-8"))
            out = os.path.join(d, "r.md")
            rc = vr.main_with_args(["--refs", refs, "--offline", "--compliance",
                                    "--out", out,
                                    "--json-out", os.path.join(d, "r.json")])
            self.assertIn(rc, (0, 1))
            comp_path = os.path.join(d, "r.COMPLIANCE.md")
            self.assertTrue(os.path.isfile(comp_path), "COMPLIANCE.md 未落盘")
            self.assertIn("提交合规包（F93）", open(comp_path, encoding="utf-8").read())
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            self.assertIn("submission_compliance", j)
            self.assertEqual(j["submission_compliance"]["verdict"], "NOT READY")
            # 不带 --compliance 时键与文件缺席
            vr.main_with_args(["--refs", refs, "--offline", "--out",
                               os.path.join(d, "r2.md"),
                               "--json-out", os.path.join(d, "r2.json")])
            self.assertNotIn("submission_compliance",
                             json.load(open(os.path.join(d, "r2.json"),
                                            encoding="utf-8")))
            self.assertFalse(os.path.isfile(os.path.join(d, "r2.COMPLIANCE.md")))

    def test_empty_and_all_unverified_capped(self):
        # 审计必修①回归锁：空批/全 unverified（offline 形态）封顶 CONDITIONAL
        # +C0 披露——「零核验≠零阻断零警示」
        c_empty = vr.build_submission_compliance([])
        self.assertEqual(c_empty["verdict"], "CONDITIONAL")
        self.assertEqual(c_empty["n_unverified"], 0)
        self.assertTrue(any(i["id"] == "C0" for i in c_empty["items"]))
        c_off = vr.build_submission_compliance([_r(1, "A", "unverified"),
                                                _r(2, "B", "unverified")])
        self.assertEqual(c_off["verdict"], "CONDITIONAL")
        self.assertEqual(c_off["n_unverified"], 2)
        self.assertIn("offline", c_off["items"][-1]["detail"])
        # 有 fail 仍 NOT READY（上限闸不覆盖阻断）
        c_fail = vr.build_submission_compliance([_r(1, "X", "invalid")])
        self.assertEqual(c_fail["verdict"], "NOT READY")

    def test_budget_and_dual_copy(self):
        import hashlib
        self.assertLess(os.path.getsize(os.path.join(SK, "scripts", "ch_reports.py")),
                        122_894)
        a = hashlib.sha256(open(os.path.join(SK, "scripts", "ch_reports.py"),
                                "rb").read()).hexdigest()
        b = hashlib.sha256(open(os.path.join(SK, "mcp", "ch_reports.py"),
                                "rb").read()).hexdigest()
        self.assertEqual(a, b)

    def test_skill_rows(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        zh = open(os.path.join(SK, "SKILL_ZH.md"), encoding="utf-8").read()
        self.assertIn("--compliance", en)
        self.assertIn("--compliance", zh)
        sys.path.insert(0, HERE)
        import skill_budget
        self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])
        self.assertLessEqual(len(zh.splitlines()), skill_budget.BUD["zh"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
