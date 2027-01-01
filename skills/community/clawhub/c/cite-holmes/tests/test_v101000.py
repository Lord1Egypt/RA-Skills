#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v10.1.0 RIS 导入锁（F111）——parse_ris + --refs .ris + corpus/refs-dir 支持
+ 与 export_ris 往返闭环。"""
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

_RIS = """TY  - JOUR
TI  - A Good Paper Title Here
AU  - Smith, John
AU  - Doe, Jane
PY  - 2023
DO  - 10.1000/abc
JO  - Journal of Tests
VL  - 10
IS  - 2
SP  - 100
EP  - 110
SN  - 1234-5678
UR  - https://example.org/x
ER  - 
TY  - BOOK
TI  - A Book Title About Things
AU  - Author, One
PY  - 2020/05/01
SN  - 978-0-306-40615-7
PB  - Test Press
CY  - New York
ER  - 
"""


class F111_Parse(unittest.TestCase):
    def test_multi_record_fields(self):
        refs = vr.parse_ris(_RIS)
        self.assertEqual(len(refs), 2)
        r1 = refs[0]
        self.assertEqual(r1["title"], "A Good Paper Title Here")
        self.assertEqual(r1["authors"], "Smith, John, Doe, Jane")
        self.assertEqual(r1["year"], 2023)
        self.assertEqual(r1["doi"], "10.1000/abc")
        self.assertEqual(r1["source"], "Journal of Tests")
        self.assertEqual((r1["volume"], r1["issue"], r1["pages"]),
                         ("10", "2", "100-110"))
        self.assertEqual(r1["issn"], "1234-5678")
        self.assertEqual(r1["url"], "https://example.org/x")
        self.assertEqual(r1["gbt_type"], "J")
        r2 = refs[1]
        self.assertEqual(r2["title"], "A Book Title About Things")
        self.assertEqual(r2["authors"], "Author, One")
        self.assertEqual(r2["year"], 2020)
        self.assertEqual(r2["isbn"], "978-0-306-40615-7")
        self.assertEqual(r2["publisher"], "Test Press")
        self.assertEqual(r2["place"], "New York")
        self.assertEqual(r2["gbt_type"], "M")

    def test_continuation_bom_crlf_and_robustness(self):
        txt = ("\ufeffTY  - JOUR\r\nTI  - A Very Long Title That\r\n"
               "      Continues On The Next Line\r\nAU  - Li, Ming\r\n"
               "PY  - 2022\r\nDO  - 10.1000/xyz\r\nER  - \r\n")
        refs = vr.parse_ris(txt)
        self.assertEqual(len(refs), 1)
        self.assertEqual(refs[0]["title"],
                         "A Very Long Title That Continues On The Next Line")
        self.assertEqual(refs[0]["authors"], "Li, Ming")
        # 无标题记录跳过；垃圾输入 []；无 ER 收尾 flush
        self.assertEqual(vr.parse_ris("garbage\nnot ris\n"), [])
        self.assertEqual(vr.parse_ris(""), [])
        no_er = "TY  - JOUR\nTI  - No ER Record Here\nPY  - 2021\n"
        refs2 = vr.parse_ris(no_er)
        self.assertEqual(len(refs2), 1)
        self.assertEqual(refs2[0]["year"], 2021)

    def test_single_record_variants(self):
        txt = ("TY  - CONF\nT1  - A Conference Paper Title\nA1  - Wang, Wei\n"
               "Y1  - 2019\nSP  - 5\nDO  - 10.1000/conf\nJF  - Proc. Conf\n")
        r = vr.parse_ris(txt)[0]
        self.assertEqual(r["title"], "A Conference Paper Title")
        self.assertEqual(r["gbt_type"], "C")
        self.assertEqual(r["source"], "Proc. Conf")
        self.assertEqual(r["pages"], "5")
        self.assertEqual(r["authors"], "Wang, Wei")


class F111_Loaders(unittest.TestCase):
    def test_load_refs_file_ris_by_ext_and_content(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "refs.ris")
            open(p, "w", encoding="utf-8").write(_RIS)
            refs = vr.load_refs_file(p)
            self.assertEqual(len(refs), 2)
            # 扩展名错为 .txt 但内容为 RIS → 自动识别
            p2 = os.path.join(d, "refs.txt")
            open(p2, "w", encoding="utf-8").write(_RIS)
            refs2 = vr.load_refs_file(p2)
            self.assertEqual(len(refs2), 2)
            # 空 RIS 诚实报错
            p3 = os.path.join(d, "empty.ris")
            open(p3, "w", encoding="utf-8").write("")
            with self.assertRaises(ValueError):
                vr.load_refs_file(p3)

    def test_roundtrip_with_export_ris(self):
        results = [{
            "index": 1, "title": "A Good Paper Title Here", "verdict": "verified",
            "doi": "10.1000/abc", "source": "Journal of Tests",
            "authors": "Smith, John, Doe, Jane", "year": 2023,
            "url": "https://example.org/x",
            "checks": {"doi_metadata": {"matched": True, "adjust": "",
                                        "csl": {"title": "A Good Paper Title Here",
                                                "authors": ["Smith, John", "Doe, Jane"],
                                                "container": "Journal of Tests",
                                                "year": 2023, "volume": "10",
                                                "issue": "2", "page": "100-110"}}},
        }]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "out.ris")
            n = vr.export_ris(results, p)
            self.assertEqual(n, 1)
            refs = vr.parse_ris(open(p, encoding="utf-8").read())
            self.assertEqual(len(refs), 1)
            r = refs[0]
            self.assertEqual(r["title"], "A Good Paper Title Here")
            self.assertEqual(r["doi"], "10.1000/abc")
            self.assertEqual(r["source"], "Journal of Tests")
            self.assertEqual((r["volume"], r["issue"], r["pages"]),
                             ("10", "2", "100-110"))
            self.assertEqual(r["year"], 2023)
            self.assertIn("Smith, John", r["authors"])


class F111_CLI(unittest.TestCase):
    def test_cli_refs_ris_offline(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "refs.ris")
            open(p, "w", encoding="utf-8").write(_RIS)
            out = os.path.join(d, "r.md")
            jp = os.path.join(d, "r.json")
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = vr.main_with_args(["--refs", p, "--offline", "--out", out,
                                        "--json-out", jp])
            self.assertIn(rc, (0, 1))
            j = json.load(open(jp, encoding="utf-8"))
            self.assertEqual(len(j["results"]), 2)
            self.assertEqual(j["results"][0]["doi"], "10.1000/abc")

    def test_cli_refs_dir_and_corpus_accept_ris(self):
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "a.ris"), "w", encoding="utf-8").write(_RIS)
            jp = os.path.join(d, "rd.json")
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = vr.main_with_args(["--refs-dir", d, "--offline",
                                        "--out", os.path.join(d, "rd.md"),
                                        "--json-out", jp])
            self.assertIn(rc, (0, 1))
            j = json.load(open(jp, encoding="utf-8"))
            self.assertEqual(len(j["results"]), 2)
            # corpus 模式：.ris 纳入语料输入
            cdir = os.path.join(d, "corpus")
            os.makedirs(cdir)
            open(os.path.join(cdir, "a.ris"), "w", encoding="utf-8").write(_RIS)
            cj = os.path.join(d, "c.json")
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc2 = vr.main_with_args(["--corpus", cdir, "--offline",
                                         "--out", os.path.join(d, "c.md"),
                                         "--json-out", cj])
            self.assertIn(rc2, (0, 1))
            c = json.load(open(cj, encoding="utf-8"))
            self.assertEqual(c["files"][0]["file"], "a.ris")
            self.assertEqual(c["files"][0]["n_refs"], 2)


class F111_AuditFixes(unittest.TestCase):
    """v10.1.0 审计必修回归锁：BOM/自动识别、重复标签覆盖/多 SN、标签空白容错/
    续行守卫、目录扫描统一（大写/隐藏/README）、export_ris 不伪造 publisher。"""

    def test_bom_and_bad_extension_autodetect(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "refs.txt")
            open(p, "w", encoding="utf-8-sig").write(_RIS)
            refs = vr.load_refs_file(p)
            self.assertEqual(len(refs), 2)
            # BOM + 前导空行的 RIS 也自动识别
            p2 = os.path.join(d, "refs2.txt")
            open(p2, "w", encoding="utf-8-sig").write("\n\n" + _RIS)
            self.assertEqual(len(vr.load_refs_file(p2)), 2)
            # BOM + BibTeX 错误扩展名
            p3 = os.path.join(d, "b.txt")
            open(p3, "w", encoding="utf-8-sig").write(
                "@article{k1, title={A BibTeX Title Here}, year={2023}}")
            self.assertEqual(len(vr.load_refs_file(p3)), 1)

    def test_duplicate_single_tags_and_multi_sn(self):
        ris = ("TY  - JOUR\nTI  - First Title Here\nTI  - Second Title There\n"
               "DO  - 10.1000/a\nDO  - 10.1000/b\nPY  - 2021\nPY  - 2023\n"
               "SN  - 1234-5678\nSN  - 978-0-306-40615-7\nER  - \n")
        refs = vr.parse_ris(ris)
        self.assertEqual(len(refs), 1)
        r = refs[0]
        self.assertEqual(r["title"], "Second Title There")
        self.assertEqual(r["doi"], "10.1000/b")
        self.assertEqual(r["year"], 2023)
        self.assertEqual(r["issn"], "1234-5678")
        self.assertEqual(r["isbn"], "978-0-306-40615-7")
        # 重复 DOI 的最后一个生效且清洗前缀/尾标点
        ris2 = "TY  - JOUR\nTI  - Clean DOI Title\nDO  - DOI: 10.1000/abc.\nER  - \n"
        self.assertEqual(vr.parse_ris(ris2)[0]["doi"], "10.1000/abc")

    def test_tag_variants_continuation_guard_and_units(self):
        ris = ("  TY - JOUR\nTI   - A Title With Spacing\n"
               "SN  - 1234-5678\nstray junk continuation\n"
               "UR  - https://example.org/x\nstray url junk\n"
               "VL  - Vol. 10\nIS  - No. 2\nSP  - 1\nEP  - 9\n"
               "DO  - 10.1000/abc\nER  - \n")
        refs = vr.parse_ris(ris)
        self.assertEqual(len(refs), 1)
        r = refs[0]
        self.assertEqual(r["title"], "A Title With Spacing")
        self.assertEqual(r["issn"], "1234-5678")
        self.assertNotIn("isbn", r)  # 续行垃圾不污染 SN
        self.assertEqual(r["url"], "https://example.org/x")
        self.assertEqual(r["volume"], "10")
        self.assertEqual(r["issue"], "2")
        self.assertEqual(r["pages"], "1-9")
        self.assertEqual(r["gbt_type"], "J")
        # 文本型标签续行仍生效
        ris2 = "TY  - JOUR\nTI  - A Long Title Split\n   Across Two Lines\nER  - \n"
        self.assertEqual(vr.parse_ris(ris2)[0]["title"],
                         "A Long Title Split Across Two Lines")

    def test_refdir_case_hidden_readme_and_bundle_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            lib = os.path.join(d, "lib")
            os.makedirs(lib)
            open(os.path.join(lib, "A.RIS"), "w", encoding="utf-8").write(_RIS)
            open(os.path.join(lib, "readme.ris"), "w", encoding="utf-8").write(
                "TY  - JOUR\nTI  - Should Be Excluded From Scan\nER  - \n")
            open(os.path.join(lib, ".hidden.ris"), "w", encoding="utf-8").write(
                "TY  - JOUR\nTI  - Hidden Entry Should Skip\nER  - \n")
            json.dump([{"title": "A Json Paper Title", "doi": "10.1000/j1"}],
                      open(os.path.join(lib, "b.json"), "w"))
            out = os.path.join(d, "rd.md")
            jp = os.path.join(d, "rd.json")
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = vr.main_with_args(["--refs-dir", lib, "--offline",
                                        "--out", out, "--json-out", jp,
                                        "--bundle"])
            self.assertIn(rc, (0, 2))
            if rc != 0:
                # strict 默认不阻断 invalid，应为 0
                self.fail("refs-dir bundle run failed")
            j = json.load(open(jp, encoding="utf-8"))
            self.assertEqual(len(j["results"]), 3)
            import zipfile
            with zipfile.ZipFile(os.path.join(d, "rd.bundle.zip")) as zf:
                m = json.loads(zf.read("manifest.json").decode("utf-8"))
            self.assertEqual([x["name"] for x in m["inputs"]],
                             ["A.RIS", "b.json"])

    def test_export_ris_no_fake_publisher_and_source_kept(self):
        rows = [
            {"index": 1, "title": "Paper One", "verdict": "verified",
             "source": "Other Source", "year": 2024, "doi": "10.1000/x",
             "url": "https://example.org/p1", "checks": {"doi_metadata": {
                 "matched": True, "adjust": "",
                 "csl": {"title": "Paper One", "authors": ["DOE J"],
                         "container": "Container Journal", "year": 2024}}}},
            {"index": 2, "title": "Paper Two", "verdict": "verified",
             "source": "Only Source Name", "year": 2022, "doi": "10.1000/y",
             "url": "", "checks": {"doi_metadata": {
                 "matched": True, "adjust": "",
                 "csl": {"title": "Paper Two", "authors": ["ROE A"],
                         "year": 2022}}}},
        ]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "o.ris")
            self.assertEqual(vr.export_ris(rows, p), 2)
            refs = vr.parse_ris(open(p, encoding="utf-8").read())
            self.assertEqual(refs[0]["source"], "Container Journal")
            self.assertNotIn("publisher", refs[0])
            self.assertEqual(refs[0]["url"], "https://example.org/p1")
            self.assertEqual(refs[1]["source"], "Only Source Name")
            self.assertNotIn("publisher", refs[1])

    def test_export_ris_bundle_and_corpus_uppercase(self):
        import zipfile
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "refs.ris")
            open(p, "w", encoding="utf-8").write(_RIS)
            out = os.path.join(d, "r.md")
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc = vr.main_with_args(["--refs", p, "--offline",
                                        "--export", "ris", "--bundle",
                                        "--out", out,
                                        "--json-out", os.path.join(d, "r.json")])
            self.assertIn(rc, (0, 1))
            with zipfile.ZipFile(os.path.join(d, "r.bundle.zip")) as zf:
                self.assertIn("r.ris", zf.namelist())
            cdir = os.path.join(d, "corpus")
            os.makedirs(cdir)
            open(os.path.join(cdir, "A.RIS"), "w", encoding="utf-8").write(_RIS)
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                rc2 = vr.main_with_args(["--corpus", cdir, "--offline",
                                         "--out", os.path.join(d, "c.md"),
                                         "--json-out", os.path.join(d, "c.json")])
            self.assertIn(rc2, (0, 1))
            c = json.load(open(os.path.join(d, "c.json"), encoding="utf-8"))
            self.assertEqual(c["files"][0]["file"], "A.RIS")
            self.assertEqual(c["files"][0]["n_refs"], 2)


class F111_Integration(unittest.TestCase):
    def test_corpus_exts_and_skill_budget(self):
        src = open(os.path.join(SK, "scripts", "ch_cli.py"),
                   encoding="utf-8").read()
        self.assertIn('_CORPUS_EXTS = (".json", ".bib", ".ris", ".md")', src)
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        self.assertIn("accepts JSON, BibTeX or RIS", en)
        zh_p = os.path.join(SK, "SKILL_ZH.md")
        if os.path.exists(zh_p):
            self.assertIn("支持 JSON/BibTeX/RIS",
                          open(zh_p, encoding="utf-8").read())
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
        for f in ("ch_text.py", "ch_cli.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")

    def test_version_pin(self):
        self.assertEqual(vr.VERSION, "10.7.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
