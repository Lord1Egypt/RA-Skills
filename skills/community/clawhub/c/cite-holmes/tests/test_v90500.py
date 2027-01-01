#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v9.5.0 基线对比监测锁（F105）——--baseline diff。

锁面：条目身份键（DOI 归一→PMID→arXiv→标题归一）/重复键后缀/新增/消失/
判定变化/新现撤稿（checks.retraction 与 openalex_cross 两路）/注记变化/
基线形态（dict+list）/非法基线 ValueError/纯函数不改入参/渲染/CLI sidecar+
JSON+汇总/默认零改动/非法基线 rc=2/--corpus 提示/SKILL/预算/双副本。"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402


def _r(doi="", title="Paper", verdict="verified", note="", retracted=None,
       oa_retracted=False, pm=""):
    checks = {}
    if retracted is not None:
        checks["retraction"] = {"retracted": bool(retracted)}
    if oa_retracted:
        checks["openalex_cross"] = {"is_retracted": True}
    return {"doi": doi, "pmid": pm, "arxiv": "", "title": title,
            "verdict": verdict, "note": note, "checks": checks}


class F105_Key(unittest.TestCase):
    def test_key_priority_and_norm(self):
        self.assertEqual(vr._f105_key(_r(doi="10.1000/ABC")), "doi:10.1000/abc")
        self.assertEqual(vr._f105_key({"doi": "https://doi.org/10.1/x"}),
                         "doi:10.1/x")
        self.assertEqual(vr._f105_key({"doi": "", "pmid": "12345678"}),
                         "pmid:12345678")
        self.assertEqual(vr._f105_key({"arxiv": "arXiv:2103.12345"}),
                         "arxiv:2103.12345")
        k = vr._f105_key({"title": "A Study: Of Things! (2023)"})
        self.assertTrue(k.startswith("title:a study of things 2023"), k)
        self.assertEqual(vr._f105_key({"title": ""}), "")
        self.assertEqual(vr._f105_key(None), "")


