#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v9.3.0 定位点/页级一致性锁（F103）——pinpoint 核验。

锁面：页码别名归一/缩写尾页后缀/卷期一致/分歧逐字段检出/无 csl 诚实不检/
声称缺侧跳过不误报/verify_one 挂 locator_audit/--locator-audit 注记仅旗标
（默认零 note 改）/汇总行/判定零改写/SKILL/预算双副本。"""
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


def _out_with_csl(**csl):
    return {"verdict": "verified", "checks": {"doi_metadata": {
        "matched": True, "csl": dict(csl)}}}


class F103_Pages(unittest.TestCase):
    def test_equal_and_variants(self):
        self.assertTrue(vr._f103_pages_same("100-110", "100-110"))
        self.assertTrue(vr._f103_pages_same("100–110", "100-110"))  # en dash
        self.assertTrue(vr._f103_pages_same(" 100 - 110 ", "100-110"))
        self.assertTrue(vr._f103_pages_same("e1474-502", "e1474-1502"))  # 缩写尾页
        self.assertTrue(vr._f103_pages_same("100-110", "100-10"))
        self.assertTrue(vr._f103_pages_same("100-110", "100\u201410"))  # em dash
        self.assertTrue(vr._f103_pages_same("100-110", "100\u2212110"))  # minus
        self.assertFalse(vr._f103_pages_same("100-1", "100-110"))  # 不误配
        self.assertTrue(vr._f103_pages_same("", "100-110"))  # 空侧不判不符
        self.assertFalse(vr._f103_pages_same("100-110", "100-120"))
        self.assertFalse(vr._f103_pages_same("100", "100-110"))


class F103_LocatorAudit(unittest.TestCase):
    def test_no_csl_checked_false(self):
        a = vr.build_locator_audit({"volume": "10"},
                                   {"checks": {}})
        self.assertFalse(a["checked"])
        self.assertEqual(a["divergences"], [])

    def test_all_match(self):
        a = vr.build_locator_audit(
            {"volume": "10", "issue": "2", "pages": "100-110"},
            _out_with_csl(volume="10", issue="2", page="100-110"))
        self.assertTrue(a["checked"])
        self.assertEqual(a["divergences"], [])

    def test_divergences_each_field(self):
        a = vr.build_locator_audit(
            {"volume": "11", "issue": "3", "pages": "100-120"},
            _out_with_csl(volume="10", issue="2", page="100-110"))
        self.assertEqual(a["divergences"], ["卷", "期", "页"])
        self.assertEqual(a["claimed"]["volume"], "11")
        self.assertEqual(a["registered"]["volume"], "10")

    def test_missing_claimed_fields_skipped(self):
        a = vr.build_locator_audit(
            {"volume": "10"},
            _out_with_csl(volume="10", issue="2", page="100-110"))
        self.assertTrue(a["checked"])
        self.assertEqual(a["divergences"], [])

    def test_claimed_missing_entirely_unchecked(self):
        a = vr.build_locator_audit({}, _out_with_csl(volume="10", issue="2"))
        self.assertFalse(a["checked"])
        self.assertEqual(a["divergences"], [])

    def test_pmid_metadata_csl_fallback(self):
        out = {"checks": {"pmid_metadata": {"matched": True,
                                            "csl": {"volume": "10", "page": "1-9"}}}}
        a = vr.build_locator_audit({"volume": "12", "pages": "1-9"}, out)
        self.assertTrue(a["checked"])
        self.assertEqual(a["divergences"], ["卷"])

    def test_pure_and_deterministic(self):
        ref = {"volume": "10", "issue": "2", "pages": "100-110"}
        out = _out_with_csl(volume="11", page="100-110")
        before = json.dumps([ref, out], sort_keys=True)
        a = vr.build_locator_audit(ref, out)
        b = vr.build_locator_audit(ref, out)
        self.assertEqual(a, b)
        self.assertEqual(json.dumps([ref, out], sort_keys=True), before)

    def test_aliases_and_malformed_inputs(self):
        # 审计可选3/4：别名字段 + 畸形 checks 不抛异常
        a = vr.build_locator_audit(
            {"volume": "10", "page_number": "100-120"},
            {"checks": {"doi_metadata": {"csl": {"volume": "10",
                                                 "pagination": "100-110"}}}})
        self.assertEqual(a["claimed"]["pages"], "100-120")
        self.assertEqual(a["registered"]["pages"], "100-110")
        self.assertEqual(a["divergences"], ["页"])
        for bad in ({"checks": "x"}, {"checks": {"doi_metadata": "x"}},
                    {"checks": {"doi_metadata": {"csl": []}}}):
            r = vr.build_locator_audit({"volume": "10"}, bad)
            self.assertFalse(r["checked"])
        self.assertFalse(vr.build_locator_audit(None, None)["checked"])


class F103_Wiring(unittest.TestCase):
    def test_verify_one_attaches_locator_audit(self):
        r = vr.verify_one({"title": "Paper", "doi": "10.1000/abc",
                           "year": 2023, "source": "J"}, 1, True, 5.0)
        self.assertIn("locator_audit", r)
        self.assertIsInstance(r["locator_audit"], dict)

    def test_cli_locator_flag_note_and_summary(self):
        import contextlib
        import io

        def fake_verify(ref, i, offline, timeout, medical=False):
            return {"index": i, "title": ref.get("title", ""), "url": "",
                    "doi": "10.1000/x", "pmid": "", "arxiv": "",
                    "source": "J", "year": 2023, "tier": "journal",
                    "semantic": "", "verdict": "verified",
                    "http_status": 200, "note": "",
                    "needs_human_check": False, "checks": {},
                    "semantic_audit": None,
                    "locator_audit": {"checked": True,
                                      "claimed": {"volume": "11"},
                                      "registered": {"volume": "10"},
                                      "divergences": ["卷"]}}
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "Paper", "doi": "10.1000/x"}],
                      open(refs, "w", encoding="utf-8"))
            buf = io.StringIO()
            with unittest.mock.patch.object(vr, "verify_one",
                                            side_effect=fake_verify):
                with contextlib.redirect_stdout(buf):
                    rc = vr.main_with_args(["--refs", refs, "--no-cache",
                                            "--locator-audit", "--out",
                                            os.path.join(d, "r.md"),
                                            "--json-out", os.path.join(d, "r.json")])
            self.assertIn(rc, (0, 1))
            self.assertIn("[locator-audit] 比对 1 条；分歧 1 条", buf.getvalue())
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            self.assertIn("定位点审计", j["results"][0].get("note") or "")

    def test_cli_default_no_locator_note(self):
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "Paper", "doi": "10.1000/x", "year": 2023,
                        "source": "J"}], open(refs, "w", encoding="utf-8"))
            vr.main_with_args(["--refs", refs, "--offline", "--out",
                               os.path.join(d, "r.md"), "--json-out",
                               os.path.join(d, "r.json")])
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            self.assertNotIn("定位点审计", j["results"][0].get("note") or "")
            self.assertIn("locator_audit", j["results"][0])


class F103_AuditFixes(unittest.TestCase):
    """v9.3.0 审计必修回归锁：并行跟随者重建/磁盘缓存命中重建/失败计数披露/
    --corpus 不转发提示/note 追加不覆盖/help 作用域声明/SKILL 声明。"""

    def _fake_out(self, ref, i):
        out = {"index": i, "title": ref.get("title", ""), "url": "",
               "doi": ref.get("doi", ""), "pmid": "", "arxiv": "",
               "source": "J", "year": 2023, "tier": "journal",
               "semantic": "", "verdict": "verified", "http_status": 200,
               "note": "", "needs_human_check": False,
               "checks": {"doi_metadata": {
                   "matched": True,
                   "csl": {"volume": "10", "issue": "2", "page": "100-110"}}},
               "semantic_audit": None}
        out["locator_audit"] = vr.build_locator_audit(ref, out)
        out["field_audit"] = vr.build_field_audit(ref, out)
        return out

    def test_follower_rebuilds_locator_audit_per_ref(self):
        import contextlib
        import io
        import unittest.mock as mk
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            json.dump([
                {"title": "Same Paper Title Here", "doi": "10.1000/dup",
                 "year": 2023, "source": "J", "pages": "100-110"},
                {"title": "Same Paper Title Here", "doi": "10.1000/dup",
                 "year": 2023, "source": "J", "pages": "100-120"},
            ], open(refs, "w", encoding="utf-8"))
            buf = io.StringIO()
            with mk.patch.object(vr, "verify_one",
                                 side_effect=lambda ref, i, off, to, med=False:
                                 self._fake_out(ref, i)):
                with contextlib.redirect_stdout(buf):
                    rc = vr.main_with_args([
                        "--refs", refs, "--workers", "2", "--strict",
                        "--cache-path", os.path.join(d, "c.sqlite3"),
                        "--out", os.path.join(d, "r.md"),
                        "--json-out", os.path.join(d, "r.json")])
            self.assertIn(rc, (0, 1))
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            self.assertEqual(j["results"][0]["locator_audit"]["divergences"], [])
            # follower 按自己的 pages=100-120 重建 → 页分歧（继承 leader 会漏报）
            self.assertEqual(j["results"][1]["locator_audit"]["divergences"], ["页"])
            self.assertEqual(
                j["results"][1]["locator_audit"]["claimed"]["pages"], "100-120")

    def test_disk_cache_hit_rebuilds_locator_audit(self):
        import contextlib
        import io
        import unittest.mock as mk
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "Cached Paper Title", "doi": "10.1000/cch",
                        "year": 2023, "source": "J", "pages": "100-130"}],
                      open(refs, "w", encoding="utf-8"))
            cached = self._fake_out(
                {"title": "Cached Paper Title", "doi": "10.1000/cch",
                 "pages": "100-110"}, 1)
            self.assertEqual(cached["locator_audit"]["divergences"], [])
            buf = io.StringIO()
            with mk.patch.object(vr, "_dc_get", return_value=(cached, 2.0)), \
                    mk.patch.object(vr, "verify_one",
                                    side_effect=AssertionError("不应重验")):
                with contextlib.redirect_stdout(buf):
                    rc = vr.main_with_args([
                        "--refs", refs, "--workers", "1",
                        "--cache-path", os.path.join(d, "c.sqlite3"),
                        "--out", os.path.join(d, "r.md"),
                        "--json-out", os.path.join(d, "r.json")])
            self.assertIn(rc, (0, 1))
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            r0 = j["results"][0]
            self.assertIn("磁盘缓存命中", r0["note"])
            # 命中缓存后仍按当前引用重建 claimed → 检出页分歧
            self.assertEqual(r0["locator_audit"]["claimed"]["pages"], "100-130")
            self.assertEqual(r0["locator_audit"]["divergences"], ["页"])

    def test_fail_counter_stderr_and_note_append(self):
        import contextlib
        import io
        import unittest.mock as mk
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "P1", "doi": "10.1/a", "pages": "100-120"},
                       {"title": "P2", "doi": "10.1/b"}],
                      open(refs, "w", encoding="utf-8"))

            def fake(ref, i, off, to, med=False):
                r = self._fake_out(ref, i)
                if i == 1:  # note 已有前序内容 → 追加不覆盖
                    r["note"] = "前序注记"
                else:
                    r.pop("locator_audit", None)  # 模拟构建失败置空
                return r
            out = io.StringIO()
            err = io.StringIO()
            with mk.patch.object(vr, "verify_one", side_effect=fake):
                with contextlib.redirect_stdout(out), \
                        contextlib.redirect_stderr(err):
                    rc = vr.main_with_args([
                        "--refs", refs, "--offline", "--locator-audit",
                        "--out", os.path.join(d, "r.md"),
                        "--json-out", os.path.join(d, "r.json")])
            self.assertIn(rc, (0, 1))
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            n0 = j["results"][0]["note"]
            self.assertTrue(n0.startswith("前序注记；定位点审计："))
            self.assertIn("locator_audit 缺失", err.getvalue())
            self.assertIn("比对 1 条；分歧 1 条", out.getvalue())

    def test_corpus_locator_notice(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            json.dump([{"title": "P1", "doi": "10.1/a"}],
                      open(os.path.join(d, "a.json"), "w", encoding="utf-8"))
            out = io.StringIO()
            err = io.StringIO()
            with contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(err):
                vr.main_with_args([
                    "--corpus", d, "--locator-audit", "--offline",
                    "--out", os.path.join(d, "c.md")])
            self.assertIn("--locator-audit 在语料库模式不转发", err.getvalue())

    def test_scope_declared_in_help_and_skill(self):
        src = open(os.path.join(SK, "scripts", "ch_cli.py"),
                   encoding="utf-8").read()
        self.assertIn("单批次作用域（--corpus 逐文件重入形态不转发）", src)
        zh = open(os.path.join(SK, "SKILL_ZH.md"), encoding="utf-8").read()
        self.assertIn("--corpus 不转发", zh)
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        self.assertIn("not forwarded in --corpus", en)

    def test_follower_and_cache_source_wired(self):
        src = open(os.path.join(SK, "scripts", "ch_cli.py"),
                   encoding="utf-8").read()
        self.assertIn("build_locator_audit(refs[j - 1], r)", src)
        self.assertIn("build_locator_audit(ref, r)", src)


class F103_Integration(unittest.TestCase):
    def test_skill_rows_and_version(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        zh = open(os.path.join(SK, "SKILL_ZH.md"), encoding="utf-8").read()
        self.assertIn("--locator-audit", en)
        self.assertIn("--locator-audit", zh)
        self.assertEqual(vr.VERSION, "10.2.0")
        sys.path.insert(0, HERE)
        import skill_budget
        self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])
        self.assertLessEqual(len(zh.splitlines()), skill_budget.BUD["zh"])

    def test_budget_and_dual_copy(self):
        import hashlib
        from pathlib import Path
        for f in ("ch_registry.py", "ch_verify.py", "ch_cli.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")


if __name__ == "__main__":
    unittest.main(verbosity=2)
