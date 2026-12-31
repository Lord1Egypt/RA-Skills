#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v10.5.0 机器可读能力清单锁（F115 --describe / --describe-md）。"""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402


def _run(args):
    buf, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        rc = vr.main_with_args(args)
    return rc, buf.getvalue(), err.getvalue()


class F115_Manifest(unittest.TestCase):
    def test_manifest_json_contract(self):
        rc, so, se = _run(["--describe"])
        self.assertEqual(rc, 0, se)
        d = json.loads(so)
        self.assertEqual(d["schema"], "cite-holmes-capabilities/1")
        self.assertEqual(d["name"], "cite-holmes")
        self.assertEqual(d["version"], vr.VERSION)
        self.assertEqual(set(d["verdicts"]),
                         {"verified", "partial", "unreachable", "invalid",
                          "unverified"})
        for k in ("verified", "partial", "unreachable", "invalid", "unverified"):
            self.assertTrue(d["verdicts"][k].strip())
        self.assertEqual(set(d["exit_codes"]), {"0", "1", "2"})
        self.assertIn("--doctor", d["exit_codes"]["1"])
        self.assertIn("--corpus", d["exit_codes"]["1"])
        self.assertIn("structurally invalid", d["verdicts"]["invalid"])
        self.assertEqual(d["input_formats"],
                         ["json", "bibtex", "ris", "md", "txt", "html", "docx"])
        self.assertNotIn("bibtex-inline", d["input_formats"])
        flags = d["flags"]
        self.assertGreater(len(flags), 50)
        self.assertEqual([f["flag"] for f in flags],
                         sorted(f["flag"] for f in flags))
        by = {f["flag"]: f for f in flags}
        for k in ("--refs", "--dedupe-list", "--archive-db", "--archive-stats",
                  "--text-triage", "--bundle", "--verify-bundle", "--describe",
                  "--describe-md", "--strict", "--format", "--export"):
            self.assertIn(k, by)
        self.assertEqual(by["--strict"]["kind"], "flag")
        self.assertNotIn("type", by["--strict"])
        self.assertNotIn("nargs", by["--strict"])
        self.assertEqual(by["--refs"]["kind"], "value")
        self.assertEqual(by["--refs"]["type"], "str")
        self.assertEqual(by["--workers"]["type"], "int")
        self.assertEqual(by["--timeout"]["type"], "float")
        self.assertEqual(by["--format"]["kind"], "choice")
        self.assertEqual(by["--format"]["type"], "str")
        self.assertIn("md", by["--format"]["choices"])
        self.assertIn("html", by["--format"]["choices"])
        self.assertEqual(by["--format"]["default"], "md")
        self.assertEqual(by["--describe"]["dest"], "describe")
        for f in flags:
            self.assertTrue(f["options"] and all(o.startswith("-")
                                                 for o in f["options"]))
            self.assertTrue(f.get("dest"))
            self.assertIn(f["kind"], ("flag", "choice", "list", "value"))
            if f["kind"] == "flag":
                self.assertNotIn("nargs", f)
            else:
                self.assertIn("type", f)
            if "default" in f:
                self.assertIsInstance(f["default"], (str, int, float, bool))

    def test_flags_anti_drift_against_help(self):
        buf, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as cm:
                vr.main_with_args(["--help"])
        self.assertEqual(cm.exception.code, 0)
        help_text = buf.getvalue()
        caps = json.loads(_run(["--describe"])[1])
        manifest_opts = set()
        for f in caps["flags"]:
            manifest_opts.update(f["options"])
        self.assertNotIn("--help", manifest_opts)
        # 帮助里每个长旗标（行首选项列）都必须在清单里
        help_flags = set(re.findall(r"(?m)^\s+(?:-[A-Za-z0-9],\s+)?(--[a-z][a-z0-9-]+)",
                                    help_text))
        self.assertGreater(len(help_flags), 50)
        help_flags.discard("--help")
        missing = help_flags - manifest_opts
        self.assertFalse(missing, f"help 有而清单缺：{sorted(missing)}")
        # 清单里的每个长旗标也必须出现在帮助里
        for f in caps["flags"]:
            for o in f["options"]:
                if o.startswith("--"):
                    self.assertIn(o, help_text, o)

    def test_markdown_render_and_escape(self):
        caps = json.loads(_run(["--describe"])[1])
        md = vr._f115_render_md(caps)
        self.assertIn("# cite-holmes 功能清单", md)
        self.assertIn("## 五态判定", md)
        self.assertIn("## 退出码契约", md)
        self.assertIn("## 旗标", md)
        self.assertIn("| `--refs` |", md)
        self.assertIn("md, html", md)
        self.assertNotIn("\r", md)
        # 畸形输入/转义/截断不切坏实体
        m2 = vr._f115_render_md({"verdicts": {"verified": "<b>|x"},
                                 "flags": [None, {"flag": "a|b",
                                                  "help": "<script>|y\r\nz" +
                                                          "x" * 200}],
                                 "input_formats": 5})
        self.assertIn("&lt;b&gt;\|x", m2)
        self.assertIn("&lt;script&gt;", m2)
        self.assertNotIn("\r", m2)
        self.assertIn("## 旗标（1 项）", m2)
        self.assertNotIn("&amp;l", m2)
        self.assertIsInstance(vr._f115_render_md(None), str)
        self.assertIsInstance(vr._f115_render_md({"flags": "notalist",
                                                  "input_formats": [1, 2]}), str)
        mal = vr._f115_manifest([object(), None, {"bad": 1}])
        self.assertEqual(mal["flags"], [])
        self.assertEqual(mal["schema"], "cite-holmes-capabilities/1")