class F105_Diff(unittest.TestCase):
    def test_added_removed_and_verdict_changed(self):
        prev = {"version": "9.4.0", "results": [
            _r(doi="10.1000/a", verdict="verified"),
            _r(doi="10.1000/b", verdict="verified"),
        ]}
        cur = [_r(doi="10.1000/a", verdict="partial"),
               _r(doi="10.1000/c", verdict="verified")]
        d = vr.build_baseline_diff(cur, prev)
        self.assertEqual(d["counts"]["added"], 1)
        self.assertEqual(d["counts"]["removed"], 1)
        self.assertEqual(d["counts"]["verdict_changed"], 1)
        self.assertEqual(d["added"][0]["key"], "doi:10.1000/c")
        self.assertEqual(d["removed"][0]["key"], "doi:10.1000/b")
        vc = d["verdict_changed"][0]
        self.assertEqual((vc["key"], vc["from"], vc["to"]),
                         ("doi:10.1000/a", "verified", "partial"))
        self.assertEqual(d["baseline_version"], "9.4.0")
        self.assertEqual(d["n_baseline"], 2)
        self.assertEqual(d["n_current"], 2)

    def test_retraction_new_two_paths_and_no_false_new(self):
        prev = [_r(doi="10.1000/a", retracted=False),
                _r(doi="10.1000/b", retracted=True),
                _r(doi="10.1000/c")]
        cur = [_r(doi="10.1000/a", retracted=True),
               _r(doi="10.1000/b", retracted=True),
               _r(doi="10.1000/c", oa_retracted=True)]
        d = vr.build_baseline_diff(cur, prev)
        self.assertEqual(d["counts"]["retraction_new"], 2)
        self.assertEqual(sorted(x["key"] for x in d["retraction_new"]),
                         ["doi:10.1000/a", "doi:10.1000/c"])
        self.assertEqual(d["counts"]["verdict_changed"], 0)

    def test_notes_changed_and_unchanged(self):
        prev = [_r(doi="10.1000/a", note="old"), _r(doi="10.1000/b", note="same")]
        cur = [_r(doi="10.1000/a", note="old；new"), _r(doi="10.1000/b", note="same")]
        d = vr.build_baseline_diff(cur, prev)
        self.assertEqual(d["counts"]["notes_changed"], 1)
        nc = d["notes_changed"][0]
        self.assertEqual((nc["key"], nc["prev_note"], nc["note"]),
                         ("doi:10.1000/a", "old", "old；new"))

    def test_duplicate_keys_suffix_no_overwrite(self):
        prev = [_r(doi="10.1000/a", title="T1"), _r(doi="10.1000/a", title="T2")]
        cur = [_r(doi="10.1000/a", title="T1")]
        d = vr.build_baseline_diff(cur, prev)
        self.assertEqual(d["n_baseline"], 2)
        self.assertEqual(d["n_current"], 1)
        self.assertEqual(d["counts"]["removed"], 1)
        self.assertEqual(d["removed"][0]["key"], "doi:10.1000/a")

    def test_invalid_baseline_and_malformed_entries(self):
        with self.assertRaises(ValueError):
            vr.build_baseline_diff([], "not a dict")
        with self.assertRaises(ValueError):
            vr.build_baseline_diff([], {"version": "x"})
        # 畸形条目跳过不炸
        d = vr.build_baseline_diff(["x", _r(doi="10.1/a")],
                                   {"results": ["y", _r(doi="10.1/a")]})
        self.assertEqual(d["n_current"], 1)
        self.assertEqual(d["n_baseline"], 1)
        self.assertEqual(d["counts"]["added"], 0)

    def test_pure_deterministic(self):
        prev = {"results": [_r(doi="10.1000/a")]}
        cur = [_r(doi="10.1000/a", verdict="partial")]
        before = json.dumps([cur, prev], sort_keys=True)
        a = vr.build_baseline_diff(cur, prev)
        b = vr.build_baseline_diff(cur, prev)
        self.assertEqual(a, b)
        self.assertEqual(json.dumps([cur, prev], sort_keys=True), before)


class F105_Render(unittest.TestCase):
    def test_render_sections_and_escape(self):
        prev = [_r(doi="10.1/a", title="Old Paper", verdict="verified")]
        cur = [_r(doi="10.1/a", title="Old Paper", verdict="partial",
                  note="a|b"),
               _r(doi="10.1/b", title="New Paper", verdict="verified")]
        d = vr.build_baseline_diff(cur, prev)
        md = vr.render_baseline_md(d)
        self.assertIn("# 基线对比报告（F105）", md)
        self.assertIn("新增 1 / 消失 0 / 判定变化 1 / 新现撤稿 0 / 注记变化 1", md)
        self.assertIn("New Paper", md)
        self.assertIn("a\\|b", md)
        self.assertIn("（无）", md)  # 消失/新现撤稿 空节
        self.assertIn("判定变化（1）", md)


