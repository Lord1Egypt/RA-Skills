#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v8.8.0 性能与规模化锁（F98）——批次可观测性+吞吐基准+workers 转发。

锁面：--progress stderr 进度行与吞吐行（不影响报告/stdout 结构）/无旗标零
progress 泄漏/bench_throughput 工具语义保真（双口径判定一致+schema）/corpus
workers 性能旗标转发（进 argv 不进指纹——不改判定的旗标不失效缓存）/corpus
吞吐指标字段/预算双副本。"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402


def _refs(n):
    return [{"title": f"Progress Ref {i:04d}", "doi": f"10.1/p.{i:04d}",
             "source": "J", "year": 2020} for i in range(1, n + 1)]


class F98_Progress(unittest.TestCase):
    def test_progress_lines_on_offline_batch(self):
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            with open(refs, "w", encoding="utf-8") as f:
                json.dump(_refs(30), f, ensure_ascii=False)
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc = vr.main_with_args(["--refs", refs, "--offline",
                                        "--progress", "--out",
                                        os.path.join(d, "r.md"),
                                        "--json-out", os.path.join(d, "r.json")])
            self.assertEqual(rc, 0)
            e = err.getvalue()
            self.assertIn("[progress] 25/30 条", e)
            self.assertIn("[progress] 吞吐", e)
            self.assertIn("条/分钟", e)

    def test_no_flag_no_progress(self):
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            with open(refs, "w", encoding="utf-8") as f:
                json.dump(_refs(30), f, ensure_ascii=False)
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                vr.main_with_args(["--refs", refs, "--offline", "--out",
                                   os.path.join(d, "r.md"),
                                   "--json-out", os.path.join(d, "r.json")])
            self.assertNotIn("[progress]", err.getvalue())

    def test_report_content_unaffected(self):
        # 可观测性只在 stderr：报告/JSON 结构零变化
        outs = []
        for flag in (["--progress"], []):
            with tempfile.TemporaryDirectory() as d:
                refs = os.path.join(d, "refs.json")
                with open(refs, "w", encoding="utf-8") as f:
                    json.dump(_refs(3), f, ensure_ascii=False)
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    vr.main_with_args(["--refs", refs, "--offline"] + flag +
                                      ["--out", os.path.join(d, "r.md"),
                                       "--json-out", os.path.join(d, "r.json")])
                j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
                j.pop("version", None)
                outs.append(json.dumps(j, sort_keys=True))
        self.assertEqual(outs[0], outs[1], "--progress 不得影响报告/JSON")


class F98_Bench(unittest.TestCase):
    def test_bench_tool_semantics(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "bench_t", os.path.join(SK, "tools", "bench_throughput.py"))
        bench = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bench)
        with tempfile.TemporaryDirectory() as d:
            jout = os.path.join(d, "bench.json")
            # argv 完整保存/还原（审计可选：argv[0] 卫生）
            saved_argv = list(sys.argv)
            sys.argv = ["bench_throughput.py", "--n", "40",
                        "--json-out", jout]
            try:
                rc = bench.main()
            finally:
                sys.argv = saved_argv
            self.assertEqual(rc, 0)
            s = json.load(open(jout, encoding="utf-8"))
            self.assertEqual(s["schema"], "bench-throughput/1")
            self.assertEqual(s["n"], 40)
            self.assertIn("speedup", s)
            self.assertEqual(s["verdict_fidelity_gate"], "PASS")  # 审计必修1实装闸
            self.assertIn("强制串行", s["note"])  # 诚实边界：非并行加速

    def test_bench_synthetic_deterministic(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "bench_t2", os.path.join(SK, "tools", "bench_throughput.py"))
        bench = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bench)
        a = bench._synthetic_refs(5)
        b = bench._synthetic_refs(5)
        self.assertEqual(a, b, "合成批必须确定性")


class F98_Corpus(unittest.TestCase):
    def test_workers_forwarded_not_in_fingerprint(self):
        import types
        base = types.SimpleNamespace(
            profile="general", offline=True, timeout=10.0, strict=False,
            cn=False, proxy="", require_version=False, retraction_cache="",
            mailto="", openalex_key="", ncbi_key="", no_contexts=False,
            no_cache=False, cache_ttl=168.0, refresh_cache=False, workers=1)
        args2 = types.SimpleNamespace(**{**base.__dict__, "workers": 8})
        inner1 = vr._corpus_inner_args(base, "/tmp/a.json", "/tmp/o.md", "/tmp/o.json")
        inner2 = vr._corpus_inner_args(args2, "/tmp/a.json", "/tmp/o.md", "/tmp/o.json")
        self.assertIn("--workers", " ".join(inner2), "workers 必须转发内层")
        self.assertIn("--workers 8", " ".join(inner2))
        self.assertEqual(vr._corpus_opts_sig(base), vr._corpus_opts_sig(args2),
                         "性能旗标不得进指纹（改 workers 不失效缓存）")

    def test_corpus_throughput_fields(self):
        with tempfile.TemporaryDirectory() as d:
            cd = os.path.join(d, "c")
            os.makedirs(cd)
            with open(os.path.join(cd, "a.json"), "w", encoding="utf-8") as f:
                json.dump([{"title": "T", "doi": "10.1/x"}], f)
            vr.main_with_args(["--corpus", cd, "--offline",
                               "--out", os.path.join(d, "r.md"),
                               "--json-out", os.path.join(d, "r.json")])
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            self.assertIn("elapsed_sec", j)
            self.assertIn("refs_per_sec", j)


class F98_Integration(unittest.TestCase):
    def test_budget_and_dual_copy(self):
        import hashlib
        self.assertLess(os.path.getsize(os.path.join(SK, "scripts", "ch_cli.py")),
                        122_894)
        a = hashlib.sha256(open(os.path.join(SK, "scripts", "ch_cli.py"), "rb").read()).hexdigest()
        b = hashlib.sha256(open(os.path.join(SK, "mcp", "ch_cli.py"), "rb").read()).hexdigest()
        self.assertEqual(a, b)

    def test_skill_rows(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        self.assertIn("--progress", en)


if __name__ == "__main__":
    unittest.main(verbosity=2)
