#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v10.7.0 LaTeX 项目引用审计锁（F117 --check-tex / --tex-bib）。"""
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

TEX = r"""\documentclass{article}
% \cite{comment-out}
\begin{document}
\cite{a, b} \citep[see][p. 2]{c} \citet*{a} \parencite{d} \textcite{e}
\autocite{f} \citeauthor{g} \cite{z} 100\% \cite{b}
\cites{a}{b}
\nocite{h}
\bibitem{i} I. Author. 2020.
% \cite{hidden}
\bibliography{refs}
\end{document}
"""
BIB = r"""@article{a, title={Paper A}, author={Smith, A}, year={2020},
  journal={J1}, doi={10.1000/a}}
@article{b, title={Paper B}, author={Jones, B}, year={2021}, journal={J2}}
@article{c, title={Paper C}, year={2022}}
@article{d, title={Paper D}, year={2022}}
@article{e, title={Paper E}, year={2022}}
@article{f, title={Paper F}, year={2022}}
@article{g, title={Paper G}, year={2022}}
@article{h, title={Paper H}, year={2022}}
@article{unc, title={Uncited Paper}, year={2022}}
@string{foo = "bar"}
@comment{ignored}
"""


def _quiet(args):
    buf, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
        rc = vr.main_with_args(args)
    return rc, buf.getvalue(), err.getvalue()


class F117_File(unittest.TestCase):
    def test_parse_bibtex_with_keys_and_compat(self):
        out = vr.parse_bibtex_with_keys(BIB)
        keys = [e["key"] for e in out]
        self.assertIn("a", keys)
        self.assertIn("unc", keys)
        self.assertNotIn("foo", keys)
        a = next(e for e in out if e["key"] == "a")
        self.assertEqual(a["ref"]["title"], "Paper A")
        self.assertEqual(a["ref"]["doi"], "10.1000/a")
        plain = vr.parse_bibtex(BIB)
        self.assertEqual(len(plain), len(out))
        self.assertIsInstance(plain[0], dict)
        self.assertNotIn("key", plain[0])
        self.assertEqual(vr.parse_bibtex_with_keys(""), [])
        self.assertEqual(vr.parse_bibtex_with_keys("garbage @@@"), [])

    def test_audit_core(self):
        with tempfile.TemporaryDirectory() as d:
            tp = os.path.join(d, "main.tex")
            bp = os.path.join(d, "refs.bib")
            open(tp, "w", encoding="utf-8").write(TEX)
            open(bp, "w", encoding="utf-8").write(BIB)
            a = vr.latex_citation_audit(tp)
            self.assertEqual(a["tex"], "main.tex")
            # 引用：a2 b2 c1 d1 e1 f1 g1 h1 z1（注释/Hidden 不计）
            counts = {x["key"]: x["count"] for x in a["cited_keys"]}
            self.assertEqual(counts, {"a": 3, "b": 3, "c": 1, "d": 1, "e": 1,
                                      "f": 1, "g": 1, "h": 1, "z": 1})
            self.assertNotIn("comment-out", counts)
            self.assertNotIn("hidden", counts)
            self.assertEqual(a["n_citations"], sum(counts.values()))
            self.assertEqual(a["n_cited_unique"], 9)
            self.assertEqual([m["key"] for m in a["missing_entries"]], ["z"])
            self.assertEqual(a["missing_entries"][0]["count"], 1)
            # 定义：bib a..h,unc + bibitem i（h 被 nocite 引用；unc/i 未引用）
            self.assertIn("i", [u["key"] for u in a["uncited_entries"]])
            self.assertIn("unc", [u["key"] for u in a["uncited_entries"]])
            self.assertNotIn("h", [u["key"] for u in a["uncited_entries"]])
            self.assertEqual(a["bibitem_count"], 1)
            self.assertEqual(a["bib_sources"], ["refs.bib"])
            self.assertEqual(a["missing_bib_files"], [])
            self.assertEqual(a["duplicate_keys"], [])
            self.assertFalse(a["wildcard_nocite"])
            # 显式 bib 列表（字符串/列表）去重
            a2 = vr.latex_citation_audit(tp, bib_paths=bp)
            self.assertEqual(a2["n_defined_unique"], a["n_defined_unique"])
            a3 = vr.latex_citation_audit(tp, bib_paths=bp + "," + bp)
            self.assertEqual(a3["n_defined_unique"], a["n_defined_unique"])
            with self.assertRaises(ValueError):
                vr.latex_citation_audit(tp, bib_paths=[os.path.join(d, "no.bib")])
            with self.assertRaises(ValueError):
                vr.latex_citation_audit(os.path.join(d, "no.tex"))
            with self.assertRaises(ValueError):
                vr.latex_citation_audit("")

    def test_wildcard_nocite_and_multicite(self):
        with tempfile.TemporaryDirectory() as d:
            tp = os.path.join(d, "w.tex")
            bp = os.path.join(d, "w.bib")
            open(tp, "w", encoding="utf-8").write(
                "\\cites{a}{b} \\parencites[c][d]{c}\n\\nocite{*}\n")
            open(bp, "w", encoding="utf-8").write(
                "@article{a,title={A}}\n@article{b,title={B}}\n"
                "@article{c,title={C}}\n")
            a = vr.latex_citation_audit(tp)
            self.assertTrue(a["wildcard_nocite"])
            self.assertEqual(a["n_uncited"], 0)
            self.assertEqual({x["key"] for x in a["cited_keys"]},
                             {"a", "b", "c"})
            self.assertEqual(a["cited_keys"][2]["count"], 1)  # c 来自 parencites

    def test_missing_bib_and_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            tp = os.path.join(d, "d.tex")
            open(tp, "w", encoding="utf-8").write(
                "\\cite{a} \\cite{dup} \\bibitem{dup} x\n"
                "\\bibliography{missing,m}\n\\addbibresource{m.bib}\n")
            open(os.path.join(d, "m.bib"), "w", encoding="utf-8").write(
                "@article{a,title={A}}\n@article{a,title={A2}}\n"
                "@article{dup,title={D}}\n@article{un,title={U}}\n")
            a = vr.latex_citation_audit(tp)
            self.assertIn("missing.bib", a["missing_bib_files"])
            self.assertEqual(a["bib_sources"], ["m.bib"])
            self.assertEqual(a["duplicate_keys"], ["a", "dup"])
            self.assertEqual(a["missing_entries"], [])
            self.assertEqual([u["key"] for u in a["uncited_entries"]], ["un"])
            self.assertEqual(a["n_defined_unique"], 3)

    def test_render_and_malformed(self):
        with tempfile.TemporaryDirectory() as d:
            tp = os.path.join(d, "r.tex")
            open(tp, "w", encoding="utf-8").write("\\cite{<x>|y}\n")
            a = vr.latex_citation_audit(tp)
            md = vr.render_latex_audit_md(a)
            self.assertIn("# LaTeX 引用审计（F117）", md)
            self.assertIn("&lt;x&gt;\\|y", md)
            self.assertNotIn("<x>", md)
            e = vr.render_latex_audit_md({"n_missing": 0, "n_uncited": 0})
            self.assertIn("（无）", e)
            self.assertIsInstance(vr.render_latex_audit_md(None), str)
            self.assertIsInstance(vr.render_latex_audit_md({
                "missing_entries": [None], "uncited_entries": [None],
                "duplicate_keys": [1], "wildcard_nocite": True}), str)


