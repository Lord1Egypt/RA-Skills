#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v9.9.0 收官综合锁（F109）——留出集 117→160（第五轮动态取样）+ benchmark v9
快照 + ADR-0013 + 全链连续性。"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402


class F109_Holdout(unittest.TestCase):
    def test_holdout_expanded_and_intact(self):
        with open(os.path.join(SK, "examples", "holdout_real.json"),
                  encoding="utf-8") as f:
            h = json.load(f)
        refs = h["refs"]
        exp = h["expected"]
        self.assertGreaterEqual(len(refs), 150)
        self.assertEqual(len(refs), 160)
        self.assertEqual(set(exp), {str(i) for i in range(1, len(refs) + 1)})
        dois = set()
        clean = 0
        for i, r in enumerate(refs, 1):
            lab = exp[str(i)]
            self.assertIn(lab, ("clean", "planted"))
            if lab == "clean":
                clean += 1
                self.assertTrue(any(str(r.get(k) or "").strip()
                                    for k in ("doi", "pmid", "arxiv", "url")),
                                f"clean 条 {i} 无可核验标识符")
            d = str(r.get("doi") or "").strip().lower()
            if d:
                self.assertNotIn(d, dois, f"条 {i} DOI 重复")
                dois.add(d)
        self.assertGreaterEqual(clean, 140)
        # 第五轮扩容段（118..160）全部 clean 且带 DOI 与题名
        for i in range(118, len(refs) + 1):
            self.assertEqual(exp[str(i)], "clean")
            self.assertTrue(refs[i - 1].get("doi") and refs[i - 1].get("title"))
        # planted 15 形态保持 + notes 精确相等
        planted = {k for k, v in exp.items() if v == "planted"}
        self.assertEqual(set(h.get("planted_notes") or {}), planted)
        self.assertEqual(len(planted), 15)


    def test_legacy_117_and_planted_notes_frozen(self):
        # 审计必修2：留出集「只增不减」扩到前 117 条 + planted_notes 文本指纹锁
        import hashlib
        with open(os.path.join(SK, "examples", "holdout_real.json"),
                  encoding="utf-8") as f:
            h = json.load(f)
        refs = h["refs"]
        legacy = [{k: r.get(k) for k in ("title", "doi", "pmid", "year")}
                  for r in refs[:117]]
        le = {str(i): h["expected"][str(i)] for i in range(1, 118)}
        pn = sorted((h.get("planted_notes") or {}).items())
        snap = hashlib.sha256(json.dumps(
            {"refs": legacy, "expected": le, "planted_notes": pn},
            sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
        self.assertEqual(
            snap,
            "2432f0c1702758dcd80757e238b9d570cae340e29d9b94851749150cfb6cf12c",
            "前 117 条/expected/planted_notes 被篡改（只增不减纪律破坏）")


class F109_FinaleDocs(unittest.TestCase):
    def test_adr_0013_and_index(self):
        p = os.path.join(SK, "docs", "adr", "0013-v9-line-summary.md")
        self.assertTrue(os.path.isfile(p))
        t = open(p, encoding="utf-8").read()
        for kw in ("F100", "F107", "F108", "F109", "先绿后提", "v9 线"):
            self.assertIn(kw, t, f"ADR-0013 缺 {kw}")
        idx = open(os.path.join(SK, "docs", "adr", "README.md"),
                   encoding="utf-8").read()
        self.assertIn("ADR-0001", idx)  # 索引保持 7 条公开主 ADR（v3130 锁口径）

    def test_benchmark_v9_synced(self):
        with open(os.path.join(SK, "examples", "holdout_real.json"),
                  encoding="utf-8") as f:
            n = len(json.load(f)["refs"])
        b = open(os.path.join(SK, "docs", "benchmark.md"), encoding="utf-8").read()
        self.assertIn("v9 线基准快照", b)
        self.assertIn("v8 线基准快照", b)
        v9 = b.split("## v9 线基准快照", 1)[1]
        self.assertIn(str(n), v9)
        self.assertIn("capture=100%", v9)
        self.assertIn("false_kill=0", v9)
        self.assertIn("GATE PASS", v9)
        self.assertNotIn("__TEST_N__", b)


class F109_Legacy(unittest.TestCase):
    def test_version_and_schema_continuity(self):
        self.assertEqual(vr.VERSION, "10.6.0")
        g = vr.build_evidence_graph([{"index": 1, "title": "A",
                                      "verdict": "verified"}])
        self.assertEqual(g["schema"], "evidence-graph/1")

    def test_budget_and_dual_copy(self):
        import hashlib
        from pathlib import Path
        files = ("verify_refs.py", "ch_text.py", "ch_netio.py", "ch_registry.py",
                 "ch_semantic.py", "ch_verify.py", "ch_graph.py", "ch_reports.py",
                 "ch_cli.py")
        for f in files:
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")

    def test_shipped_manifest_has_v90900(self):
        with open(os.path.join(SK, "tests", "shipped_manifest.json"),
                  encoding="utf-8") as f:
            m = json.load(f)
        self.assertIn("test_v90900.py", m["files"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