class F115_CLI(unittest.TestCase):
    def test_describe_out_file_and_md(self):
        with tempfile.TemporaryDirectory() as d:
            jp = os.path.join(d, "caps.json")
            rc, so, se = _run(["--describe", "--out", jp])
            self.assertEqual(rc, 0, se)
            self.assertIn("[describe] 能力清单", so)
            self.assertEqual(json.load(open(jp, encoding="utf-8"))["schema"],
                             "cite-holmes-capabilities/1")
            mp = os.path.join(d, "caps.md")
            rc, so, se = _run(["--describe-md", "--out", mp])
            self.assertEqual(rc, 0, se)
            self.assertIn("功能清单", open(mp, encoding="utf-8").read())
            rc, so, se = _run(["--describe-md"])
            self.assertEqual(rc, 0)
            self.assertTrue(so.startswith("# cite-holmes 功能清单"))
            rc, so, se = _run(["--describe", "--out", "-"])
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(so)["name"], "cite-holmes")

    def test_describe_conflicts_and_warnings(self):
        with tempfile.TemporaryDirectory() as d:
            rc, _, se = _run(["--describe", "--describe-md"])
            self.assertEqual(rc, 2)
            self.assertIn("互斥", se)
            db = os.path.join(d, "x.sqlite")
            rc, so, se = _run(["--describe", "--archive-db", db])
            self.assertEqual(rc, 0)
            self.assertIn("[archive] --describe 模式不读/不写证据库", se)
            self.assertFalse(os.path.exists(db))
            rc, so, se = _run(["--describe", "--archive-stats", db])
            self.assertEqual(rc, 0)
            self.assertIn("[archive]", se)
            rc, so, se = _run(["--describe", "--bundle"])
            self.assertEqual(rc, 0)
            self.assertIn("[bundle] --describe 模式不生成审计包", se)
            xo = os.path.join(d, "x.json")
            rc, so, se = _run(["--describe", "--json-out", xo])
            self.assertEqual(rc, 0)
            self.assertIn("--json-out 已忽略", se)
            self.assertFalse(os.path.exists(xo))
            # --out 是目录 → rc2
            rc, _, se = _run(["--describe", "--out", d])
            self.assertEqual(rc, 2)
            self.assertIn("目录", se)
            doc = os.path.join(d, "doc.md")
            open(doc, "w", encoding="utf-8").write("Hello plain text.\n")
            rp = os.path.join(d, "refs.json")
            json.dump([{"title": "Some Title", "doi": "10.1000/a"}],
                      open(rp, "w", encoding="utf-8"))
            for extra in (
                ["--verify-bundle", rp], ["--text-triage", doc],
                ["--stream", rp], ["--corpus", d], ["--plan", rp],
                ["--grill", rp], ["--next-round", rp], ["--doctor"],
            ):
                rc, _, se = _run(["--describe"] + extra)
                self.assertEqual(rc, 2, extra)
                self.assertIn("互斥", se, extra)
            rc, _, se = _run(["--describe-md", "--archive-db", db])
            self.assertEqual(rc, 0)
            self.assertIn("[archive] --describe-md 模式", se)
            for out_path, label in ((rp, "refs"), (doc, "document"),
                                    (db, "archive-db")):
                rc, _, se = _run(["--describe", "--refs", rp,
                                  "--check-document", doc,
                                  "--archive-db", db,
                                  "--archive-stats", db,
                                  "--out", out_path])
                self.assertEqual(rc, 2, (label, se))
                self.assertIn(label, se)
            self.assertEqual(json.load(open(rp, encoding="utf-8"))[0]["doi"],
                             "10.1000/a")
            self.assertEqual(open(doc, encoding="utf-8").read(),
                             "Hello plain text.\n")

    def test_skill_and_budget(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        zh = open(os.path.join(SK, "SKILL_ZH.md"), encoding="utf-8").read()
        self.assertIn("--describe", en)
        self.assertIn("--describe-md", en)
        self.assertIn("--describe", zh)
        self.assertIn("--describe-md", zh)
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
        for f in ("ch_cli.py", "ch_graph.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")

    def test_version_pin(self):
        self.assertEqual(vr.VERSION, "10.6.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
