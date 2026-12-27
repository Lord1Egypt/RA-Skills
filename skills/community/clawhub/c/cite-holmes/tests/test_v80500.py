#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v8.5.0 语料库审计模式锁（F95）——文件隔离核验+聚合报告+指纹增量缓存。

与 --refs-dir（合并单批）语义互补：corpus=逐文件边界+聚合统计+未变更文件
零重验。锁面：聚合计数/增量三态（首跑全实跑→复跑全缓存→改一文件只重验一）/指纹
语义（内容或版本或档位变更即重验）/状态损坏 fail-safe 全量重验/上限截断诚实/
确定性排序/纯聚合不改判定/预算双副本。"""
import json
import os
import shutil
import sys
import tempfile
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402


class F95_Corpus(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="ch_t80500_")
        self.out = os.path.join(self.d, "r.md")
        os.makedirs(os.path.join(self.d, "c"))
        with open(os.path.join(self.d, "c", "a.json"), "w", encoding="utf-8") as f:
            json.dump([{"title": "Paper Alpha", "doi": "10.1/aa",
                        "source": "J", "year": 2023}], f, ensure_ascii=False)
        with open(os.path.join(self.d, "c", "b.bib"), "w", encoding="utf-8") as f:
            f.write("@article{g2020, title={Paper Gamma}, year={2020}, journal={JG}}\n")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def _run(self):
        return vr.main_with_args([
            "--corpus", os.path.join(self.d, "c"), "--offline",
            "--out", self.out, "--json-out", os.path.join(self.d, "r.json"),
        ])

    def test_first_run_full_and_aggregates(self):
        rc = self._run()
        self.assertEqual(rc, 0)
        j = json.load(open(os.path.join(self.d, "r.json"), encoding="utf-8"))
        self.assertEqual(j["schema"], "corpus-audit/1")
        self.assertEqual(j["n_files"], 2)
        self.assertEqual(j["n_cached"], 0)
        self.assertEqual(j["n_refs"], 2)
        self.assertTrue(os.path.isfile(self.out))
        md = open(self.out, encoding="utf-8").read()
        self.assertIn("语料库审计报告（F95）", md)
        self.assertIn("| a.json |", md)
        self.assertIn("实跑", md)

    def test_incremental_three_states(self):
        self._run()  # 首跑：全实跑
        j1 = json.load(open(os.path.join(self.d, "r.json"), encoding="utf-8"))
        self.assertEqual(j1["n_cached"], 0)
        self._run()  # 复跑：全缓存（指纹未变零重验）
        j2 = json.load(open(os.path.join(self.d, "r.json"), encoding="utf-8"))
        self.assertEqual(j2["n_cached"], 2)
        self._run()  # 再复跑：仍全缓存（幂等）
        j3 = json.load(open(os.path.join(self.d, "r.json"), encoding="utf-8"))
        self.assertEqual(j3["n_cached"], 2)

    def test_change_one_file_reverifies_only_it(self):
        self._run()
        with open(os.path.join(self.d, "c", "a.json"), "w", encoding="utf-8") as f:
            json.dump([{"title": "Paper Alpha v2", "doi": "10.1/ab",
                        "source": "J", "year": 2024}], f, ensure_ascii=False)
        self._run()
        j = json.load(open(os.path.join(self.d, "r.json"), encoding="utf-8"))
        self.assertEqual(j["n_cached"], 1, "只应重验变更文件")
        by_file = {e["file"]: e for e in j["files"]}
        self.assertFalse(by_file["a.json"]["cached"])
        self.assertTrue(by_file["b.bib"]["cached"])

    def test_version_change_invalidates_all(self):
        self._run()
        # 指纹成分含引擎版本——版本变更→指纹全失配→全量重验
        with unittest.mock.patch.object(vr, "VERSION", "9.9.9-test"):
            self._run()
        j = json.load(open(os.path.join(self.d, "r.json"), encoding="utf-8"))
        self.assertEqual(j["n_cached"], 0)

    def test_corrupt_state_full_rerun(self):
        self._run()
        st_p = os.path.join(self.d, "r.corpus-state.json")
        open(st_p, "w", encoding="utf-8").write("{corrupt!!")
        rc = self._run()
        self.assertEqual(rc, 0, "状态损坏必须 fail-safe 全量重验而非崩溃")
        j = json.load(open(os.path.join(self.d, "r.json"), encoding="utf-8"))
        self.assertEqual(j["n_cached"], 0)

    def test_parse_failed_file_honest(self):
        with open(os.path.join(self.d, "c", "junk.json"), "w", encoding="utf-8") as f:
            f.write("not json at all {{{")
        self._run()
        j = json.load(open(os.path.join(self.d, "r.json"), encoding="utf-8"))
        self.assertEqual(j["n_parse_failed"], 1, "坏文件必须诚实计数")

    def test_truncation_cap(self):
        # 审计可选3：上限截断锁（patch 上限至 2，3 文件→截断披露）
        for i in range(3):
            with open(os.path.join(self.d, "c", f"x{i}.json"), "w",
                      encoding="utf-8") as f:
                json.dump([{"title": f"T{i}", "doi": f"10.1/x{i}"}], f)
        with unittest.mock.patch.object(vr.ch_cli, "_CORPUS_CAP", 2):
            rc = self._run()
        self.assertEqual(rc, 0)
        j = json.load(open(os.path.join(self.d, "r.json"), encoding="utf-8"))
        self.assertTrue(j["truncated"])
        self.assertEqual(j["n_files"], 2)

    def test_self_swallow_excluded(self):
        # 审计必修4回归锁：--out 落语料目录内，复跑不自吞产物
        inner_out = os.path.join(self.d, "c", "r.md")
        for _ in range(2):
            rc = vr.main_with_args(["--corpus", os.path.join(self.d, "c"),
                                    "--offline", "--out", inner_out,
                                    "--json-out", os.path.join(self.d, "r.json")])
            self.assertEqual(rc, 0)
        j = json.load(open(os.path.join(self.d, "r.json"), encoding="utf-8"))
        names = [e["file"] for e in j["files"]]
        self.assertNotIn("r.md", names, "产物文件被自吞")
        self.assertNotIn("r.corpus-state.json", names)

    def test_flag_forwarding_in_fingerprint(self):
        # 审计必修2回归锁：判定旗标变化→指纹变化（缓存失效）
        import types
        base = types.SimpleNamespace(
            profile="general", offline=True, timeout=10.0, strict=False,
            cn=False, proxy="", require_version=False, retraction_cache="",
            mailto="", openalex_key="", ncbi_key="", no_contexts=False,
            no_cache=False, cache_ttl=168.0, refresh_cache=False)
        fp1 = vr._corpus_fingerprint(self._fp_path(), base)
        base2 = types.SimpleNamespace(**{**base.__dict__, "timeout": 33.0})
        fp2 = vr._corpus_fingerprint(self._fp_path(), base2)
        self.assertNotEqual(fp1, fp2, "timeout 变化必须失效缓存")

    def _fp_path(self):
        return os.path.join(self.d, "c", "a.json")

    def test_ris_not_claimed(self):
        src = open(os.path.join(SK, "scripts", "ch_cli.py"), encoding="utf-8").read()
        # 审计必修1：corpus 输入扩展名不含 .ris（无 RIS 导入器；注意 RIS 导出
        # 合法存在，只锁 corpus 输入面）
        self.assertIn('_CORPUS_EXTS = (".json", ".bib", ".md")', src)

    def test_missing_dir_rc2(self):
        rc = vr.main_with_args(["--corpus", os.path.join(self.d, "nope"),
                                "--offline", "--out", self.out])
        self.assertEqual(rc, 2)

    def test_deterministic_order(self):
        self._run()
        j = json.load(open(os.path.join(self.d, "r.json"), encoding="utf-8"))
        files = [e["file"] for e in j["files"]]
        self.assertEqual(files, sorted(files), "文件序必须确定性（按名排序）")


class F95_Integration(unittest.TestCase):
    def test_budget_and_dual_copy(self):
        import hashlib
        self.assertLess(os.path.getsize(os.path.join(SK, "scripts", "ch_cli.py")),
                        122_894)
        a = hashlib.sha256(open(os.path.join(SK, "scripts", "ch_cli.py"), "rb").read()).hexdigest()
        b = hashlib.sha256(open(os.path.join(SK, "mcp", "ch_cli.py"), "rb").read()).hexdigest()
        self.assertEqual(a, b)

    def test_refs_dir_semantics_untouched(self):
        src = open(os.path.join(SK, "scripts", "ch_cli.py"), encoding="utf-8").read()
        self.assertIn('"--refs-dir"', src)  # 合并单批语义共存不重叠
        self.assertIn('_corpus_run(args)', src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
