#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v10.4.0 本地证据归档锁（F114 --archive-db / --archive-stats）。"""
import contextlib
import io
import json
import os
import sqlite3
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402


def _r(i, title="", doi="", pmid="", arxiv="", verdict="partial", error_codes=None,
       checks=None):
    return {"index": i, "title": title, "doi": doi, "pmid": pmid, "arxiv": arxiv,
            "verdict": verdict, "checks": checks or {},
            "error_codes": error_codes if error_codes is not None else []}


def _quiet(args):
    buf, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        rc = vr.main_with_args(args)
    return rc, buf.getvalue(), err.getvalue()


class F114_Keys(unittest.TestCase):
    def test_key_doi_pmid_arxiv_title_normalization(self):
        k = vr._f114_key
        self.assertEqual(k({"doi": "https://doi.org/10.1000/ABC."}), "doi:10.1000/abc")
        self.assertEqual(k({"doi": "doi:10.1000/abc;"}), "doi:10.1000/abc")
        self.assertEqual(k({"doi": "<10.1000/abc>"}), "doi:10.1000/abc")
        self.assertEqual(k({"pmid": "PMID: 12345"}), "pmid:12345")
        # 非纯数字 PMID 不当作身份键（不剥字母误合并）
        self.assertTrue(k({"pmid": "12a34", "title": "Fallback Title"}).startswith(
            "title:fallback title#"))
        # arXiv 版本号/URL/pdf 后缀归一为同一键
        self.assertEqual(k({"arxiv": "arXiv:2103.12345v2"}), "arxiv:2103.12345")
        self.assertEqual(k({"arxiv": "https://arxiv.org/pdf/2103.12345.pdf"}),
                         "arxiv:2103.12345")
        k1 = k({"title": "  A  Study: Of  Things! "})
        self.assertEqual(k1, k({"title": "A Study Of Things"}))
        self.assertTrue(k1.startswith("title:a study of things#"))
        self.assertEqual(k({}), "")
        self.assertEqual(k(None), "")
        self.assertEqual(k("x"), "")
        self.assertEqual(k({"doi": "10.1/A", "pmid": "9", "title": "T"}), "doi:10.1/a")

    def test_non_latin_long_title_distinct_keys(self):
        k = vr._f114_key
        # 韩文/日文/希腊文首字符不再被塌缩
        k_ko = k({"title": "당뇨병 치료"})
        self.assertTrue(k_ko.startswith("title:당뇨병 치료#"))
        self.assertNotEqual(k_ko, k({"title": "고혈압 치료"}))
        self.assertNotEqual(k({"title": "α-lipoprotein study"}),
                            k({"title": "lipoprotein study"}))
        # 超长同前缀题名不因 160 截断碰撞
        a = k({"title": "A" * 200 + " study"})
        b = k({"title": "A" * 200 + " trial"})
        self.assertNotEqual(a, b)
        self.assertTrue(a.startswith("title:" + "a" * 120 + "#"))


