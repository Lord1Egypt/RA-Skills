#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v8.6.0 judge 结构化协议 v2 锁（F96）——quote-anchored 判定+确定性回验。

核心语义：LLM 裁判的判定必须逐字锚定 EVIDENCE 原文（quote），引擎确定性回验
锚点——quote-unverified 一律降 NEI（诚实降级），绝不保留无锚结论；v1 label-only
端点向后兼容（degraded=v1-schema）。附五份 JSON Schema 工件的构形闸
（typed output 的依赖自由化落地）。"""
import glob
import json
import shutil
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402

_EVIDENCE = ("A pentavalent rotavirus vaccine was evaluated in a large "
             "placebo-controlled trial involving 70,306 healthy infants.")


class F96_Parse(unittest.TestCase):
    def test_anchored_verdict_accepted(self):
        payload = json.dumps({"label": "SUPPORTS",
                              "quote": "placebo-controlled trial involving 70,306",
                              "confidence": "high", "reason": "原文直接支持"})
        out = vr.parse_judge_v2(payload, _EVIDENCE,
                                ("SUPPORTS", "CONTRADICTS", "NEI"))
        self.assertEqual(out["label"], "SUPPORTS")
        self.assertTrue(out["quote_verified"])

    def test_unanchored_quote_downgrades_to_nei(self):
        # 核心语义锁：无锚判定绝不保留——quote 不在 evidence 里 → NEI
        payload = json.dumps({"label": "SUPPORTS",
                              "quote": "this trial was conducted on mars",
                              "confidence": "high"})
        out = vr.parse_judge_v2(payload, _EVIDENCE,
                                ("SUPPORTS", "CONTRADICTS", "NEI"))
        self.assertEqual(out["label"], "NEI")
        self.assertFalse(out["quote_verified"])
        self.assertEqual(out["degraded"], "quote-unverified")

    def test_v1_label_only_compat(self):
        out = vr.parse_judge_v2("SUPPORTS", _EVIDENCE,
                                ("SUPPORTS", "CONTRADICTS", "NEI"))
        self.assertEqual(out["label"], "SUPPORTS")
        self.assertEqual(out["degraded"], "v1-schema")

    def test_garbage_unparsed(self):
        out = vr.parse_judge_v2("我觉得还行吧", _EVIDENCE,
                                ("SUPPORTS", "CONTRADICTS", "NEI"))
        self.assertEqual(out["label"], "NEI")
        self.assertIn("unparsed", str(out.get("degraded")))

    def test_nei_label_passes_through(self):
        out = vr.parse_judge_v2(json.dumps({"label": "NEI", "quote": ""}),
                                _EVIDENCE, ("SUPPORTS", "CONTRADICTS", "NEI"))
        self.assertEqual(out["label"], "NEI")


class F96_QuoteVerify(unittest.TestCase):
    def test_exact_and_normalized(self):
        self.assertTrue(vr.verify_quote_in_evidence(
            "placebo-controlled trial", _EVIDENCE))
        self.assertTrue(vr.verify_quote_in_evidence(
            "Placebo-Controlled  Trial,", _EVIDENCE))  # 大小写/标点归一

    def test_mismatch_and_empty(self):
        self.assertFalse(vr.verify_quote_in_evidence("mars trial", _EVIDENCE))
        self.assertFalse(vr.verify_quote_in_evidence("", _EVIDENCE))
        self.assertFalse(vr.verify_quote_in_evidence("x", ""))


class F96_PromptAndSchema(unittest.TestCase):
    def test_prompt_carries_citation_constraint(self):
        # 证据引用约束指令必须在 prompt 模板内（source 级）
        src = open(os.path.join(SK, "scripts", "ch_semantic.py"),
                   encoding="utf-8").read()
        self.assertIn("quote 必须逐字来自 EVIDENCE", src)
        self.assertIn('"quote": {"type": "string"}', src)  # ollama format schema v2
        self.assertIn("parse_judge_v2(out, evidence, labels)", src)

    def test_v1_behaviour_regression(self):
        # 向后兼容回归：无 quote 的 reply 在 v1 语义下仍产判定（degraded 标记）
        out = vr.parse_judge_v2("CONTRADICTS the claim", _EVIDENCE,
                                ("SUPPORTS", "CONTRADICTS", "NEI"))
        self.assertEqual(out["label"], "CONTRADICTS")
        self.assertEqual(out["degraded"], "v1-schema")


class F96_SchemaArtifacts(unittest.TestCase):
    """五份 JSON Schema 工件构形闸：引擎实产输出对 required 面结构吻合
    （typed output 的依赖自由化落地——MCP 2026-07-28 outputSchema 吸收）。"""

    def _schemas(self):
        d = os.path.join(SK, "references", "schemas")
        return {os.path.basename(p): json.load(open(p, encoding="utf-8"))
                for p in sorted(glob.glob(os.path.join(d, "*.schema.json")))}

    def test_five_schemas_present_and_wellformed(self):
        s = self._schemas()
        self.assertEqual(len(s), 5, f"schema 工件数 {len(s)} ≠ 5")
        for name, sc in s.items():
            self.assertEqual(sc.get("$schema"),
                             "http://json-schema.org/draft-07/schema#",
                             f"{name} 缺 draft-07 声明")
            self.assertIn("required", sc)

    def test_engine_outputs_match_schemas(self):
        # 审计必修3：构形闸用**引擎实产**（--offline 真报告+真 corpus run），
        # 校验 verdict enum+嵌套 required——非手造 dict 顶层冒烟
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            with open(refs, "w", encoding="utf-8") as f:
                json.dump([{"title": "Alpha Study", "doi": "10.1/a",
                            "source": "Journal of X", "year": 2023}], f)
            out = os.path.join(d, "r.md")
            vr.main_with_args(["--refs", refs, "--offline", "--graph",
                               "--compliance", "--out", out,
                               "--json-out", os.path.join(d, "r.json")])
            report = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            s = self._schemas()
            for key in s["results.schema.json"]["required"]:
                self.assertIn(key, report, f"results 缺 required 键 {key}")
            for it in report["results"]:
                for key in ("index", "title", "verdict"):
                    self.assertIn(key, it)
                self.assertIn(it["verdict"],
                              s["results.schema.json"]["properties"]["results"]
                              ["items"]["properties"]["verdict"]["enum"])
            g = report["evidence_graph"]
            for key in s["evidence-graph.schema.json"]["required"]:
                self.assertIn(key, g)
            self.assertEqual(g["schema"], "evidence-graph/1")
            for node in g["nodes"]:
                for key in ("id", "kind", "label"):
                    self.assertIn(key, node)
                self.assertIn(node["kind"], ("claim", "source", "check"))
            for edge in g["edges"]:
                self.assertIn(edge["kind"], ("cites", "evidence"))
            comp = report["submission_compliance"]
            for key in s["submission-compliance.schema.json"]["required"]:
                self.assertIn(key, comp)
            self.assertIn(comp["verdict"], ("READY", "CONDITIONAL", "NOT READY"))
            for it in comp["items"]:
                for key in ("id", "name", "status", "detail"):
                    self.assertIn(key, it)
                self.assertIn(it["status"], ("pass", "warn", "fail", "n/a"))
            # 真 corpus run 对 corpus-audit schema
            cdir = os.path.join(d, "c")
            os.makedirs(cdir)
            shutil.copy(refs, os.path.join(cdir, "a.json"))
            vr.main_with_args(["--corpus", cdir, "--offline",
                               "--out", os.path.join(d, "cr.md"),
                               "--json-out", os.path.join(d, "cr.json")])
            corpus = json.load(open(os.path.join(d, "cr.json"), encoding="utf-8"))
            for key in s["corpus-audit.schema.json"]["required"]:
                self.assertIn(key, corpus)
            self.assertEqual(corpus["schema"], "corpus-audit/1")
            for e in corpus["files"]:
                self.assertIn("file", e)
        # verdict-v2 形态：锚定判定输出键吻合
        v2 = vr.parse_judge_v2(
            json.dumps({"label": "SUPPORTS", "quote": "placebo-controlled",
                        "confidence": "high", "reason": "r"}),
            _EVIDENCE, ("SUPPORTS", "CONTRADICTS", "NEI"))
        for key in s["verdict-v2.schema.json"]["required"]:
            self.assertIn(key, v2)

    def test_corpus_schema_shape(self):
        # corpus 离线形态（直接构造——run_corpus 需目录；此处锁 schema required 面）
        s = self._schemas()
        sample = {"schema": "corpus-audit/1", "n_files": 1, "n_refs": 1,
                  "files": [{"file": "a.json"}]}
        for key in s["corpus-audit.schema.json"]["required"]:
            self.assertIn(key, sample)


class F96_Integration(unittest.TestCase):
    def test_skill_rows(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        self.assertIn("quote-anchored", en)

    def test_budget_and_dual_copy(self):
        import hashlib
        self.assertLess(os.path.getsize(os.path.join(SK, "scripts", "ch_semantic.py")),
                        122_894)
        a = hashlib.sha256(open(os.path.join(SK, "scripts", "ch_semantic.py"), "rb").read()).hexdigest()
        b = hashlib.sha256(open(os.path.join(SK, "mcp", "ch_semantic.py"), "rb").read()).hexdigest()
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main(verbosity=2)
