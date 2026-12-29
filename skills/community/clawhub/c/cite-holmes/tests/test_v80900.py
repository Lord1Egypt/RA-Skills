#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v8.9.0 收官综合锁——留出集扩容 69→117+闸门证据+ADR-0012+benchmark 同步。

收官纪律：留出集只增不减（69 条存量逐条保留含 planted 15 形态）；扩容条目
全部带可核验标识符且 DOI 唯一（M5 纪律）；闸门证据文件随发布目录固化。"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402


class F99_Holdout(unittest.TestCase):
    def test_holdout_expanded_and_intact(self):
        with open(os.path.join(SK, "examples", "holdout_real.json"),
                  encoding="utf-8") as f:
            h = json.load(f)
        refs = h["refs"]
        self.assertGreaterEqual(len(refs), 100, f"留出集 {len(refs)} <100（收官目标）")
        # 审计必修6：存量 69 条「只增不减」上真锁——关键字段快照指纹
        # （原恒真切片断言已删；前 69 条内容被篡改此锁必响）
        import hashlib
        legacy = [
            {k: r.get(k) for k in ("title", "doi", "pmid", "year")}
            for r in refs[:69]
        ]
        legacy_expected = {str(i): h["expected"][str(i)] for i in range(1, 70)}
        snap = hashlib.sha256(json.dumps(
            {"refs": legacy, "expected": legacy_expected},
            sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
        self.assertEqual(
            snap,
            "5b6e08075d3b9134da99b41cb72798af8ee3c803fd8a170f55351a3763d1f2d1",
            "存量 69 条内容被篡改（只增不减纪律破坏）")
        self.assertEqual(h["expected"]["9"], "planted")
        self.assertEqual(h["expected"]["69"], "clean")
        # 第四轮扩容段全部 clean（注册库出生核验拍板）
        for i in range(70, len(refs) + 1):
            self.assertEqual(h["expected"][str(i)], "clean",
                             f"扩容条 {i} 必须 clean 拍板")

    def test_doi_uniqueness_and_identifiers(self):
        with open(os.path.join(SK, "examples", "holdout_real.json"),
                  encoding="utf-8") as f:
            h = json.load(f)
        seen = set()
        for i, r in enumerate(h["refs"], 1):
            doi = str(r.get("doi") or "").strip().lower()
            if doi:
                self.assertNotIn(doi, seen, f"条 {i} DOI 重复（M5 纪律）")
                seen.add(doi)
            elif h["expected"].get(str(i)) == "clean":
                # 标识符纪律只锁 clean 条目（planted 伪造形态合法无标识符——
                # 其 planted_notes 说明即诚实来源）
                self.assertTrue(r.get("pmid") or r.get("arxiv") or r.get("url"),
                                f"clean 条 {i} 无任何可核验标识符")

    def test_planted_notes_integrity(self):
        # 审计可选1升级：精确集合锁（对齐 test_v60200 同款——非空断言倒退）
        with open(os.path.join(SK, "examples", "holdout_real.json"),
                  encoding="utf-8") as f:
            h = json.load(f)
        notes = set(h.get("planted_notes") or {})
        planted = {k for k, v in (h.get("expected") or {}).items() if v == "planted"}
        self.assertEqual(notes, planted, "planted_notes 与 expected planted 集合必须精确相等")


class F99_FinaleDocs(unittest.TestCase):
    def test_adr_0012_present(self):
        p = os.path.join(SK, "docs", "adr", "0012-v8-line-summary.md")
        self.assertTrue(os.path.isfile(p), "ADR-0012 缺失")
        t = open(p, encoding="utf-8").read()
        for kw in ("F90", "F98", "先绿后提", "纯注记层与判定层的隔离"):
            self.assertIn(kw, t, f"ADR-0012 缺 {kw}")

    def test_benchmark_synced(self):
        # 审计必修5：留出集条数动态断言（shipped policy③——禁硬编码随扩容
        # 漂移的数字；117 本版硬编码违反自家成文政策）
        with open(os.path.join(SK, "examples", "holdout_real.json"),
                  encoding="utf-8") as f:
            n_refs = len(json.load(f)["refs"])
        t = open(os.path.join(SK, "docs", "benchmark.md"), encoding="utf-8").read()
        self.assertIn("v8 线基准快照", t)
        self.assertIn(str(n_refs), t)
        self.assertIn("capture=100%", t)

    def test_gate_evidence_frozen(self):
        # 闸门证据随发布目录固化（/tmp 会腐烂——证据必须落持久位）。
        # 随包可移植：发布证据目录仅存在于发布机——缺席时 skip（不硬编码
        # 机器路径字面量，glob 通配匹配任意版本发布目录）
        import glob
        hits = sorted(glob.glob(os.path.join(os.path.expanduser("~"),
                                             "release_*", "gate_v89_evidence.md")))
        if not hits:
            self.skipTest("发布证据目录不在本机（包内安装形态）——证据由发布侧核销")
        t = open(hits[-1], encoding="utf-8").read()
        self.assertIn("capture_rate", t)


class F99_Legacy(unittest.TestCase):
    def test_version_and_schema_continuity(self):
        # 十版收官：五态判定/错误码/schema 连续性抽检
        # 版本 pin：dev 期写当前版（release.py bump 链统一改写 8.8.0→8.9.0）
        self.assertEqual(vr.VERSION, "10.2.0")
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
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")


if __name__ == "__main__":
    unittest.main(verbosity=2)
