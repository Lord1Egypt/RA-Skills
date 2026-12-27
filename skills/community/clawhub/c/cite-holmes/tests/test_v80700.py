#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v8.7.0 预印本版本演化锁（F97）——版本滞后结构化键（零二次外呼）+双形态配对。

审计必修1语义：latest_v 来自 metadata 同响应（sink 透出）——独立网络路径已被
否决删除（限速绕过+冗余外呼）；滞后提示注记由 v2.0.0 ver_note 既有承载（零
冗余双注记）；配对措辞降格「疑似」+年邻守卫（仅凭题名不断言同工作）。"""
import json
import os
import sys
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402

# 规范命名空间 Atom（arxiv_metadata_match 用 ET a: 前缀解析）
_ATOM_V3 = ('<feed xmlns="http://www.w3.org/2005/Atom">'
            '<entry><id>http://arxiv.org/abs/2103.12345v3</id>'
            "<title>Some Paper</title>"
            "<published>2021-03-24T00:00:00Z</published>"
            "<summary>standard summary</summary></entry></feed>")


class Resp:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.body


class F97_StaleWiring(unittest.TestCase):
    def _run(self, atom_body=_ATOM_V3.encode(), arxiv="2103.12345v2",
             offline=False):
        calls = []

        def spy(req, timeout=None):
            calls.append(str(getattr(req, "full_url", req)))
            return Resp(atom_body)
        ref = {"title": "Some Paper", "arxiv": arxiv,
               "source": "arXiv", "year": 2021, "tier": "preprint"}
        with unittest.mock.patch.object(vr.urllib.request, "urlopen",
                                        side_effect=spy),                 unittest.mock.patch.object(
                vr, "check_url", return_value=(True, 200, "GET 200")):
            r = vr.verify_one(ref, 1, offline, 5.0)
        return r, calls

    def test_stale_structured_key_zero_extra_call(self):
        # 审计必修1核心锁：stale 数据来自 metadata 同响应——全程恰 1 次 arXiv
        # 外呼（原独立网络路径已否决删除）；滞后注记由 v2.0.0 ver_note 承载
        r, calls = self._run()
        ck = (r.get("checks") or {}).get("arxiv_versions") or {}
        self.assertTrue(ck.get("stale"))
        self.assertEqual(ck.get("claimed_v"), 2)
        self.assertEqual(ck.get("latest_v"), 3)
        self.assertIn("最新版为 v3", r.get("note") or "")  # v2.0.0 注记（非双注记）
        self.assertEqual(r["verdict"], "verified", "滞后绝不改判定")
        self.assertFalse(r.get("needs_human_check"), "滞后绝不挂旗")
        n_arxiv_calls = sum(1 for c in calls if "export.arxiv.org" in c)
        self.assertEqual(n_arxiv_calls, 1, f"零二次外呼被破坏: {calls}")

    def test_not_stale_no_key(self):
        atom = _ATOM_V3.replace("v3</id>", "v2</id>")
        r, _ = self._run(atom)
        self.assertNotIn("arxiv_versions", r.get("checks") or {})

    def test_no_claimed_version_no_key(self):
        r, _ = self._run(arxiv="2103.12345")
        self.assertNotIn("arxiv_versions", r.get("checks") or {})

    def test_offline_skipped(self):
        r = vr.verify_one({"title": "Some Paper", "arxiv": "2103.12345v2",
                           "source": "arXiv", "year": 2021}, 1, True, 5.0)
        self.assertNotIn("arxiv_versions", r.get("checks") or {})


class F97_Pairing(unittest.TestCase):
    def test_pair_annotates_both_softened_wording(self):
        results = [
            {"title": "Deep Learning for Citations", "arxiv": "2103.12345v2",
             "verdict": "verified", "note": "", "year": 2022},
            {"title": "Deep learning  for citations!", "doi": "10.1/pub",
             "verdict": "verified", "note": "", "year": 2023},
            {"title": "Unrelated Paper", "doi": "10.1/other",
             "verdict": "verified", "note": "", "year": 2023},
        ]
        n = vr.pair_preprint_doi(results)
        self.assertEqual(n, 1)
        # 审计可选2：措辞降格「疑似」+「期刊版」（退出 F93 C8「正式版」子串扫描）
        self.assertIn("疑似同工作双形态", results[0]["note"])
        self.assertIn("期刊版", results[0]["note"])
        self.assertNotIn("正式版", results[0]["note"])
        self.assertIn("疑似同工作双形态", results[1]["note"])
        self.assertNotIn("双形态", results[2]["note"])

    def test_year_gap_guard_blocks_pairing(self):
        results = [
            {"title": "Same Title", "arxiv": "2103.1v1", "verdict": "verified",
             "note": "", "year": 2015},
            {"title": "Same Title", "doi": "10.1/x", "verdict": "verified",
             "note": "", "year": 2023},
        ]
        self.assertEqual(vr.pair_preprint_doi(results), 0, "年差>2 必须不配对")

    def test_no_false_positive_on_different_titles(self):
        results = [
            {"title": "Paper One", "arxiv": "2103.1v1", "verdict": "verified", "note": ""},
            {"title": "Totally Different Work", "doi": "10.1/x",
             "verdict": "verified", "note": ""},
        ]
        self.assertEqual(vr.pair_preprint_doi(results), 0)

    def test_pure_no_verdict_changes(self):
        results = [
            {"title": "Same Work", "arxiv": "2103.1v1", "verdict": "verified", "note": ""},
            {"title": "Same Work", "doi": "10.1/x", "verdict": "partial", "note": ""},
        ]
        vr.pair_preprint_doi(results)
        self.assertEqual(results[0]["verdict"], "verified")
        self.assertEqual(results[1]["verdict"], "partial")

    def test_cli_pair_line(self):
        src = open(os.path.join(SK, "scripts", "ch_cli.py"), encoding="utf-8").read()
        self.assertIn("pair_preprint_doi", src)


class F97_Integration(unittest.TestCase):
    def test_removed_network_path_gone(self):
        # 审计必修1回归锁：限速绕过的独立网络路径必须已删除
        self.assertFalse(hasattr(vr, "arxiv_latest_version"),
                         "arxiv_latest_version（限速绕过+冗余外呼）必须已删除")
        src = open(os.path.join(SK, "scripts", "ch_registry.py"),
                   encoding="utf-8").read()
        self.assertNotIn("def arxiv_latest_version", src)

    def test_budget_and_dual_copy(self):
        import hashlib
        for f in ("ch_registry.py", "ch_verify.py", "ch_cli.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(open(os.path.join(SK, "scripts", f), "rb").read()).hexdigest()
            b = hashlib.sha256(open(os.path.join(SK, "mcp", f), "rb").read()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")


if __name__ == "__main__":
    unittest.main(verbosity=2)