class F105_CLI(unittest.TestCase):
    def test_cli_baseline_sidecar_json_summary(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            prev_p = os.path.join(d, "prev.json")
            json.dump({"version": "9.4.0", "results": [
                {"index": 1, "title": "Paper One", "doi": "10.1000/abc",
                 "pmid": "", "arxiv": "", "source": "J", "year": 2023,
                 "verdict": "verified", "note": "", "checks": {}}]},
                open(prev_p, "w", encoding="utf-8"))
            refs = os.path.join(d, "r.json")
            json.dump([{"title": "Paper One", "doi": "10.1000/abc",
                        "source": "J", "year": 2023}],
                      open(refs, "w", encoding="utf-8"))
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = vr.main_with_args([
                    "--refs", refs, "--offline", "--baseline", prev_p,
                    "--out", os.path.join(d, "o.md"),
                    "--json-out", os.path.join(d, "o.json")])
            self.assertIn(rc, (0, 1))
            out = buf.getvalue()
            self.assertIn("[baseline] 新增 0 / 消失 0 / 判定变化 1", out)
            self.assertIn("变更报告", out)
            j = json.load(open(os.path.join(d, "o.json"), encoding="utf-8"))
            self.assertIn("baseline_diff", j)
            self.assertEqual(j["baseline_diff"]["counts"]["verdict_changed"], 1)
            self.assertEqual(j["baseline_diff"]["verdict_changed"][0]["to"],
                             "partial")
            md = open(os.path.join(d, "o.BASELINE.md"), encoding="utf-8").read()
            self.assertIn("Paper One", md)
            self.assertIn("判定变化（1）", md)
            # 基线不改判定语义
            self.assertEqual(j["results"][0]["verdict"], "partial")

    def test_cli_without_baseline_no_sidecar(self):
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "r.json")
            json.dump([{"title": "Paper One", "doi": "10.1000/abc"}],
                      open(refs, "w", encoding="utf-8"))
            vr.main_with_args(["--refs", refs, "--offline",
                               "--out", os.path.join(d, "o.md"),
                               "--json-out", os.path.join(d, "o.json")])
            j = json.load(open(os.path.join(d, "o.json"), encoding="utf-8"))
            self.assertNotIn("baseline_diff", j)
            self.assertFalse(os.path.exists(os.path.join(d, "o.BASELINE.md")))

    def test_cli_invalid_baseline_rc2(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            refs = os.path.join(d, "r.json")
            json.dump([{"title": "Paper One", "doi": "10.1000/abc"}],
                      open(refs, "w", encoding="utf-8"))
            bad = os.path.join(d, "bad.json")
            open(bad, "w", encoding="utf-8").write("{not json")
            err = io.StringIO()
            out = io.StringIO()
            with contextlib.redirect_stdout(out), \
                    contextlib.redirect_stderr(err):
                rc = vr.main_with_args([
                    "--refs", refs, "--offline", "--baseline", bad,
                    "--recover", "--trace", os.path.join(d, "trace.jsonl"),
                    "--out", os.path.join(d, "o.md")])
            self.assertEqual(rc, 2)
            self.assertIn("基线", err.getvalue())
            # 审计必修5：早期校验——无核验输出、无产物、无 trace
            self.assertEqual(out.getvalue().strip(), "")
            self.assertFalse(os.path.exists(os.path.join(d, "o.md")))
            self.assertFalse(os.path.exists(os.path.join(d, "o.json")))
            self.assertFalse(os.path.exists(os.path.join(d, "o.recover.md")))
            self.assertFalse(os.path.exists(os.path.join(d, "trace.jsonl")))
            # 语义非法（缺 results）与空路径同样 rc=2
            bad2 = os.path.join(d, "bad2.json")
            json.dump({"version": "9.4.0"}, open(bad2, "w", encoding="utf-8"))
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(vr.main_with_args([
                    "--refs", refs, "--offline", "--baseline", bad2,
                    "--out", os.path.join(d, "o.md")]), 2)
                self.assertEqual(vr.main_with_args([
                    "--refs", refs, "--offline", "--baseline", "",
                    "--out", os.path.join(d, "o.md")]), 2)

    def test_corpus_baseline_notice(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            cdir = os.path.join(d, "corpus")
            os.makedirs(cdir)
            json.dump([{"title": "P1", "doi": "10.1/a"}],
                      open(os.path.join(cdir, "a.json"), "w", encoding="utf-8"))
            prev_p = os.path.join(d, "prev.json")
            json.dump({"results": []}, open(prev_p, "w", encoding="utf-8"))
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                vr.main_with_args(["--corpus", cdir, "--baseline", prev_p,
                                   "--offline", "--out", os.path.join(d, "c.md")])
            self.assertIn("--baseline 在语料库模式不转发", err.getvalue())
            self.assertFalse(os.path.exists(os.path.join(d, "c.BASELINE.md")))
            self.assertFalse(os.path.exists(os.path.join(d, "BASELINE.md")))


class F105_AuditFixes(unittest.TestCase):
    """v9.5.0 审计必修回归锁：重复键按题名配对/缓存注记归一/verdict 类型归一/
    畸形渲染/早期校验零副作用/键归一扩展/跳过计数与分布同口径。"""

    def test_duplicate_group_matched_by_title_order_independent(self):
        a = _r(doi="10.1/a", title="Title One", verdict="verified", note="n1")
        b = _r(doi="10.1/a", title="Title Two", verdict="partial", note="n2")
        d = vr.build_baseline_diff([b, a], {"results": [a, b]})
        self.assertEqual(d["counts"]["verdict_changed"], 0)
        self.assertEqual(d["counts"]["notes_changed"], 0)
        self.assertEqual(d["counts"]["added"], 0)
        self.assertEqual(d["counts"]["removed"], 0)
        # 组内删除：只剩 B → A removed，B 不再被错配
        d2 = vr.build_baseline_diff([b], {"results": [a, b]})
        self.assertEqual((d2["counts"]["added"], d2["counts"]["removed"]), (0, 1))
        self.assertEqual(d2["removed"][0]["title"], "Title One")
        self.assertEqual(d2["counts"]["verdict_changed"], 0)
        # 组内插入：基线仅 A，当前 A+B → B added
        d3 = vr.build_baseline_diff([a, b], {"results": [a]})
        self.assertEqual((d3["counts"]["added"], d3["counts"]["removed"]), (1, 0))
        self.assertEqual(d3["added"][0]["title"], "Title Two")

    def test_cache_hit_note_normalized(self):
        prev = [_r(doi="10.1/a", note="")]
        cur = [_r(doi="10.1/a", note="磁盘缓存命中（2h 前验证；--refresh-cache 强制重验）")]
        self.assertEqual(vr.build_baseline_diff(cur, prev)["counts"]["notes_changed"], 0)
        prev2 = [_r(doi="10.1/a", note="old；磁盘缓存命中（1h 前验证；--refresh-cache 强制重验）")]
        cur2 = [_r(doi="10.1/a", note="old；磁盘缓存命中（5h 前验证；--refresh-cache 强制重验）")]
        self.assertEqual(vr.build_baseline_diff(cur2, prev2)["counts"]["notes_changed"], 0)
        cur3 = [_r(doi="10.1/a", note="old；new")]
        self.assertEqual(vr.build_baseline_diff(cur3, prev2)["counts"]["notes_changed"], 1)

    def test_verdict_type_normalized_and_no_crash(self):
        d = vr.build_baseline_diff(
            [{"doi": "10.1/a", "title": "T", "verdict": "", "note": "", "checks": {}}],
            {"results": [{"doi": "10.1/a", "title": "T", "verdict": None,
                          "note": "", "checks": {}}]})
        self.assertEqual(d["counts"]["verdict_changed"], 0)
        d2 = vr.build_baseline_diff(
            [{"doi": "10.1/a", "title": "T", "verdict": "verified", "note": "",
              "checks": {}}],
            {"results": [{"doi": "10.1/a", "title": "T", "verdict": {"a": 1},
                          "note": "", "checks": {}}]})
        self.assertEqual(d2["dist_prev"], {"?": 1})
        self.assertIsInstance(d2["counts"]["verdict_changed"], int)

    def test_retraction_flag_strict_truthiness(self):
        prev = [{"doi": "10.1/a", "title": "T", "verdict": "verified", "note": "",
                 "checks": {"retraction": {"retracted": "false"}}}]
        cur = [{"doi": "10.1/a", "title": "T", "verdict": "verified", "note": "",
                "checks": {"retraction": {"retracted": True}}}]
        self.assertEqual(vr.build_baseline_diff(cur, prev)["counts"]["retraction_new"], 1)
        cur2 = [{"doi": "10.1/a", "title": "T", "verdict": "verified", "note": "",
                 "checks": {"retraction": {"retracted": "false"}}}]
        self.assertEqual(vr.build_baseline_diff(cur2, prev)["counts"]["retraction_new"], 0)

    def test_render_malformed_diff_robust(self):
        cases = [None, "x", {"counts": [1]}, {"counts": 5, "added": "x"},
                 {"added": {"a": 1}}, {"dist_prev": 5, "counts": None},
                 {"added": [1, "x", {"title": "ok\npipe|x", "verdict": "v",
                                     "key": "k"}], "counts": {"added": "bad"},
                  "n_baseline": "x"}]
        for bad in cases:
            md = vr.render_baseline_md(bad)
            self.assertIsInstance(md, str)
            self.assertIn("# 基线对比报告（F105）", md)
        md = vr.render_baseline_md(cases[-1])
        self.assertIn("ok pipe\\|x", md)

    def test_key_normalization_extended(self):
        self.assertEqual(vr._f105_key({"pmid": "PMID: 12345678"}), "pmid:12345678")
        self.assertEqual(
            vr._f105_key({"pmid": "https://pubmed.ncbi.nlm.nih.gov/12345678/"}),
            "pmid:12345678")
        self.assertEqual(vr._f105_key({"arxiv": "arXiv:2103.12345"}),
                         "arxiv:2103.12345")
        self.assertEqual(vr._f105_key({"arxiv": "https://arxiv.org/abs/2103.12345"}),
                         "arxiv:2103.12345")
        self.assertEqual(
            vr._f105_key({"arxiv": "https://arxiv.org/pdf/2103.12345.pdf"}),
            "arxiv:2103.12345")
        self.assertEqual(vr._f105_key({"doi": "10.1000/ABC."}), "doi:10.1000/abc")
        self.assertEqual(vr._f105_key({"doi": "<10.1000/abc>"}), "doi:10.1000/abc")
        self.assertEqual(vr._f105_key({"doi": "doi: 10.1000/xyz)"}),
                         "doi:10.1000/xyz")
        self.assertEqual(vr._f105_key({"title": "Café Study"}),
                         "title:café study")
        self.assertNotEqual(vr._f105_key({"title": "Café Study"}),
                            vr._f105_key({"title": "Cafe Study"}))
        self.assertEqual(vr._f105_key({"title": "α β Study"}),
                         "title:α β study")
        self.assertEqual(vr._f105_key({"title": "(无标题)",
                                       "url": "https://example.org/x/"}),
                         "url:example.org/x")
        self.assertEqual(vr._f105_key({"title": "(无标题)"}), "")

    def test_skipped_counts_and_dist_same_filter(self):
        junk = {"title": "!!!", "verdict": "verified", "note": "", "checks": {}}
        good = _r(doi="10.1/a")
        d = vr.build_baseline_diff([junk, good], {"results": [junk, good]})
        self.assertEqual(d["n_current"], 1)
        self.assertEqual(d["n_baseline"], 1)
        self.assertEqual(d["counts"]["skipped_current"], 1)
        self.assertEqual(d["counts"]["skipped_baseline"], 1)
        self.assertEqual(d["dist_prev"], {"verified": 1})
        self.assertEqual(d["dist_cur"], {"verified": 1})


class F105_Integration(unittest.TestCase):
    def test_skill_rows_budget_and_dual_copy(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        self.assertIn("--baseline", en)
        zh_p = os.path.join(SK, "SKILL_ZH.md")
        if os.path.exists(zh_p):
            self.assertIn("--baseline", open(zh_p, encoding="utf-8").read())
        try:
            sys.path.insert(0, HERE)
            import skill_budget
        except ImportError:
            skill_budget = None
        if skill_budget is not None:
            self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])
        import hashlib
        from pathlib import Path
        for f in ("ch_verify.py", "ch_cli.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")

    def test_version_pin(self):
        self.assertEqual(vr.VERSION, "10.7.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
