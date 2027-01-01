#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v9.0.0 文档直读锁（F100）——.docx/.html/.txt/.md 直喂，PDF 诚实边界。

锁面：docx（zipfile+XML 段落）解析/表格段落收集/损坏诚实报 ValueError/
html（script/style 剔除+块标签换行+实体反转义）/txt UTF-8 与 GB18030 回退/
.pdf 与 .doc 诚实拒绝（绝不静默空文本）/CLI 三接线（--check-document 单文件
+上下文核验 + --check-paper）/能力矩阵更新/SKILL 披露/预算双副本。"""
import json
import os
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SK = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(SK, "scripts"))
import verify_refs as vr  # noqa: E402

_DOCX_DOC = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
    "<w:body>"
    "<w:p><w:r><w:t>1. Introduction</w:t></w:r></w:p>"
    "<w:p><w:r><w:t>Previous work showed X </w:t></w:r>"
    "<w:r><w:t>[1]. Also Y [2].</w:t></w:r></w:p>"
    "<w:p><w:r><w:t>参考文献</w:t></w:r></w:p>"
    "<w:p><w:r><w:t>[1] Paper Alpha Beta Gamma. Journal of X, 2023, 10(2): 100-110.</w:t></w:r></w:p>"
    "<w:p><w:r><w:t>[2] Paper Beta Gamma Delta. Another Journal, 2024.</w:t></w:r></w:p>"
    "</w:body></w:document>"
)


def _write_docx(path, doc_xml=_DOCX_DOC):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", doc_xml.encode("utf-8"))
        z.writestr("[Content_Types].xml", "<Types/>")


class F100_ReadDocument(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="ch_t90000_")

    def test_docx_paragraphs_joined(self):
        p = os.path.join(self.d, "doc.docx")
        _write_docx(p)
        txt = vr.read_document_text(p)
        self.assertIn("1. Introduction", txt)
        self.assertIn("Previous work showed X [1]. Also Y [2].", txt)
        self.assertIn("[1] Paper Alpha Beta Gamma", txt)
        # 段落换行（w:p 之间）
        self.assertEqual(txt.splitlines()[1], "Previous work showed X [1]. Also Y [2].")

    def test_docx_table_paragraphs_collected(self):
        xml = (
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Cell Ref [3]</w:t></w:r></w:p>"
            "</w:tc></w:tr></w:tbl></w:body></w:document>"
        )
        p = os.path.join(self.d, "t.docx")
        _write_docx(p, xml)
        self.assertIn("Cell Ref [3]", vr.read_document_text(p))

    def test_docx_corrupt_honest(self):
        p = os.path.join(self.d, "bad.docx")
        open(p, "wb").write(b"not a zip at all")
        with self.assertRaises(ValueError):
            vr.read_document_text(p)

    def test_html_strips_scripts_and_unescapes(self):
        p = os.path.join(self.d, "doc.html")
        open(p, "w", encoding="utf-8").write(
            "<html><head><style>body{color:red}</style>"
            "<script>var x='<p>hidden</p>';</script></head>"
            "<body><h1>Title</h1><p>Claim A &amp; B [1]</p>"
            "<p>Second &lt;p&gt; line [2]</p></body></html>")
        txt = vr.read_document_text(p)
        self.assertIn("Claim A & B [1]", txt)
        self.assertIn("Second <p> line [2]", txt)
        self.assertNotIn("hidden", txt)
        self.assertNotIn("color:red", txt)

    def test_txt_utf8_and_gb18030_fallback(self):
        p = os.path.join(self.d, "utf.txt")
        open(p, "w", encoding="utf-8").write("中文题名 [1]\n")
        self.assertEqual(vr.read_document_text(p), "中文题名 [1]\n")
        p2 = os.path.join(self.d, "gb.txt")
        open(p2, "wb").write("中文题名 [1]\n".encode("gb18030"))
        self.assertIn("中文题名 [1]", vr.read_document_text(p2))

    def test_pdf_and_doc_honest_reject(self):
        for ext in (".pdf", ".doc"):
            p = os.path.join(self.d, "x" + ext)
            open(p, "wb").write(b"%PDF-1.4")
            with self.assertRaises(ValueError) as cm:
                vr.read_document_text(p)
            self.assertIn("不支持", str(cm.exception))

    def test_md_passthrough(self):
        p = os.path.join(self.d, "a.md")
        open(p, "w", encoding="utf-8").write("# T\nRef [1]")
        self.assertEqual(vr.read_document_text(p), "# T\nRef [1]")


class F100_AuditFixes(unittest.TestCase):
    """审计必修/可选回归锁：inline-view 漏接/加密 docx/zip 上限/BOM/未闭合脚本/
    嵌套段落/边界文档。"""

    def setUp(self):
        self.d = tempfile.mkdtemp(prefix="ch_t90000b_")

    def test_inline_view_uses_docx_reader(self):
        import unittest.mock as _mk
        with tempfile.TemporaryDirectory() as d:
            docx = os.path.join(d, "paper.docx")
            _write_docx(docx)
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "Paper Alpha Beta Gamma", "doi": "10.1/aa"}],
                      open(refs, "w", encoding="utf-8"))
            out = os.path.join(d, "r.md")
            rc = vr.main_with_args(["--refs", refs, "--offline", "--inline-view",
                                    "--check-document", docx, "--out", out])
            self.assertIn(rc, (0, 1))
            iv = open(os.path.join(d, "r.inline.md"), encoding="utf-8").read()
            self.assertNotIn("w:t", iv)
            self.assertNotIn("<w:", iv)

    def test_encrypted_docx_valueerror(self):
        import unittest.mock as _mk
        p = os.path.join(self.d, "enc.docx")
        _write_docx(p)
        with _mk.patch.object(zipfile.ZipFile, "open",
                              side_effect=RuntimeError("encrypted")):
            with self.assertRaises(ValueError):
                vr.read_document_text(p)

    def test_zip_bomb_cap(self):
        import unittest.mock as _mk
        p = os.path.join(self.d, "big.docx")
        _write_docx(p, _DOCX_DOC + " " * 10)
        with _mk.patch.object(vr.ch_text, "_DOCX_MAX_XML", 50):
            with self.assertRaises(ValueError):
                vr.read_document_text(p)
        self.assertEqual(vr.ch_text._DOCX_MAX_XML, 50 * 1024 * 1024)

    def test_txt_bom_stripped(self):
        p = os.path.join(self.d, "bom.txt")
        open(p, "w", encoding="utf-8-sig").write(
            "[1] Paper Alpha Beta Gamma. Journal of X, 2023, 10(2): 100-110.\n")
        txt = vr.read_document_text(p)
        self.assertFalse(txt.startswith("\ufeff"))
        refs = vr.parse_markdown_refs(txt)
        self.assertEqual(len(refs), 1)

    def test_unclosed_and_nested_script_no_leak(self):
        p = os.path.join(self.d, "u.html")
        open(p, "w", encoding="utf-8").write(
            "<p>Before [1]</p><script>alert('XSS') var a = 1; "
            "<p>After [2]</p>")
        txt = vr.read_document_text(p)
        self.assertNotIn("alert", txt)  # 未闭合 script 吞到 EOF（审计必修5设计）
        self.assertIn("Before [1]", txt)
        self.assertNotIn("After [2]", txt)
        p2 = os.path.join(self.d, "n.html")
        open(p2, "w", encoding="utf-8").write(
            "<script>outer <script>x</script> INNER_LEAK </script><p>Fine [3]</p>")
        txt2 = vr.read_document_text(p2)
        self.assertNotIn("INNER_LEAK", txt2)
        self.assertIn("Fine [3]", txt2)
        # 注释与含 > 属性不残渣、内联标签不拆词
        p3 = os.path.join(self.d, "c.html")
        open(p3, "w", encoding="utf-8").write(
            "<!-- a > b --><p>H<em>ell</em>o [4]</p><p title=\"x > y\">World [5]</p>")
        txt3 = vr.read_document_text(p3)
        self.assertIn("Hello [4]", txt3)
        self.assertIn("World [5]", txt3)
        self.assertNotIn("b", txt3.split("Hello")[0])

    def test_nested_paragraph_not_duplicated(self):
        xml = (
            '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p><w:r><w:t>Outer</w:t></w:r>"
            "<w:r><w:p><w:r><w:t>Inner</w:t></w:r></w:p></w:r></w:p>"
            "</w:body></w:document>"
        )
        p = os.path.join(self.d, "n.docx")
        _write_docx(p, xml)
        txt = vr.read_document_text(p)
        self.assertEqual(txt.count("Inner"), 1)
        self.assertEqual(txt.count("Outer"), 1)

    def test_html_gb18030_fallback(self):
        p = os.path.join(self.d, "gb.html")
        open(p, "wb").write("<p>中文引用 [1]</p>".encode("gb18030"))
        self.assertIn("中文引用 [1]", vr.read_document_text(p))

    def test_out_of_scope_updated(self):
        t = open(os.path.join(SK, "references", "out-of-scope.md"),
                 encoding="utf-8").read()
        self.assertIn("PDF/.doc", t)
        self.assertNotIn("PDF/Word 文档直读", t)


class F100_CLIWiring(unittest.TestCase):
    def test_check_document_docx_end_to_end(self):
        with tempfile.TemporaryDirectory() as d:
            docx = os.path.join(d, "paper.docx")
            _write_docx(docx)
            refs = os.path.join(d, "refs.json")
            json.dump([{"title": "Paper Alpha Beta Gamma", "doi": "10.1/aa"},
                       {"title": "Paper Beta Gamma Delta", "doi": "10.1/bb"}],
                      open(refs, "w", encoding="utf-8"))
            out = os.path.join(d, "r.md")
            rc = vr.main_with_args(["--refs", refs, "--offline",
                                    "--check-document", docx, "--out", out,
                                    "--json-out", os.path.join(d, "r.json")])
            self.assertIn(rc, (0, 1))
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            self.assertIn("context_check", j)
            self.assertGreaterEqual(j["context_check"]["n_citations"], 1)
            self.assertIn("上下文核验", open(out, encoding="utf-8").read())

    def test_one_file_mode_docx_extracts_refs(self):
        # 单文件模式：--check-document 独用 → 文档内参考文献节自动提取
        with tempfile.TemporaryDirectory() as d:
            docx = os.path.join(d, "paper.docx")
            _write_docx(docx)
            out = os.path.join(d, "r.md")
            rc = vr.main_with_args(["--check-document", docx, "--offline",
                                    "--out", out,
                                    "--json-out", os.path.join(d, "r.json")])
            self.assertIn(rc, (0, 1))
            j = json.load(open(os.path.join(d, "r.json"), encoding="utf-8"))
            self.assertGreaterEqual(len(j["results"]), 2)

    def test_pdf_check_document_fails_honestly(self):
        with tempfile.TemporaryDirectory() as d:
            pdf = os.path.join(d, "paper.pdf")
            open(pdf, "wb").write(b"%PDF-1.4")
            rc = vr.main_with_args(["--check-document", pdf, "--offline",
                                    "--out", os.path.join(d, "r.md")])
            self.assertEqual(rc, 2)

    def test_capability_matrix_updated(self):
        cap = vr.capability_matrix()
        flat = json.dumps(cap, ensure_ascii=False)
        self.assertIn(".docx", flat)
        self.assertNotIn("PDF/Word 文档直读", flat)

    def test_skill_rows_updated(self):
        en = open(os.path.join(SK, "SKILL.md"), encoding="utf-8").read()
        zh = open(os.path.join(SK, "SKILL_ZH.md"), encoding="utf-8").read()
        self.assertIn(".docx", en)
        self.assertIn(".docx", zh)
        sys.path.insert(0, HERE)
        import skill_budget
        self.assertLessEqual(len(en.splitlines()), skill_budget.BUD["en"])
        self.assertLessEqual(len(zh.splitlines()), skill_budget.BUD["zh"])

    def test_budget_and_dual_copy(self):
        import hashlib
        from pathlib import Path
        for f in ("ch_text.py", "ch_cli.py", "ch_reports.py"):
            self.assertLess(os.path.getsize(os.path.join(SK, "scripts", f)),
                            122_894, f)
            a = hashlib.sha256(Path(SK, "scripts", f).read_bytes()).hexdigest()
            b = hashlib.sha256(Path(SK, "mcp", f).read_bytes()).hexdigest()
            self.assertEqual(a, b, f"{f} 双副本失同步")

    def test_version_pin(self):
        self.assertEqual(vr.VERSION, "10.7.0")


if __name__ == "__main__":
    unittest.main(verbosity=2)
