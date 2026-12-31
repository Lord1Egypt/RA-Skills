#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v9.8.0 流式 JSONL 锁（F108）——--stream 逐行核验 + 尾行汇总 + 游标续跑。

锁面：文件输出逐行结果+stream_summary/畸形行降 unverified/非对象 invalid/
stdout 模式纯 JSONL（人话走 stderr）/cursor 续跑追加不重跑/done 幂等/
输入变更重置/strict 退出码；SKILL/预算/双副本/版本 pin。"""
import contextlib
import hashlib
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

_REFS = [
    {"title": "A Good Paper Title Here", "doi": "10.1000/abc", "source": "J",
     "year": 2023},
    {"title": "A Bare Title With No Identifier", "year": 2022},
    {"title": "Another Good Paper Title", "doi": "10.1000/xyz", "source": "J",
     "year": 2024},
]


def _write_jsonl(path, lines):
    with open(path, "w", encoding="utf-8") as f:
        for x in lines:
            f.write((x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)) + "\n")


def _read_jsonl(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                out.append(json.loads(line))
    return out


class F108_StreamFile(unittest.TestCase):
    def test_file_output_results_and_summary(self):
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "refs.jsonl")
            outp = os.path.join(d, "out.jsonl")
            _write_jsonl(inp, _REFS)
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                rc = vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                        "--offline", "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc, 0)
            rows = _read_jsonl(outp)
            self.assertEqual(len(rows), 4)
            self.assertTrue(all(r["type"] == "result" for r in rows[:3]))
            self.assertEqual([r["verdict"] for r in rows[:3]],
                             ["partial", "invalid", "partial"])
            self.assertEqual([r["index"] for r in rows[:3]], [1, 2, 3])
            self.assertIn("field_audit", rows[0])
            self.assertIn("format_audit", rows[0])
            self.assertIn("error_codes", rows[0])
            self.assertIn("evidence_trail", rows[0])
            sm = rows[-1]
            self.assertEqual(sm["type"], "stream_summary")
            self.assertEqual(sm["n_processed"], 3)
            self.assertEqual(sm["verdicts"], {"invalid": 1, "partial": 2})
            self.assertIn("[stream] 完成 3 条", err.getvalue())
            self.assertTrue(os.path.isfile(os.path.join(d, "out.summary.json")))
            self.assertTrue(os.path.isfile(outp + ".cursor"))
            cur = json.load(open(outp + ".cursor", encoding="utf-8"))
            self.assertTrue(cur["done"])
            self.assertEqual(cur["last_line"], 3)

    def test_malformed_and_non_object_lines_isolated(self):
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "refs.jsonl")
            outp = os.path.join(d, "out.jsonl")
            _write_jsonl(inp, ['{"title": "Broken JSON', "[1, 2]", _REFS[0]])
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                rc = vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                        "--offline", "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc, 0)
            rows = _read_jsonl(outp)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["verdict"], "unverified")
            self.assertIn("JSON 解析失败", rows[0]["note"])
            self.assertTrue(rows[0]["needs_human_check"])
            self.assertEqual(rows[1]["verdict"], "invalid")
            self.assertIn("条目不是对象", rows[1]["note"])
            self.assertEqual(rows[2]["verdict"], "partial")
            sm = rows[-1]
            self.assertEqual(sm["n_parse_errors"], 1)
            self.assertEqual(sm["n_processed"], 3)

    def test_stdout_mode_pure_jsonl(self):
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "refs.jsonl")
            _write_jsonl(inp, _REFS[:2])
            buf = io.StringIO()
            err = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
                rc = vr.main_with_args(["--stream", inp, "--offline",
                                        "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc, 0)
            lines = [l for l in buf.getvalue().splitlines() if l.strip()]
            self.assertEqual(len(lines), 3)
            parsed = [json.loads(l) for l in lines]
            self.assertEqual([p["type"] for p in parsed],
                             ["result", "result", "stream_summary"])
            self.assertIn("[stream]", err.getvalue())
            self.assertFalse(os.path.exists(os.path.join(d, "refs.jsonl.cursor")))

    def test_resume_cursor_append_and_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "refs.jsonl")
            outp = os.path.join(d, "out.jsonl")
            _write_jsonl(inp, _REFS)
            sig = hashlib.sha256(open(inp, "rb").read()).hexdigest()
            # 模拟前 2 行已处理（中断现场：输出 2 行、cursor last_line=2）
            with open(outp, "w", encoding="utf-8") as f:
                f.write(json.dumps({"type": "result", "index": 1, "verdict": "partial"}) + "\n")
                f.write(json.dumps({"type": "result", "index": 2, "verdict": "invalid"}) + "\n")
            with open(outp + ".cursor", "w", encoding="utf-8") as f:
                json.dump({"input": inp, "input_sha256": sig, "last_line": 2,
                           "done": False, "n_results": 2, "n_processed": 2,
                           "n_parse_errors": 0, "n_retracted": 0,
                           "verdicts": {"partial": 1, "invalid": 1},
                           "version": vr.VERSION, "profile": "general",
                           "offline": True, "timeout": 10.0}, f)
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                rc = vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                        "--offline", "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc, 0)
            self.assertIn("续跑", err.getvalue())
            rows = _read_jsonl(outp)
            self.assertEqual([r["index"] for r in rows if r["type"] == "result"],
                             [1, 2, 3])
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[-2]["verdict"], "partial")
            self.assertEqual(rows[-1]["type"], "stream_summary")
            self.assertEqual(rows[-1]["resumed_from"], 2)
            self.assertEqual(rows[-1]["n_processed"], 3)  # 累计口径
            self.assertEqual(rows[-1]["this_run_processed"], 1)
            self.assertEqual(rows[-1]["verdicts"],
                             {"invalid": 1, "partial": 2})
            # 完整游标 done → 幂等跳过，不再追加
            size = os.path.getsize(outp)
            err2 = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err2):
                rc2 = vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                         "--offline", "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc2, 0)
            self.assertIn("幂等跳过", err2.getvalue())
            self.assertEqual(os.path.getsize(outp), size)

    def test_input_changed_resets(self):
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "refs.jsonl")
            outp = os.path.join(d, "out.jsonl")
            _write_jsonl(inp, _REFS[:2])
            with open(outp, "w", encoding="utf-8") as f:
                f.write(json.dumps({"type": "result", "index": 1, "verdict": "partial"}) + "\n")
            with open(outp + ".cursor", "w", encoding="utf-8") as f:
                json.dump({"input": inp, "input_md5": "stale", "last_line": 1,
                           "done": True}, f)
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                rc = vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                        "--offline", "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc, 0)
            self.assertIn("重置", err.getvalue())
            rows = _read_jsonl(outp)
            self.assertEqual(len(rows), 3)
            self.assertEqual(rows[-1]["n_processed"], 2)

    def test_strict_exit_code_and_missing_input(self):
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "refs.jsonl")
            outp = os.path.join(d, "out.jsonl")
            _write_jsonl(inp, [_REFS[1]])  # invalid bare title
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                        "--strict", "--offline",
                                        "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc, 1)
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                rc2 = vr.main_with_args(["--stream", os.path.join(d, "nope.jsonl"),
                                         "--offline", "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc2, 2)
            self.assertIn("--stream 输入不存在", err.getvalue())


class F108_AuditFixes(unittest.TestCase):
    """v9.8.0 审计必修回归锁：公共初始化生效/语义封顶/续跑累计与完整校验/
    BOM 与坏编码隔离/统一 schema/输出路径错误 rc=2/--strict 撤稿/忽略旗标提示。"""

    def test_common_init_options_effective_in_stream(self):
        import unittest.mock as mk
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "refs.jsonl")
            outp = os.path.join(d, "o.jsonl")
            _write_jsonl(inp, [_REFS[0]])
            seen = {}

            def fake(ref, i, offline, timeout, medical=False):
                seen["mailto"] = vr._OPTS.get("mailto")
                seen["cn_mode"] = vr._OPTS.get("cn_mode")
                seen["timeout"] = timeout
                return {"index": i, "title": "T", "url": "", "doi": "",
                        "pmid": "", "arxiv": "", "source": "", "year": None,
                        "tier": "-", "semantic": "", "verdict": "verified",
                        "http_status": 200, "note": "",
                        "needs_human_check": False, "checks": {},
                        "semantic_audit": None}
            old_opts = dict(vr._OPTS)
            try:
                with mk.patch.object(vr, "verify_one", side_effect=fake):
                    with contextlib.redirect_stdout(io.StringIO()), \
                            contextlib.redirect_stderr(io.StringIO()):
                        rc = vr.main_with_args([
                            "--stream", inp, "--stream-out", outp, "--mailto",
                            "a@b.c", "--cn", "--timeout", "3", "--interval", "0",
                            "--out", os.path.join(d, "r.md")])
            finally:
                vr._OPTS.clear()
                vr._OPTS.update(old_opts)
            self.assertEqual(rc, 0)
            self.assertEqual(seen.get("mailto"), "a@b.c")
            self.assertTrue(seen.get("cn_mode"))
            self.assertEqual(seen.get("timeout"), 25.0)  # --cn 超时地板生效

    def test_semantic_cap_applied_in_stream(self):
        import unittest.mock as mk
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "refs.jsonl")
            outp = os.path.join(d, "o.jsonl")
            _write_jsonl(inp, [_REFS[0]])

            def fake(ref, i, offline, timeout, medical=False):
                return {"index": i, "title": "T", "url": "", "doi": "",
                        "pmid": "", "arxiv": "", "source": "", "year": None,
                        "tier": "-", "semantic": "", "verdict": "verified",
                        "http_status": 200, "note": "",
                        "needs_human_check": False, "checks": {},
                        "semantic_audit": {"support": "contradicted"}}
            with mk.patch.object(vr, "verify_one", side_effect=fake):
                with contextlib.redirect_stdout(io.StringIO()), \
                        contextlib.redirect_stderr(io.StringIO()):
                    rc = vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                            "--interval", "0",
                                            "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc, 0)
            rows = _read_jsonl(outp)
            self.assertEqual(rows[0]["verdict"], "partial")
            self.assertTrue(rows[0]["needs_human_check"])
            self.assertIn("语义层判定 contradicted", rows[0]["note"])

    def test_done_cursor_with_missing_or_truncated_output_resets(self):
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "refs.jsonl")
            outp = os.path.join(d, "o.jsonl")
            _write_jsonl(inp, _REFS)
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                        "--offline", "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc, 0)
            full = _read_jsonl(outp)
            self.assertEqual(len(full), 4)
            # 1) out 被删：done=True 但输出缺失 → 重置重跑，不得写空 summary
            os.remove(outp)
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                rc2 = vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                         "--offline", "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc2, 0)
            rows = _read_jsonl(outp)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[-1]["n_processed"], 3)
            self.assertIn("重置", err.getvalue())
            # 2) out 被截断（删一行 result）：done 校验不过 → 重置重跑
            lines = open(outp, encoding="utf-8").read().splitlines()
            open(outp, "w", encoding="utf-8").write("\n".join(lines[1:]) + "\n")
            err2 = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err2):
                rc3 = vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                         "--offline", "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc3, 0)
            rows3 = _read_jsonl(outp)
            self.assertEqual(len(rows3), 4)
            self.assertIn("重置", err2.getvalue())

    def test_bom_and_bad_encoding_and_no_trailing_newline(self):
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "refs.jsonl")
            outp = os.path.join(d, "o.jsonl")
            good = json.dumps({"title": "A Good Paper Title Here",
                               "doi": "10.1000/abc", "source": "J", "year": 2023})
            with open(inp, "wb") as f:
                f.write(b"\xef\xbb\xbf" + good.encode("utf-8") + b"\n")
                f.write(b'{"title": "bad \xff bytes"\n')
                f.write(good.encode("utf-8"))  # 末行无换行
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                        "--offline", "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc, 0)
            rows = _read_jsonl(outp)
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]["verdict"], "partial")  # BOM 首行不误判
            self.assertEqual(rows[1]["verdict"], "unverified")  # 坏编码行隔离
            self.assertEqual(rows[2]["verdict"], "partial")  # 末行无换行照常解析
            self.assertEqual(rows[-1]["n_parse_errors"], 1)

    def test_uniform_schema_and_exception_branch(self):
        import unittest.mock as mk
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "refs.jsonl")
            outp = os.path.join(d, "o.jsonl")
            _write_jsonl(inp, ['{"bad', "[1, 2]", "null", _REFS[0]])
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                        "--offline", "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc, 0)
            rows = _read_jsonl(outp)
            for row in rows[:-1]:
                for k in ("error_codes", "evidence_trail", "semantic_audit",
                          "checks", "verdict", "note", "index"):
                    self.assertIn(k, row, f"missing {k} in {row.get('verdict')}")
            # verify_one 抛异常 → unverified 且 schema 完整
            inp2 = os.path.join(d, "refs2.jsonl")
            outp2 = os.path.join(d, "o2.jsonl")
            _write_jsonl(inp2, [_REFS[0]])
            def boom(*a, **k):
                raise RuntimeError("boom")
            with mk.patch.object(vr, "verify_one", side_effect=boom):
                with contextlib.redirect_stdout(io.StringIO()), \
                        contextlib.redirect_stderr(io.StringIO()):
                    rc2 = vr.main_with_args(["--stream", inp2, "--stream-out", outp2,
                                             "--offline", "--interval", "0",
                                             "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc2, 0)
            r0 = _read_jsonl(outp2)[0]
            self.assertEqual(r0["verdict"], "unverified")
            self.assertTrue(r0["needs_human_check"])
            self.assertIn("error_codes", r0)
            self.assertIn("evidence_trail", r0)
            self.assertIsNone(r0["semantic_audit"])

    def test_output_path_error_rc2(self):
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "refs.jsonl")
            _write_jsonl(inp, [_REFS[0]])
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                rc = vr.main_with_args(["--stream", inp, "--stream-out", d,
                                        "--offline", "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc, 2)
            self.assertIn("无法打开", err.getvalue())

    def test_strict_retracted_and_ignored_flags_warning(self):
        import unittest.mock as mk
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "refs.jsonl")
            outp = os.path.join(d, "o.jsonl")
            _write_jsonl(inp, [_REFS[0]])
            def fake(ref, i, offline, timeout, medical=False):
                return {"index": i, "title": "T", "url": "", "doi": "",
                        "pmid": "", "arxiv": "", "source": "", "year": None,
                        "tier": "journal", "semantic": "", "verdict": "partial",
                        "http_status": 200, "note": "",
                        "needs_human_check": False,
                        "checks": {"retraction": {"retracted": True}},
                        "semantic_audit": None}
            with mk.patch.object(vr, "verify_one", side_effect=fake):
                with contextlib.redirect_stdout(io.StringIO()), \
                        contextlib.redirect_stderr(io.StringIO()):
                    rc = vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                            "--strict", "--interval", "0",
                                            "--refs", os.path.join(d, "x.json"),
                                            "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc, 1)
            err = io.StringIO()
            with mk.patch.object(vr, "verify_one", side_effect=fake):
                with contextlib.redirect_stdout(io.StringIO()), \
                        contextlib.redirect_stderr(err):
                    vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                       "--interval", "0",
                                       "--refs", os.path.join(d, "x.json"),
                                       "--out", os.path.join(d, "r.md")])
            self.assertIn("不适用", err.getvalue())
            self.assertIn("--refs", err.getvalue())

    def test_context_change_resets_cursor(self):
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "refs.jsonl")
            outp = os.path.join(d, "o.jsonl")
            _write_jsonl(inp, _REFS[:2])
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                   "--offline", "--out", os.path.join(d, "r.md")])
            cur = json.load(open(outp + ".cursor", encoding="utf-8"))
            self.assertIn("input_sha256", cur)
            cur["profile"] = "medical"
            cur["done"] = False
            json.dump(cur, open(outp + ".cursor", "w", encoding="utf-8"))
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                rc = vr.main_with_args(["--stream", inp, "--stream-out", outp,
                                        "--offline", "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc, 0)
            self.assertIn("参数", err.getvalue())
            rows = _read_jsonl(outp)
            self.assertEqual(rows[-1]["n_processed"], 2)
            self.assertEqual(rows[-1]["resumed_from"], 0)


class F108_Integration(unittest.TestCase):
    def test_stream_sig_and_cli_wired(self):
        src = open(os.path.join(SK, "scripts", "ch_cli.py"),
                   encoding="utf-8").read()
        self.assertIn("def _stream_run(args)", src)
        self.assertIn("def _stream_sig(path: str)", src)
        self.assertIn("if getattr(args, \"stream\", \"\"):", src)
        self.assertIn("stream_summary", src)
        self.assertIn("--stream-out", src)

    def test_skill_rows_budget_and_dual_copy(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        self.assertIn("--stream", en)
        zh_p = os.path.join(SK, "SKILL_ZH.md")
        if os.path.exists(zh_p):
            self.assertIn("--stream", open(zh_p, encoding="utf-8").read())
        try:
            sys.path.insert(0, HERE)
            import skill_budget
        except ImportError:
            skill_budget = None
        if skill_budget is not None:
            self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])
            if os.path.exists(zh_p):
                self.assertLessEqual(len(open(zh_p, encoding="utf-8").read().splitlines()),
                                     skill_budget.BUD["zh"])
        import hashlib
        from pathlib import Path
        for f in ("ch_verify.py", "ch_cli.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")

    def test_version_pin(self):
        self.assertEqual(vr.VERSION, "10.6.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