class F114_Archive(unittest.TestCase):
    def test_commit_append_and_stats(self):
        with tempfile.TemporaryDirectory() as d:
            db = os.path.join(d, "ev", "archive.sqlite")
            r1 = [
                _r(1, "Paper One", doi="10.1000/a", verdict="unverified",
                   error_codes=["timeout"]),
                _r(2, "Paper Two", pmid="42", verdict="partial",
                   error_codes=["no_locator"]),
            ]
            r2 = [
                _r(1, "Paper One", doi="10.1000/a", verdict="verified",
                   error_codes=["no_locator"]),
                _r(2, "Paper Two", pmid="42", verdict="partial",
                   error_codes=["no_locator"],
                   checks={"retraction": {"retracted": "true"}}),
                _r(3, "Paper Three", arxiv="2103.1v2", verdict="invalid",
                   checks={"openalex_cross": {"is_retracted": True}}),
            ]
            a = vr.archive_commit(db, r1, {"score": 30, "grade": "D"},
                                  version="10.4.0", profile="general", offline=True)
            b = vr.archive_commit(db, r2, {"score": 55, "grade": "C"},
                                  version="10.4.0", profile="general", offline=False)
            self.assertTrue(a["ok"] and b["ok"])
            self.assertEqual(b["run_id"], a["run_id"] + 1)
            st = vr.archive_stats(db)
            self.assertEqual(st["n_runs"], 2)
            self.assertEqual(st["n_results"], 5)
            self.assertEqual(st["distinct_refs"], 3)
            self.assertEqual(st["verdict_latest"],
                             {"invalid": 1, "partial": 1, "verified": 1})
            self.assertEqual(st["n_flips"], 1)
            self.assertEqual(st["verdict_flips"][0]["key"], "doi:10.1000/a")
            self.assertEqual([h["verdict"] for h in st["verdict_flips"][0]["history"]],
                             ["unverified", "verified"])
            self.assertEqual(st["n_retracted_refs"], 2)
            self.assertEqual(st["error_codes_top"][0], {"code": "no_locator", "count": 2})
            self.assertEqual(st["latest_run"]["grade"], "C")
            self.assertEqual(st["latest_run"]["version"], "10.4.0")
            self.assertEqual(st["latest_run"]["offline"], 0)
            self.assertEqual(st["n_skipped_total"], 0)

    def test_same_verdict_is_not_flip_and_empty_run(self):
        with tempfile.TemporaryDirectory() as d:
            db = os.path.join(d, "a.sqlite")
            vr.archive_commit(db, [_r(1, "X", doi="10.1/x", verdict="partial")])
            vr.archive_commit(db, [_r(1, "X", doi="10.1/x", verdict="partial")])
            st = vr.archive_stats(db)
            self.assertEqual(st["n_flips"], 0)
            self.assertEqual(st["verdict_latest"], {"partial": 1})
            vr.archive_commit(db, [])
            st2 = vr.archive_stats(db)
            self.assertEqual(st2["n_runs"], 3)
            self.assertEqual(st2["latest_run"]["n"], 0)

    def test_no_identity_entries_skipped_and_counted(self):
        with tempfile.TemporaryDirectory() as d:
            db = os.path.join(d, "a.sqlite")
            a = vr.archive_commit(db, [
                {"index": 1, "verdict": "unverified"},
                {"index": 2, "doi": "10.1000/ok", "verdict": "partial"},
                {"index": 3, "title": "  ", "verdict": "unverified"},
            ])
            self.assertEqual(a["n_results"], 1)
            self.assertEqual(a["n_skipped"], 2)
            # 无身份键条目不跨轮按 idx 伪配对：两轮不同判定不产生翻转/唯一文献
            vr.archive_commit(db, [{"index": 1, "verdict": "verified"},
                                   {"index": 4, "title": "Another Paper",
                                    "verdict": "partial"}])
            st = vr.archive_stats(db)
            self.assertEqual(st["distinct_refs"], 2)
            self.assertEqual(st["n_flips"], 0)
            self.assertEqual(st["n_skipped_total"], 3)
            self.assertEqual(st["n_results"], 2)
            self.assertEqual(st["latest_run"]["n_skipped"], 1)

    def test_stats_missing_corrupt_foreign_wrong_schema(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                vr.archive_stats(os.path.join(d, "nope.sqlite"))
            with self.assertRaises(ValueError):
                vr.archive_stats("")
            bad = os.path.join(d, "bad.sqlite")
            open(bad, "wb").write(b"not a sqlite database at all" * 100)
            with self.assertRaises(ValueError):
                vr.archive_stats(bad)
            # 外来表库 → stats 与 commit 都拒绝
            foreign = os.path.join(d, "foreign.sqlite")
            con = sqlite3.connect(foreign)
            con.execute("CREATE TABLE x(a)")
            con.commit()
            con.close()
            with self.assertRaises(ValueError):
                vr.archive_stats(foreign)
            with self.assertRaises(ValueError):
                vr.archive_commit(foreign, [_r(1, "Y", doi="10.1/y")])
            con = sqlite3.connect(foreign)
            tabs = {r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            con.close()
            self.assertEqual(tabs, {"x"})  # 失败零 DDL 副作用
            # 有同名表但无 meta → 拒绝
            nometa = os.path.join(d, "nometa.sqlite")
            con = sqlite3.connect(nometa)
            con.execute("CREATE TABLE runs(run_id INTEGER)")
            con.execute("CREATE TABLE results(run_id INTEGER)")
            con.commit()
            con.close()
            with self.assertRaises(ValueError):
                vr.archive_commit(nometa, [_r(1, "Y", doi="10.1/y")])
            with self.assertRaises(ValueError):
                vr.archive_stats(nometa)
            # 缺列 → 拒绝
            misscol = os.path.join(d, "misscol.sqlite")
            con = sqlite3.connect(misscol)
            con.execute("CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT)")
            con.execute("INSERT INTO meta VALUES('schema_version','1')")
            con.execute("CREATE TABLE runs(run_id INTEGER)")
            con.execute("CREATE TABLE results(run_id INTEGER)")
            con.commit()
            con.close()
            with self.assertRaises(ValueError):
                vr.archive_commit(misscol, [_r(1, "Y", doi="10.1/y")])
            with self.assertRaises(ValueError):
                vr.archive_stats(misscol)
            # 版本不符且零副作用：合法库改 schema_version=99 后再提交/统计
            ver = os.path.join(d, "ver.sqlite")
            vr.archive_commit(ver, [_r(1, "Y", doi="10.1/y")])
            con = sqlite3.connect(ver)
            con.execute("UPDATE meta SET v='99' WHERE k='schema_version'")
            con.commit()
            con.close()
            with self.assertRaises(ValueError):
                vr.archive_stats(ver)
            with self.assertRaises(ValueError):
                vr.archive_commit(ver, [_r(2, "Z", doi="10.1/z")])
            con = sqlite3.connect(ver)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM runs").fetchone()[0], 1)
            con.close()
            # 全新库：meta 表先存在（外来）→ 拒绝且不新增 runs/results
            fresh = os.path.join(d, "fresh.sqlite")
            con = sqlite3.connect(fresh)
            con.execute("CREATE TABLE meta(k TEXT, v TEXT)")
            con.commit()
            con.close()
            with self.assertRaises(ValueError):
                vr.archive_commit(fresh, [_r(1, "Y", doi="10.1/y")])
            con = sqlite3.connect(fresh)
            tabs = {r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            con.close()
            self.assertEqual(tabs, {"meta"})

    def test_stats_readonly_and_render_escape(self):
        with tempfile.TemporaryDirectory() as d:
            db = os.path.join(d, "a.sqlite")
            vr.archive_commit(db, [
                _r(1, "A <script> | pipe", doi="10.1/a", verdict="unverified",
                   error_codes=["x|y"],
                   checks={"retraction": {"retracted": True}}),
                _r(2, "Retracted <Paper>", doi="10.1/b", verdict="verified",
                   checks={"retraction": {"retracted": True}}),
            ])
            before = open(db, "rb").read()
            mt = os.stat(db).st_mtime_ns
            st = vr.archive_stats(db)
            self.assertEqual(open(db, "rb").read(), before)
            self.assertEqual(os.stat(db).st_mtime_ns, mt)
            md = vr.render_archive_md(st)
            self.assertIn("# 本地证据归档统计（F114）", md)
            self.assertIn("&lt;script&gt;", md)
            self.assertIn("\\|", md)
            self.assertNotIn("<script>", md)
            # 注入字段（run_id/score/grade/count/verdict key）全部转义
            evil = vr.render_archive_md({
                "db": "<i>", "n_runs": "<b>1</b>", "n_results": "<u>2</u>",
                "distinct_refs": "3", "n_flips": "<b>4</b>",
                "n_retracted_refs": "<i>5</i>", "latest_run": {
                    "run_id": "<b>x</b>", "created": "<i>c</i>",
                    "version": "<u>v</u>", "score": "<script>alert(1)</script>",
                    "grade": "<b>A</b>"},
                "verdict_latest": {"<b>k</b>": "<i>v</i>"},
                "verdict_flips": [{"title": "<b>t</b>", "history": [
                    {"verdict": "<i>v</i>", "run_id": "<b>1</b>"}]}],
                "retracted_refs": [{"title": "<b>t</b>", "key": "<i>k</i>"}],
                "error_codes_top": [{"code": "<b>e</b>", "count": "<i>9</i>"}],
            })
            for raw in ("<script>", "<b>", "<i>", "<u>"):
                self.assertNotIn(raw, evil)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", evil)
            gr = vr.render_archive_md(None)
            self.assertIn("F114", gr)
            gm = vr.render_archive_md({"verdict_flips": [1, {"history": [None]}],
                                       "retracted_refs": [None],
                                       "error_codes_top": [None]})
            self.assertIsInstance(gm, str)


class F114_CLI(unittest.TestCase):
    def test_cli_archive_db_then_stats(self):
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "refs.json")
            json.dump([{"title": "Paper One Long Title", "doi": "10.1000/a"},
                       {"title": "Paper Two Long Title", "doi": "10.1000/b"}],
                      open(rp, "w", encoding="utf-8"))
            db = os.path.join(d, "ev.sqlite")
            out, jp = os.path.join(d, "r.md"), os.path.join(d, "r.json")
            rc, so, se = _quiet(["--refs", rp, "--offline", "--archive-db", db,
                                 "--out", out, "--json-out", jp])
            self.assertEqual(rc, 0, se)
            self.assertIn("[archive] 已入库 run #1（2 条）", so)
            self.assertTrue(os.path.isfile(db))
            self.assertTrue(os.path.isfile(out))
            rc2, so2, _ = _quiet(["--refs", rp, "--offline", "--archive-db", db,
                                  "--out", out])
            self.assertEqual(rc2, 0)
            self.assertIn("run #2", so2)
            before = open(db, "rb").read()
            sop = os.path.join(d, "stats.md")
            sjp = os.path.join(d, "stats.json")
            rc3, so3, se3 = _quiet(["--archive-stats", db, "--out", sop,
                                    "--json-out", sjp])
            self.assertEqual(rc3, 0, se3)
            self.assertEqual(open(db, "rb").read(), before)
            self.assertIn("[archive] 运行 2 次 / 记录 4 条 / 唯一文献 2 篇", so3)
            self.assertIn("F114", open(sop, encoding="utf-8").read())
            j = json.load(open(sjp, encoding="utf-8"))
            self.assertEqual(j["version"], vr.VERSION)
            self.assertEqual(j["archive_stats"]["n_runs"], 2)

    def test_cli_collision_guards_all_outputs(self):
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "refs.json")
            json.dump([{"title": "Paper One Long Title", "doi": "10.1000/a"}],
                      open(rp, "w", encoding="utf-8"))
            out = os.path.join(d, "r.md")
            jp = os.path.join(d, "r.json")
            # 输入与各产物路径（含默认 <out stem>.json 与 sidecar/导出/审计包）
            cases = [
                (["--archive-db", rp, "--out", out], "refs"),
                (["--archive-db", out, "--out", out], "out"),
                (["--archive-db", jp, "--out", out], "json-out"),  # 默认 JSON 路径!
                (["--archive-db", jp, "--out", out, "--json-out", jp], "json-out"),
                (["--archive-db", os.path.join(d, "r.bundle.zip"), "--bundle",
                  "--out", out], "bundle"),
                (["--archive-db", os.path.join(d, "r.bib"), "--export", "bibtex",
                  "--out", out], "export-bibtex"),
                (["--archive-db", os.path.join(d, "r.DEDUPE.md"),
                  "--dedupe-list", "--out", out], "dedupe-list"),
                (["--archive-db", os.path.join(d, "r.FORMAT.md"),
                  "--format-audit", "--out", out], "format-audit"),
                (["--archive-db", os.path.join(d, "r.audit.md"),
                  "--audit-mode", "--out", out], "audit-mode"),
            ]
            for extra, label in cases:
                rc, _, se = _quiet(["--refs", rp, "--offline", "--out", out] + extra)
                self.assertEqual(rc, 2, (label, se))
                self.assertIn(label, se)
            # graph-out / trace / baseline 输入 / check-paper 文档
            g = os.path.join(d, "g.sqlite")
            rc, _, se = _quiet(["--refs", rp, "--offline", "--graph-out", g,
                                "--out", os.path.join(d, "g.md"), "--archive-db", g])
            self.assertEqual(rc, 2)
            self.assertIn("graph-out", se)
            rc, _, se = _quiet(["--refs", rp, "--offline", "--out", out,
                                "--graph-out", os.path.join(d, "g2.sqlite"),
                                "--archive-db", out])
            self.assertEqual(rc, 2)
            self.assertIn("out", se)
            t = os.path.join(d, "t.log")
            rc, _, se = _quiet(["--refs", rp, "--offline", "--trace", t,
                                "--archive-db", t, "--out", out])
            self.assertEqual(rc, 2)
            self.assertIn("trace", se)
            b = os.path.join(d, "b.json")
            json.dump({"version": vr.VERSION, "results": []}, open(b, "w"))
            rc, _, se = _quiet(["--refs", rp, "--offline", "--baseline", b,
                                "--archive-db", b, "--out", out])
            self.assertEqual(rc, 2)
            self.assertIn("baseline", se)
            doc = os.path.join(d, "doc.md")
            open(doc, "w", encoding="utf-8").write("Hello\n")
            rc, _, se = _quiet(["--check-paper", doc, "--offline",
                                "--archive-db", doc, "--out", out])
            self.assertEqual(rc, 2)
            self.assertIn("document", se)
            self.assertEqual(open(doc, encoding="utf-8").read(), "Hello\n")
            # 目录路径
            sub = os.path.join(d, "adir")
            os.makedirs(sub)
            rc, _, _ = _quiet(["--refs", rp, "--offline", "--archive-db", sub,
                               "--out", out])
            self.assertEqual(rc, 2)

    def test_cli_stats_conflicts_and_ignore_warnings(self):
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "refs.json")
            json.dump([{"title": "Paper One Long Title", "doi": "10.1000/a"}],
                      open(rp, "w", encoding="utf-8"))
            db = os.path.join(d, "ev.sqlite")
            out = os.path.join(d, "r.md")
            jp = os.path.join(d, "r.json")
            rc, _, _ = _quiet(["--refs", rp, "--offline", "--archive-db", db,
                               "--out", out, "--json-out", jp])
            self.assertEqual(rc, 0)
            rc, _, se = _quiet(["--refs", rp, "--offline", "--archive-db", db,
                                "--archive-stats", db, "--out", out])
            self.assertEqual(rc, 2)
            self.assertIn("互斥", se)
            for args in (
                ["--archive-stats", db, "--out", db],
                ["--archive-stats", db, "--out", out, "--json-out", db],
                ["--archive-stats", db, "--out", out, "--json-out", out],
            ):
                rc, _, _ = _quiet(args)
                self.assertEqual(rc, 2, args)
            rc, _, _ = _quiet(["--archive-stats", os.path.join(d, "none.sqlite"),
                               "--out", out])
            self.assertEqual(rc, 2)
            bad = os.path.join(d, "bad.sqlite")
            open(bad, "wb").write(b"junk" * 50)
            rc, _, se = _quiet(["--archive-stats", bad, "--out", out])
            self.assertEqual(rc, 2)
            rc, _, se = _quiet(["--refs", rp, "--offline", "--archive-db", bad,
                                "--out", out])
            self.assertEqual(rc, 2)
            self.assertIn("证据库写入失败", se)
            self.assertNotIn("证据库写入失败：证据库写入失败", se)
            # 早退模式：--doctor / --next-round / --grill 给出忽略提示而非报错
            dbx = os.path.join(d, "never.sqlite")
            rc, _, se = _quiet(["--doctor", "--offline", "--archive-db", dbx])
            self.assertIn("[archive] --doctor 模式不读/不写证据库", se)
            self.assertFalse(os.path.exists(dbx))
            rc, _, se = _quiet(["--next-round", jp, "--archive-db", dbx])
            self.assertEqual(rc, 0)
            self.assertIn("[archive] --next-round 模式不读/不写证据库", se)
            self.assertFalse(os.path.exists(dbx))
            gr_out = os.path.join(d, "gr.md")
            rc, _, se = _quiet(["--grill", jp, "--out", gr_out,
                                "--archive-db", dbx])
            self.assertEqual(rc, 0)
            self.assertIn("[archive] --grill 模式不读/不写证据库", se)
            self.assertFalse(os.path.exists(dbx))
            # text-triage / verify-bundle 也提示忽略
            tp = os.path.join(d, "doc.md")
            open(tp, "w", encoding="utf-8").write("This is a plain test document.")
            rc, _, se = _quiet(["--text-triage", tp, "--out",
                                os.path.join(d, "t.md"), "--archive-db", dbx])
            self.assertEqual(rc, 0)
            self.assertIn("[archive] --text-triage 模式不读/不写证据库", se)
            self.assertFalse(os.path.exists(dbx))
            rc, _, se = _quiet(["--verify-bundle", tp, "--archive-db", dbx])
            self.assertEqual(rc, 2)
            self.assertIn("[archive]", se)

    def test_bundle_excludes_db_and_default_off(self):
        import zipfile
        with tempfile.TemporaryDirectory() as d:
            rp = os.path.join(d, "refs.json")
            json.dump([{"title": "Paper One Long Title", "doi": "10.1000/a"}],
                      open(rp, "w", encoding="utf-8"))
            out = os.path.join(d, "r.md")
            rc, so, _ = _quiet(["--refs", rp, "--offline", "--out", out])
            self.assertEqual(rc, 0)
            self.assertNotIn("[archive]", so)
            self.assertEqual([f for f in os.listdir(d) if f.endswith(".sqlite")], [])
            db = os.path.join(d, "ev.sqlite")
            rc, so, _ = _quiet(["--refs", rp, "--offline", "--archive-db", db,
                                "--bundle", "--out", out])
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.isfile(db))
            with zipfile.ZipFile(os.path.join(d, "r.bundle.zip")) as zf:
                names = zf.namelist()
            self.assertNotIn("ev.sqlite", names)
            self.assertNotIn("ev.sqlite.bundle.zip", names)

    def test_archive_stats_skill_budget_and_version(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        zh = open(os.path.join(SK, "SKILL_ZH.md"), encoding="utf-8").read()
        self.assertIn("--archive-db", en)
        self.assertIn("--archive-stats", en)
        self.assertIn("--archive-db", zh)
        self.assertIn("--archive-stats", zh)
        self.assertIn("互斥", zh)
        try:
            sys.path.insert(0, HERE)
            import skill_budget
        except ImportError:
            skill_budget = None
        if skill_budget is not None:
            self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])
            self.assertLessEqual(len(zh.splitlines()), skill_budget.BUD["zh"])
        import hashlib
        from pathlib import Path
        for f in ("ch_graph.py", "ch_cli.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")
        self.assertEqual(vr.VERSION, "10.6.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
