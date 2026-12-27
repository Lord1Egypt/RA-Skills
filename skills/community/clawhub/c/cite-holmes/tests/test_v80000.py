#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v8.0.0 证据图谱锁（F90）——claim—cites→source—evidence→check 有向图。

锁面：构建确定性（同输入逐字节同图）/统计与边数精确/孤立节点语义（未绑定
claim=幻引候选；未引用 source=列了没引 advisory）/无文档形态诚实缺席/
mermaid 确定性渲染+截断注明/CLI --graph 与 --graph-out 双形态落盘/壳层装配/
MCP 第 7 工具/双壳副本逐字节一致/pyproject 清单门。
图谱=纯结构视图：零网络、零判定改写——判定语义锁留在五态，不在本层。"""
import hashlib
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402

_RESULTS = [
    {"index": 1, "title": "Paper A", "verdict": "verified", "doi": "10.1/a", "tier": "journal",
     "year": 2024,
     "checks": {"doi": {"ran": True, "matched": True},
                "retraction": {"ran": True, "retracted": False},
                "url": {"ran": True, "reachable": True, "status": 200}}},
    {"index": 2, "title": "Paper B", "verdict": "unreachable",
     "url": "https://x.example", "checks": {}},
    {"index": 3, "title": "Paper C", "verdict": "invalid"},
]
_DOC = {"citations": [
    {"marker": "1", "line": 4, "sentence": "Paper A says X.", "ref_index": 1,
     "bound": True, "anchor_rate": 0.5, "anchor": "ok"},
    {"marker": "2", "line": 9, "sentence": "Paper B claims Y.", "ref_index": 2,
     "bound": True, "anchor_rate": 0.1, "anchor": "low"},
    {"marker": "7", "line": 12, "sentence": "Ghost ref here.", "bound": False,
     "anchor": "n/a"},
], "uncited_refs": [3]}


class F90_Build(unittest.TestCase):
    def test_nodes_edges_stats_exact(self):
        g = vr.build_evidence_graph(_RESULTS, _DOC)
        st = g["stats"]
        self.assertEqual(st["n_source"], 3)
        self.assertEqual(st["n_claim"], 3)
        self.assertEqual(st["n_check"], 3)  # 仅 Paper A 带 3 项 checks
        self.assertEqual(st["n_cites"], 2)
        self.assertEqual(st["n_evidence"], 3)
        self.assertEqual(st["n_edges"], 5)
        self.assertEqual(st["has_document"], True)
        self.assertEqual(g["schema"], "evidence-graph/1")

    def test_isolated_semantics(self):
        g = vr.build_evidence_graph(_RESULTS, _DOC)
        self.assertEqual(g["isolated"]["unbound_claims"], ["c3"])  # [7]=清单外=幻引候选
        self.assertEqual(g["isolated"]["uncited_sources"], ["s3"])  # 列了没引=规范建议
        self.assertEqual(g["stats"]["n_unbound_claims"], 1)
        self.assertEqual(g["stats"]["n_uncited_sources"], 1)

    def test_determinism_byte_identical(self):
        a = vr.graph_json(vr.build_evidence_graph(_RESULTS, _DOC))
        b = vr.graph_json(vr.build_evidence_graph(list(_RESULTS), dict(_DOC)))
        self.assertEqual(a, b, "同一输入两次构建必须逐字节一致")

    def test_evidence_outcome_compact(self):
        g = vr.build_evidence_graph([_RESULTS[0]])
        doi_node = next(n for n in g["nodes"] if n["id"] == "s1_doi")
        self.assertEqual(doi_node.get("matched"), True)
        url_node = next(n for n in g["nodes"] if n["id"] == "s1_url")
        self.assertEqual(url_node.get("reachable"), True)

    def test_no_document_honest_absence(self):
        g = vr.build_evidence_graph(_RESULTS)
        self.assertFalse(g["stats"]["has_document"])
        self.assertEqual(g["stats"]["n_claim"], 0)
        self.assertEqual(g["stats"]["n_cites"], 0)
        self.assertEqual(g["stats"]["n_uncited_sources"], 0)  # 无文档不可测=0，不虚构

    def test_malformed_entries_skipped(self):
        g = vr.build_evidence_graph([None, "junk", {"index": 1, "title": "ok",
                                                    "verdict": "unverified"}])
        self.assertEqual(g["stats"]["n_source"], 1)


class F90_Render(unittest.TestCase):
    def test_mermaid_basics(self):
        mm = vr.render_mermaid(vr.build_evidence_graph(_RESULTS, _DOC))
        self.assertIn("graph LR", mm)
        self.assertIn(":::claim", mm)
        self.assertIn(":::verified", mm)
        self.assertIn("-->|cites|", mm)
        self.assertIn("-->|evidence|", mm)
        self.assertIn("classDef verified", mm)
        import re as _re
        for l in mm.splitlines():
            for q in _re.findall(r'"([^"]*)"', l):  # 只查引号内标签：[]/{} 必须已被消毒
                self.assertNotIn("[", q)
                self.assertNotIn("]", q)
                self.assertNotIn("{", q)

    def test_mermaid_truncation_noted(self):
        big = vr.build_evidence_graph(
            [{"index": i, "title": "T%d" % i, "verdict": "unverified"}
             for i in range(1, 71)])
        mm = vr.render_mermaid(big, node_cap=30)
        line = next(l for l in mm.splitlines() if "truncated: showing" in l)
        # 审计必修②回归锁：%-format 会把 %% 折叠成单 %——mermaid 注释必须
        # 双百分号起头，单 % 行在严格解析器上可致整块渲染失败
        self.assertTrue(line.lstrip().startswith("%% truncated: showing 30/70"),
                        f"截断注释非合法 mermaid 注释: {line!r}")

    def test_dangling_bound_claim_bucket(self):
        # 审计可选①回归锁：bound=True 但 ref_index 悬垂 → 独立第三桶，不混 unbound
        doc = {"citations": [
            {"marker": "9", "sentence": "Dangling bound.", "ref_index": 99,
             "bound": True, "anchor": "ok"},
        ], "uncited_refs": []}
        g = vr.build_evidence_graph([{"index": 1, "title": "A", "verdict": "verified"}], doc)
        self.assertEqual(g["isolated"]["dangling_claims"], ["c1"])
        self.assertEqual(g["stats"]["n_dangling_claims"], 1)
        self.assertEqual(g["stats"]["n_unbound_claims"], 0)
        self.assertEqual(g["stats"]["n_cites"], 0)

    def test_duplicate_index_ids_suffixed(self):
        # 审计可选③回归锁：非引擎输入重复 index → id 加后缀，节点不合并
        g = vr.build_evidence_graph([
            {"index": 1, "title": "A", "verdict": "verified"},
            {"index": 1, "title": "A-dup", "verdict": "unverified"},
        ])
        ids = [n["id"] for n in g["nodes"] if n["kind"] == "source"]
        self.assertEqual(len(set(ids)), 2, f"重复 index 产生重复节点 id: {ids}")

    def test_graph_json_roundtrip(self):
        g = vr.build_evidence_graph(_RESULTS, _DOC)
        d = json.loads(vr.graph_json(g))
        self.assertEqual(d["schema"], "evidence-graph/1")
        self.assertEqual(len(d["nodes"]), g["stats"]["n_nodes"])

    def test_md_section(self):
        md = vr.evidence_graph_md(vr.build_evidence_graph(_RESULTS, _DOC))
        self.assertIn("## 证据图谱（F90）", md)
        self.assertIn("未绑定 claim 1 个", md)
        self.assertIn("```mermaid", md)
        md0 = vr.evidence_graph_md(vr.build_evidence_graph(_RESULTS))
        self.assertIn("claim 维度不构建", md0)


class F90_CLI(unittest.TestCase):
    def _doc(self, d):
        p = os.path.join(d, "doc.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write("## Intro\nClaim one [1]. Claim two [2]. Ghost [7].\n\n"
                    "## References\n1. Paper A\n2. Paper B\n")
        return p

    def test_graph_flag_json_and_md(self):
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "Paper A", "doi": "10.1/a", "source": "J"},
                       {"title": "Paper B", "url": "https://example.com/b"}],
                      open(refs, "w", encoding="utf-8"))
            out = os.path.join(d, "r.md")
            rc = vr.main_with_args(["--refs", refs, "--offline", "--graph",
                                    "--check-document", self._doc(d),
                                    "--out", out, "--json-out",
                                    os.path.join(d, "r.json")])
            self.assertIn(rc, (0, 1))
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            self.assertIn("evidence_graph", j)
            self.assertEqual(j["evidence_graph"]["stats"]["n_claim"], 3)
            md = open(out, encoding="utf-8").read()
            self.assertIn("证据图谱（F90）", md)
            self.assertIn("```mermaid", md)

    def test_graph_out_both_formats(self):
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "T", "doi": "10.1/x"}], open(refs, "w", encoding="utf-8"))
            mmd = os.path.join(d, "g.mmd")
            gj = os.path.join(d, "g.json")
            rc = vr.main_with_args(["--refs", refs, "--offline", "--graph",
                                    "--graph-out", mmd, "--out",
                                    os.path.join(d, "r.md")])
            self.assertIn(rc, (0, 1))
            self.assertIn("graph LR", open(mmd, encoding="utf-8").read())
            rc2 = vr.main_with_args(["--refs", refs, "--offline", "--graph",
                                     "--graph-out", gj, "--out",
                                     os.path.join(d, "r2.md")])
            self.assertIn(rc2, (0, 1))
            self.assertEqual(json.load(open(gj, encoding="utf-8"))["schema"],
                             "evidence-graph/1")
            # 无 --graph 无 --graph-out 时 JSON 报告不得带 evidence_graph 键
            vr.main_with_args(["--refs", refs, "--offline", "--out",
                               os.path.join(d, "r3.md"),
                               "--json-out", os.path.join(d, "r3.json")])
            self.assertNotIn("evidence_graph",
                             json.load(open(os.path.join(d, "r3.json"),
                                            encoding="utf-8")))


class F90_Integration(unittest.TestCase):
    def test_shell_layer_wiring(self):
        # 格式无关断言（black 重排会把 _LAYERS 拆多行）：层序 ch_verify <
        # ch_graph < ch_reports + 壳扁平重导出在位
        src = open(os.path.join(SK, "scripts", "verify_refs.py"),
                   encoding="utf-8").read()
        self.assertIn('"ch_graph"', src)
        self.assertLess(src.index('"ch_verify"'), src.index('"ch_graph"'))
        self.assertLess(src.index('"ch_graph"'), src.index('"ch_reports"'))
        self.assertTrue(hasattr(vr, "build_evidence_graph"), "壳扁平重导出缺 ch_graph")
        self.assertTrue(hasattr(vr, "ch_graph"), "壳缺层对象")

    def test_mcp_seventh_tool(self):
        src = open(os.path.join(SK, "mcp", "server.py"), encoding="utf-8").read()
        self.assertIn("def evidence_graph_impl", src)
        self.assertIn("def evidence_graph(", src)  # @mcp.tool 注册面
        self.assertGreaterEqual(src.count("@mcp.tool"), 7, "MCP 工具数不足 7")

    def test_evidence_graph_impl_runtime(self):
        # 审计必修①回归锁：grep 型测试抓不住运行时 TypeError（实锤：
        # json.loads(dict) 每次必炸）——真实执行 impl；空批零外呼
        # （非空批会走真实网络，不进测试）
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "ch_mcp_server_t", os.path.join(SK, "mcp", "server.py"))
        srv = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(srv)
        out = srv.evidence_graph_impl([])
        self.assertEqual(out["stats"]["n_source"], 0)
        self.assertFalse(out["stats"]["has_document"])
        self.assertIn("graph LR", out["mermaid"])
        self.assertTrue(out["version"])
        # 修复形态断言：impl 内直接消费 dict（禁止回退 json.loads 形态）
        impl_src = open(os.path.join(SK, "mcp", "server.py"), encoding="utf-8").read()
        self.assertNotIn("json.loads(verify_references_impl", impl_src)

    def test_dual_shell_copy_identical(self):
        a = hashlib.sha256(open(os.path.join(SK, "scripts", "ch_graph.py"),
                                "rb").read()).hexdigest()
        b = hashlib.sha256(open(os.path.join(SK, "mcp", "ch_graph.py"),
                                "rb").read()).hexdigest()
        self.assertEqual(a, b, "mcp 副本与 scripts 不同步（sync_engine.sh 必跑）")

    def test_pyproject_wheel_include(self):
        src = open(os.path.join(SK, "mcp", "pyproject.toml"),
                   encoding="utf-8").read()
        self.assertIn('"ch_graph.py"', src, "F54 清单门：新模块必须进 wheel include")

    def test_skill_rows_and_budget(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        zh = open(os.path.join(SK, "SKILL_ZH.md"), encoding="utf-8").read()
        self.assertIn("--graph", en)
        self.assertIn("证据图谱", zh)
        self.assertIn("evidence_graph", en)  # MCP 七工具行
        sys.path.insert(0, HERE)
        import skill_budget
        self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])
        self.assertLessEqual(len(zh.splitlines()), skill_budget.BUD["zh"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