class F117_CLI(unittest.TestCase):
    def test_cli_default_out_json_strict(self):
        with tempfile.TemporaryDirectory() as d:
            tp = os.path.join(d, "proj.tex")
            bp = os.path.join(d, "refs.bib")
            open(tp, "w", encoding="utf-8").write(
                "\\cite{a} \\cite{miss}\n\\bibliography{refs}\n")
            open(bp, "w", encoding="utf-8").write("@article{a,title={A}}\n")
            out_def = os.path.join(d, "proj_TEX.md")
            rc, so, se = _quiet(["--check-tex", tp])
            self.assertEqual(rc, 0, se)
            self.assertTrue(os.path.isfile(out_def))
            self.assertIn("[tex] 引用 2 处 / 2 键", so)
            self.assertIn("缺失 1", so)
            self.assertIn("F117", open(out_def, encoding="utf-8").read())
            # strict + 缺失 → rc1
            out, jp = os.path.join(d, "o.md"), os.path.join(d, "o.json")
            rc, so, se = _quiet(["--check-tex", tp, "--strict", "--out", out,
                                 "--json-out", jp])
            self.assertEqual(rc, 1)
            j = json.load(open(jp, encoding="utf-8"))
            self.assertEqual(j["version"], vr.VERSION)
            self.assertEqual(j["latex_audit"]["n_missing"], 1)
            # 全定义 → strict rc0
            tp2 = os.path.join(d, "ok.tex")
            open(tp2, "w", encoding="utf-8").write(
                "\\cite{a}\n\\bibliography{refs}\n")
            rc, so, se = _quiet(["--check-tex", tp2, "--strict", "--out", out])
            self.assertEqual(rc, 0, se)

    def test_cli_guards_and_warnings(self):
        with tempfile.TemporaryDirectory() as d:
            tp = os.path.join(d, "x.tex")
            bp = os.path.join(d, "x.bib")
            open(tp, "w", encoding="utf-8").write("\\cite{a}\n")
            open(bp, "w", encoding="utf-8").write("@article{a,title={A}}\n")
            out, jp = os.path.join(d, "o.md"), os.path.join(d, "o.json")
            for args, label in (
                (["--check-tex", tp, "--out", tp], "tex"),
                (["--check-tex", tp, "--out", bp, "--tex-bib", bp], "bib"),
                (["--check-tex", tp, "--tex-bib", bp, "--out", out,
                  "--json-out", bp], "bib"),
                (["--check-tex", tp, "--out", out, "--json-out", out], "报告"),
                (["--check-tex", tp, "--out", out, "--json-out", tp], "tex"),
            ):
                rc, _, se = _quiet(args)
                self.assertEqual(rc, 2, (label, se))
            rc, _, se = _quiet(["--check-tex", os.path.join(d, "no.tex")])
            self.assertEqual(rc, 2)
            rc, _, se = _quiet(["--check-tex", tp, "--tex-bib",
                                os.path.join(d, "no.bib"), "--out", out])
            self.assertEqual(rc, 2)
            self.assertIn("bib", se)
            rc, _, se = _quiet(["--check-tex", tp, "--out", d])
            self.assertEqual(rc, 2)
            # 孤儿 --tex-bib 提示
            rc, _, se = _quiet(["--tex-bib", bp])
            self.assertIn("--tex-bib 未配 --check-tex", se)
            # archive/bundle 忽略提示
            db = os.path.join(d, "ev.sqlite")
            rc, so, se = _quiet(["--check-tex", tp, "--tex-bib", bp,
                                 "--archive-db", db, "--bundle", "--out", out])
            self.assertEqual(rc, 0)
            self.assertIn("[archive] --check-tex 模式不读/不写证据库", se)
            self.assertIn("[bundle] --check-tex 模式不生成审计包", se)
            self.assertFalse(os.path.exists(db))

    def test_skill_and_budget(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        zh = open(os.path.join(SK, "SKILL_ZH.md"), encoding="utf-8").read()
        self.assertIn("--check-tex", en)
        self.assertIn("--tex-bib", zh)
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
        for f in ("ch_text.py", "ch_cli.py", "ch_graph.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")
        self.assertEqual(vr.VERSION, "10.7.0")



class F117_AuditFixes(unittest.TestCase):
    def test_declared_bib_output_guard_and_hardlink(self):
        with tempfile.TemporaryDirectory() as d:
            tp = os.path.join(d, "main.tex")
            bp = os.path.join(d, "refs.bib")
            open(tp, "w", encoding="utf-8").write(
                "\\cite{a}\n\\bibliography{refs}\n")
            open(bp, "w", encoding="utf-8").write("@article{a,title={A}}\n")
            for extra in (["--out", bp], ["--json-out", bp],
                          ["--out", os.path.join(d, "o.md"), "--json-out", bp]):
                rc, _, se = _quiet(["--check-tex", tp] + extra)
                self.assertEqual(rc, 2, (extra, se))
            self.assertEqual(open(bp, encoding="utf-8").read(),
                             "@article{a,title={A}}\n")
            hd = os.path.join(d, "hard.tex")
            os.link(tp, hd)
            rc, _, se = _quiet(["--check-tex", tp, "--out", hd])
            self.assertEqual(rc, 2)
            self.assertIn("tex", se)
            self.assertEqual(open(tp, encoding="utf-8").read(),
                             "\\cite{a}\n\\bibliography{refs}\n")

    def test_citestyle_not_citation_and_nocitex(self):
        with tempfile.TemporaryDirectory() as d:
            tp = os.path.join(d, "c.tex")
            open(tp, "w", encoding="utf-8").write(
                "\\citestyle{nature}\\nocitex{zz}\\cite{a}\n"
                "\\bibliography{c}\n")
            open(os.path.join(d, "c.bib"), "w", encoding="utf-8").write(
                "@article{a,title={A}}\n")
            a = vr.latex_citation_audit(tp)
            self.assertEqual([x["key"] for x in a["cited_keys"]], ["a"])
            self.assertEqual(a["missing_entries"], [])

    def test_multicite_group_optional_args(self):
        with tempfile.TemporaryDirectory() as d:
            tp = os.path.join(d, "m.tex")
            open(tp, "w", encoding="utf-8").write(
                "\\cites[see][p.1]{a}[and][p.2]{b}\n"
                "\\parencites[x]{c}\n\\bibliography{m}\n")
            open(os.path.join(d, "m.bib"), "w", encoding="utf-8").write(
                "@article{a,title={A}}\n@article{b,title={B}}\n"
                "@article{c,title={C}}\n")
            a = vr.latex_citation_audit(tp)
            self.assertEqual({x["key"] for x in a["cited_keys"]},
                             {"a", "b", "c"})
            self.assertEqual(a["n_missing"], 0)

    def test_bibtex_comment_and_unclosed_recovery(self):
        out = vr.parse_bibtex_with_keys(
            "@comment{ignored @article{x,title={X}}}\n"
            "@article{y,title={Y}}\n")
        self.assertEqual([e["key"] for e in out], ["y"])
        out2 = vr.parse_bibtex_with_keys(
            "@article{bad,title={oops\n@article{good,title={G}}\n")
        by = {e["key"]: e["ref"] for e in out2}
        self.assertIn("good", by)
        self.assertEqual(by["good"]["title"], "G")
        out3 = vr.parse_bibtex_with_keys(
            '@article{q,title="say {\\"hi\\"} ok",year={2020}}\n')
        self.assertEqual(len(out3), 1)
        self.assertIn('"hi"', out3[0]["ref"]["title"])
        self.assertEqual(out3[0]["ref"]["year"], "2020")

    def test_bib_extension_and_strict_bib_dup(self):
        with tempfile.TemporaryDirectory() as d:
            tp = os.path.join(d, "d.tex")
            open(tp, "w", encoding="utf-8").write(
                "\\cite{a}\n\\bibliography{refs.v1}\n")
            open(os.path.join(d, "refs.v1.bib"), "w", encoding="utf-8").write(
                "@article{a,title={A}}\n")
            a = vr.latex_citation_audit(tp)
            self.assertEqual(a["missing_bib_files"], [])
            self.assertEqual(a["missing_entries"], [])
            # strict：缺失 bib 文件 → rc1
            tp2 = os.path.join(d, "s.tex")
            open(tp2, "w", encoding="utf-8").write("\\bibliography{missing}\n")
            out = os.path.join(d, "s.md")
            rc, so, se = _quiet(["--check-tex", tp2, "--strict", "--out", out])
            self.assertEqual(rc, 1, (so, se))
            # strict：重复定义键 → rc1
            tp3 = os.path.join(d, "dup.tex")
            open(tp3, "w", encoding="utf-8").write(
                "\\cite{a}\n\\bibliography{dup}\n")
            open(os.path.join(d, "dup.bib"), "w", encoding="utf-8").write(
                "@article{a,title={A}}\n@article{a,title={A2}}\n")
            rc, so, se = _quiet(["--check-tex", tp3, "--strict", "--out", out])
            self.assertEqual(rc, 1, (so, se))

    def test_json_dir_no_partial_and_dash_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            tp = os.path.join(d, "j.tex")
            open(tp, "w", encoding="utf-8").write("\\cite{a}\n")
            out = os.path.join(d, "o.md")
            rc, _, se = _quiet(["--check-tex", tp, "--out", out,
                                "--json-out", d])
            self.assertEqual(rc, 2)
            self.assertFalse(os.path.exists(out))
            rc, _, se = _quiet(["--check-tex", tp, "--out", "-"])
            self.assertEqual(rc, 2)
            self.assertIn("-", se)
            rc, _, se = _quiet(["--check-tex", tp, "--out", out,
                                "--json-out", "-"])
            self.assertEqual(rc, 2)

    def test_early_mode_conflicts(self):
        with tempfile.TemporaryDirectory() as d:
            tp = os.path.join(d, "x.tex")
            open(tp, "w", encoding="utf-8").write("\\cite{a}\n")
            for extra in (["--doctor"], ["--stream", tp], ["--text-triage", tp],
                          ["--next-round", tp], ["--corpus", d]):
                rc, _, se = _quiet(["--check-tex", tp] + extra)
                self.assertEqual(rc, 2, (extra, se))
                self.assertIn("互斥", se)
            rc, _, se = _quiet(["--describe", "--check-tex", tp])
            self.assertEqual(rc, 2)
            self.assertIn("互斥", se)


if __name__ == "__main__":
    unittest.main(verbosity=2)
