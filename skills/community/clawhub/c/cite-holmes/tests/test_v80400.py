#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v8.4.0 判定证据链锁（F94）——checks{} → 确定性有序证据步骤。

锁面：全已知键映射（source/probe/outcome）/outcome 四值语义（hit/miss/
degraded/ran；「传输失败≠未撤稿」「查无永不判死」措辞入链）/offline 未执行
形态/未知键诚实回落/确定性逐字节/纯函数不突变/CLI 注记+md 复核区证据链行/
MCP 同口径/预算与双副本。"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402


class F94_Mapping(unittest.TestCase):
    def test_all_known_keys_mapped(self):
        r = {"verdict": "partial", "checks": {
            "doi_metadata": {"matched": True},
            "pmid_metadata": {"matched": True, "cross_lang_corroborated": True},
            "arxiv_metadata": {"matched": False},
            "retraction": {"retracted": True, "nature": "retraction"},
            "openalex_cross": {"ran": True, "is_retracted": False,
                               "divergence": ["载体"]},
            "openalex": {"confirmed": True},
            "s2": {"matched": False},
            "pubmed_reverse": {"matched": True},
            "doi_pmid_crosscheck": {"done": True},
            "url": {"reachable": True, "status": 200},
            "wayback": {"archive_found": True},
            "landing": {"ran": True, "confirmed": True, "reachable": True,
                        "status": 200},
        }}
        steps = vr.build_evidence_trail(r)
        srcs = [s["source"] for s in steps]
        for want in ("doi.org", "pubmed", "arxiv", "retraction-watch",
                     "openalex", "semantic-scholar", "landing", "wayback"):
            self.assertIn(want, srcs, f"缺 {want} 步骤: {srcs}")
        self.assertEqual(steps[0]["source"], "doi.org")
        self.assertEqual(steps[0]["outcome"], "hit")
        ret = next(s for s in steps if s["source"] == "retraction-watch")
        self.assertEqual(ret["outcome"], "hit")
        ox = next(s for s in steps if s["source"] == "openalex")
        self.assertIn("载体", ox["detail"])

    def test_retraction_degraded_honest(self):
        # 「传输失败≠未撤稿」入链：degraded 步骤显式声明
        r = {"verdict": "partial",
             "checks": {"retraction": {"check_failed": True}}}
        steps = vr.build_evidence_trail(r)
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0]["outcome"], "degraded")
        self.assertIn("非「未撤稿」", steps[0]["detail"])

    def test_miss_is_not_death(self):
        # 「查无永不判死」语义：miss 步骤只是查无事实
        r = {"verdict": "verified", "tier": "journal",
             "checks": {"retraction": {"retracted": False}}}
        steps = vr.build_evidence_trail(r)
        self.assertEqual(steps[0]["outcome"], "miss")
        self.assertNotIn("编造", steps[0]["detail"])

    def test_offline_single_ran_step(self):
        r = {"verdict": "unverified", "checks": {}}
        steps = vr.build_evidence_trail(r)
        self.assertEqual(len(steps), 1)
        self.assertEqual(steps[0]["outcome"], "ran")
        self.assertIn("未执行", steps[0]["detail"])

    def test_unknown_key_honest_fallback(self):
        r = {"verdict": "partial",
             "checks": {"doi_metadata": {"matched": True},
                        "future_check_v99": {"ran": True}}}
        steps = vr.build_evidence_trail(r)
        fut = next(s for s in steps if s["source"] == "future_check_v99")
        self.assertEqual(fut["outcome"], "ran")
        self.assertIn("未映射", fut["detail"])

    def test_openalex_cross_unreachable_degraded(self):
        r = {"verdict": "partial",
             "checks": {"openalex_cross": {"ran": False, "note": "通路不可达"}}}
        steps = vr.build_evidence_trail(r)
        self.assertEqual(steps[0]["outcome"], "degraded")


class F94_Properties(unittest.TestCase):
    def test_determinism_byte_identical(self):
        # 审计可选2加强：真乱序插入（dict 插入序不同）——原构造同序恒真
        checks_a = {"doi_metadata": {"matched": True},
                    "retraction": {"retracted": False},
                    "url": {"reachable": False, "status": 403}}
        checks_b = {"url": {"reachable": False, "status": 403},
                    "retraction": {"retracted": False},
                    "doi_metadata": {"matched": True}}
        r = {"verdict": "partial", "checks": checks_a}
        r2 = {"verdict": "partial", "checks": checks_b}
        a = json.dumps(vr.build_evidence_trail(r), sort_keys=True)
        b = json.dumps(vr.build_evidence_trail(r2), sort_keys=True)
        self.assertEqual(a, b, "乱序插入必须同链")

    def test_splice_invalid_not_hit_consistent(self):
        # 审计必修1a回归锁：拼接造假 invalid 条目证据链不得显示「一致」
        r = {"verdict": "invalid",
             "checks": {"doi_pmid_crosscheck": {"done": True,
                                                "adjust": "invalid",
                                                "note": "双键指向不同论文"}}}
        steps = vr.build_evidence_trail(r)
        dp = next(s for s in steps if s["source"] == "crossref+pubmed")
        self.assertIn("拼接嫌疑成立", dp["detail"])

    def test_skipped_not_miss(self):
        # 审计必修3回归锁：断路器跳过=degraded 非查无
        r = {"verdict": "partial",
             "checks": {"pubmed_reverse": {"ran": True, "matched": False,
                                           "skipped_by_circuit": True}}}
        steps = vr.build_evidence_trail(r)
        self.assertEqual(steps[0]["outcome"], "degraded")
        self.assertIn("非查无", steps[0]["detail"])

    def test_source_policy_violation_visible(self):
        # 审计必修2回归锁：政策违规必须入链（原 known 集压制=零步静默）
        r = {"verdict": "partial", "checks": {"source_policy": {"violation": True}}}
        steps = vr.build_evidence_trail(r)
        self.assertTrue(any(s["source"] == "source-policy" for s in steps))

    def test_pure_no_mutation(self):
        r = {"verdict": "partial", "checks": {"doi_metadata": {"matched": True}}}
        before = json.dumps(r, sort_keys=True)
        vr.build_evidence_trail(r)
        self.assertEqual(json.dumps(r, sort_keys=True), before)

    def test_steps_numbered_sequentially(self):
        r = {"verdict": "partial", "checks": {
            "doi_metadata": {"matched": True},
            "retraction": {"retracted": False},
            "url": {"reachable": True, "status": 200}}}
        steps = vr.build_evidence_trail(r)
        self.assertEqual([s["step"] for s in steps], [1, 2, 3])


class F94_Wiring(unittest.TestCase):
    def test_cli_annotates_trail(self):
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "T", "doi": "10.1/x"}],
                      open(refs, "w", encoding="utf-8"))
            vr.main_with_args(["--refs", refs, "--offline", "--out",
                               os.path.join(d, "r.md"),
                               "--json-out", os.path.join(d, "r.json")])
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            tr = j["results"][0].get("evidence_trail")
            self.assertIsInstance(tr, list)
            # offline 假 DOI→invalid→结构检查回落步（非空链）
            self.assertEqual(tr[0]["source"], "engine")
            self.assertEqual(tr[0]["outcome"], "ran")

    def test_md_review_section_trail_line(self):
        results = [{"index": 1, "title": "A", "verdict": "partial",
                    "note": "需复核", "http_status": 200,
                    "needs_human_check": True, "tier": "", "checks": {},
                    "error_codes": [],
                    "evidence_trail": [
                        {"step": 1, "source": "doi.org", "probe": "x",
                         "outcome": "hit", "detail": ""},
                        {"step": 2, "source": "retraction-watch", "probe": "x",
                         "outcome": "degraded", "detail": ""}]}]
        md = vr.render_md(results, False)
        self.assertIn("证据链：doi.org=hit → retraction-watch=degraded", md)

    def test_mcp_parity(self):
        src = open(os.path.join(SK, "mcp", "server.py"), encoding="utf-8").read()
        self.assertIn("build_evidence_trail", src)

    def test_budget_and_dual_copy(self):
        import hashlib
        for f in ("ch_reports.py", "ch_graph.py", "ch_cli.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f"{f} 超静态阅读线")
            a = hashlib.sha256(open(os.path.join(SK, "scripts", f), "rb").read()).hexdigest()
            b = hashlib.sha256(open(os.path.join(SK, "mcp", f), "rb").read()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")


if __name__ == "__main__":
    unittest.main(verbosity=2)
