#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""thesis_check.py 回归测试（纯标准库 unittest，零第三方依赖）。

运行：python tests/test_thesis_check.py
"""
import atexit
import io
import shutil
import stat
import time
import json
import os
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))



def _cleanup_test_tmp():
    # 清理 tests/ 下本次及历史遗留的所有 _ut_ 目录（Windows 文件锁/扫描瞬时占用时退避重试）
    import stat as _stat
    for _attempt in range(20):
        names = [d for d in os.listdir(HERE) if d.startswith("_ut_") and os.path.isdir(os.path.join(HERE, d))]
        if not names:
            return
        for nm in names:
            d = os.path.join(HERE, nm)
            def _onerr(func, p, _e):
                try:
                    os.chmod(p, _stat.S_IWRITE)
                    func(p)
                except OSError:
                    pass
            try:
                shutil.rmtree(d, onerror=_onerr)
            except OSError:
                pass
        if not any(d.startswith("_ut_") for d in os.listdir(HERE)):
            return
        time.sleep(0.2)


_TEST_TMP_DIR = tempfile.mkdtemp(prefix="_ut_", dir=HERE)
atexit.register(_cleanup_test_tmp)
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import thesis_check as tc  # noqa: E402

CLEAN_DEMO = os.path.join(ROOT, "examples", "demo_thesis.md")
ISSUE_DEMO = os.path.join(ROOT, "examples", "demo_thesis_issues.md")


def run_main(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = tc.main(argv)
    return rc, out.getvalue(), err.getvalue()


def write_docx(path, blocks, numbering=False, pg_sz=(11906, 16838), pg_mar=(1701, 1701, 1701, 1701), base_sz=24):
    """最小 OpenXML 合成器：kind 支持 h1 / p / num(自动编号) / img(图片段) / table / font(文本,半磅字号)。"""
    body = []
    for kind, payload in blocks:
        if kind == "table":
            rows = "".join(
                "<w:tr>" + "".join(f"<w:tc><w:p><w:r><w:t>{c}</w:t></w:r></w:p></w:tc>" for c in row) + "</w:tr>"
                for row in payload
            )
            body.append(f"<w:tbl>{rows}</w:tbl>")
        elif kind == "img":
            body.append('<w:p><w:r><w:drawing><wp:anchor/></w:drawing></w:r></w:p>')
        elif kind == "num":
            body.append(f'<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="7"/></w:numPr></w:pPr><w:r><w:t>{payload}</w:t></w:r></w:p>')
        elif kind == "font":
            txt, sz = payload
            body.append(f'<w:p><w:r><w:rPr><w:sz w:val="{sz}"/></w:rPr><w:t>{txt}</w:t></w:r></w:p>')
        else:
            ppr = '<w:pPr><w:pStyle w:val="1"/></w:pPr>' if kind == "h1" else ""
            body.append(f"<w:p>{ppr}<w:r><w:t>{payload}</w:t></w:r></w:p>")
    sz_xml = f'<w:pgSz w:w="{pg_sz[0]}" w:h="{pg_sz[1]}"/>' if pg_sz else ""
    mar_xml = ""
    if pg_mar:
        t_, r_, b_, l_ = pg_mar
        mar_xml = f'<w:pgMar w:top="{t_}" w:right="{r_}" w:bottom="{b_}" w:left="{l_}"/>'
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
        f"<w:body>{''.join(body)}<w:sectPr>{sz_xml}{mar_xml}</w:sectPr></w:body></w:document>"
    )
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f'<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:rPr><w:sz w:val="{base_sz}"/></w:rPr></w:style>'
        '<w:style w:type="paragraph" w:styleId="1"><w:name w:val="heading 1"/></w:style>'
        "</w:styles>"
    )
    numbering_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:abstractNum w:abstractNumId="3"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="[%1]"/></w:lvl></w:abstractNum>'
        '<w:num w:numId="7"><w:abstractNumId w:val="3"/></w:num></w:numbering>'
    )
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", doc_xml)
        z.writestr("word/styles.xml", styles_xml)
        if numbering:
            z.writestr("word/numbering.xml", numbering_xml)


class ThesisCheckTest(unittest.TestCase):
    def setUp(self):
        # 整个测试进程共用一个 tests/ 下的临时目录（进程退出时带重试统一清理，不写系统临时目录）
        self.dir = _TEST_TMP_DIR

    def tearDown(self):
        pass  # 统一在进程退出时清理（避免 Windows 文件句柄瞬时占用导致逐用例静默残留）

    def _write(self, name, content, enc="utf-8"):
        p = os.path.join(self.dir, name)
        with open(p, "w", encoding=enc, newline="\n") as f:
            f.write(content)
        return p

    def test_demo_passes_rc0(self):
        rc, out, err = run_main(["--demo"])
        self.assertEqual(rc, 0, out + err)
        self.assertIn("FAIL 0", out)
        self.assertNotIn("Traceback", out + err)

    def test_issue_demo_fails_with_expected_codes(self):
        rep, s = tc.build_report([ISSUE_DEMO], list(tc.SEC_TITLES_KEYS), lang="zh")
        self.assertGreater(s["fail"], 0)
        codes = {it["code"] for fr in rep["files"] for items in fr["sections"].values() for it in items}
        for want in ("SPEC_CONFLICT", "FIG_MISSING", "REF_PLACEHOLDER", "REF_FORMAT", "REF_NUM_DUP", "REF_CITE_MISSING"):
            self.assertIn(want, codes, f"missing {want}: {codes}")
        rc, _out, _err = run_main([ISSUE_DEMO])
        self.assertEqual(rc, 1)

    def test_range_dash_normalization_no_false_conflict(self):
        txt = "# 摘要\n温度范围 0~80℃。\n# 第5章 系统测试\n实测温度范围 0–80℃，温度精度 ±0.5℃。\n# 摘要补充\n"
        p = self._write("range.md", "# 摘要\n温度检测范围 0~80℃，温度精度 ±0.5℃。\n\n# 第5章 系统测试\n实测温度范围 0-80℃，温度精度 ±0.5℃。\n")
        rep, s = tc.build_report([p], ["spec"], lang="zh")
        self.assertEqual(s["fail"], 0, rep)
        self.assertIsNotNone(txt)

    def test_spec_design_target_vs_measured_not_false_fail(self):
        p = self._write("spec_ok.md", "# 摘要\n响应时间 2.1s。\n\n# 第2章 总体方案\n技术指标：响应时间 3s。\n\n# 第5章 系统测试\n实测响应时间 2.1s。\n")
        _rep, s = tc.build_report([p], ["spec"], lang="zh")
        self.assertEqual(s["fail"], 0)

    def test_supply_vs_output_voltage_not_mixed(self):
        p = self._write("volt.md", "# 摘要\n供电电压 12V，输出电压 5V。\n\n# 第5章 系统测试\n实测供电电压 12V，输出电压 5V。\n")
        _rep, s = tc.build_report([p], ["spec"], lang="zh")
        self.assertEqual(s["fail"], 0)

    def test_docx_parsing_styles_and_tables(self):
        docx = os.path.join(self.dir, "sample.docx")
        write_docx(docx, [
            ("h1", "摘 要"),
            ("p", "温度精度 ±0.5℃。"),
            ("h1", "第5章 系统测试"),
            ("table", [["指标", "实测"], ["温度精度", "±1.2℃"]]),
            ("p", "温度精度 ±1.2℃。"),
            ("p", "如图 4-2 所示。"),
        ])
        lines = tc.load_lines(docx, "zh")
        h1s = [ln.text for ln in lines if ln.level == 1]
        self.assertIn("摘 要", h1s)
        self.assertTrue(any("指标 | 实测" in ln.text for ln in lines))
        _rep, s = tc.build_report([docx], ["spec", "xref"], lang="zh")
        codes_rep, _ = tc.build_report([docx], ["spec", "xref"], lang="zh")
        codes = {it["code"] for fr in codes_rep["files"] for items in fr["sections"].values() for it in items}
        self.assertIn("SPEC_CONFLICT", codes)
        self.assertIn("FIG_MISSING", codes)
        self.assertGreater(s["fail"], 0)

    def test_gbk_txt_supported(self):
        p = self._write("gbk.txt", "第1章 绪论\n这是中文正文。\n参考文献\n[1] 张三. 测试[J]. 学报, 2023.\n", enc="gb18030")
        _rc, _out, _err = run_main([p, "--checks", "structure"])
        self.assertEqual(_rc, 0)

    def test_input_errors_rc2_no_traceback(self):
        for bad in [
            os.path.join(self.dir, "nope.md"),
        ]:
            rc, out, err = run_main([bad])
            self.assertEqual(rc, 2)
            self.assertNotIn("Traceback", out + err)
            self.assertIn("nope.md", err)
        pdf = self._write("a.pdf", "fake")
        rc, _o, e = run_main([pdf])
        self.assertEqual(rc, 2)
        self.assertIn(".docx", e)
        broken = os.path.join(self.dir, "broken.docx")
        with open(broken, "wb") as f:
            f.write(b"not a zip file")
        rc, _o, e = run_main([broken])
        self.assertEqual(rc, 2)
        self.assertNotIn("Traceback", e)
        empty = self._write("empty.md", "")
        rc, _o, e = run_main([empty])
        self.assertEqual(rc, 2)
        rc, _o, e = run_main(["--checks", "bogus", CLEAN_DEMO])
        self.assertEqual(rc, 2)

    def test_template_missing_chapter_fails(self):
        tpl = self._write("tpl.md", "# 第1章 绪论\n# 第2章 总体方案\n# 第6章 经济效益分析\n")
        rc, out, _e = run_main([CLEAN_DEMO, "--template", tpl, "--checks", "structure"])
        self.assertEqual(rc, 1)
        self.assertIn("TPL_MISSING", out)

    def test_strict_and_json_out_atomic(self):
        rc_norm, _o, _e = run_main([CLEAN_DEMO])
        self.assertEqual(rc_norm, 0)
        warn_only = self._write("warn.md", "# 第3章 硬件设计\n电路细节如下。\n\n图 3-1 电源电路\n")
        rc_w0, _o, _e = run_main([warn_only])
        self.assertEqual(rc_w0, 0)  # 仅有「图未被正文引用」WARN
        rc_strict, _o, _e = run_main([warn_only, "--strict"])
        self.assertEqual(rc_strict, 1)
        outp = os.path.join(self.dir, "out_report.json")
        rc, _o, _e = run_main(["--demo", "--format", "json", "--out", outp])
        self.assertEqual(rc, 0)
        with open(outp, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["summary"]["fail"], 0)
        self.assertFalse(os.path.exists(outp + ".tmp"))

    def test_lang_en_and_ieee_style(self):
        p = self._write("en.md", "# Abstract\nThe system achieves response time 2.5s.\n\n# Chapter 5 Testing\nMeasured response time is 2.5s.\n\n# References\n[1] A. Smith, \"Sensor node design,\" IEEE Sensors J., 2022.\n")
        rc, out, _e = run_main([p, "--lang", "en"])
        self.assertEqual(rc, 0, out)
        self.assertIn("Capstone Report Offline Check Report", out)


    def test_ref_line_wrap_merge_and_dot_numbering(self):
        md = """# 第1章 绪论
已有研究表明该方向可行[1][2]。

# 参考文献
[1] 张三, 李四. 基于STM32的温室监控系统设计[J].
农业工程学报, 2022, 38(5): 10-18.
[2] 王五. 嵌入式系统应用[M]. 北京: 电子工业出版社, 2021.
"""
        p = self._write("wrap_refs.md", md)
        rc, out, _ = run_main([p, "--lang", "zh"])
        self.assertEqual(rc, 0, out)  # 2022 在折行续行里，合并后不应报缺年份
        self.assertNotIn("REF_FORMAT", out)
        self.assertNotIn("REF_CITE_MISSING", out)
        # 「1. 」编号形式也支持
        md2 = md.replace("[1] 张三", "1. 张三").replace("[2] 王五", "2. 王五")
        p2 = self._write("dot_refs.md", md2)
        rc2, out2, _ = run_main([p2, "--lang", "zh"])
        self.assertEqual(rc2, 0, out2)
        self.assertIn("共 2 条", out2)

    def test_word_autonumber_references_recognized(self):
        docx = os.path.join(self.dir, "autonum.docx")
        write_docx(docx, [
            ("h1", "第1章 绪论"),
            ("p", "现有工作已覆盖相关研究[1][2]，但本场景有特定需求。"),
            ("h1", "参考文献"),
            ("num", "张三. 温度采集方法研究[J]. 传感器学报, 2022, 35(2): 11-15."),
            ("num", "李四. 嵌入式控制器设计[M]. 北京: 机械工业出版社, 2023."),
        ], numbering=True)
        lines = tc.load_lines(docx, "zh")
        entries = tc.collect_ref_entries(lines)
        self.assertEqual([n for n, _l, _b in entries], [1, 2], entries)
        rc, out, _ = run_main([docx, "--lang", "zh"])
        self.assertEqual(rc, 0, out)
        self.assertNotIn("REF_CITE_MISSING", out)
        self.assertNotIn("REF_UNCITED", out)
        self.assertNotIn("未解析到 [序号]", out)

    def test_author_initial_title_not_false_duplicate(self):
        md = """# References / 参考文献
[1] Smith J. Robertson. Ultra low power sensor node design[J]. IEEE Sensors J, 2021.
[2] Smith J. Robertson. Industrial gateway scheduling method[M]. New York: Wiley, 2022.
"""
        p = self._write("author_t.md", md)
        _rep, s = tc.build_report([p], ["refs"], lang="zh", style="gb7714")
        codes = [it["code"] for fr in _rep["files"] for its in fr["sections"].values() for it in its]
        self.assertNotIn("REF_DUPLICATE", codes)
        self.assertEqual(s["fail"], 0)

    def test_citation_first_order_warn(self):
        md = """# 第1章 绪论
先引用文献[2]再引用文献[1]。

# 参考文献
[1] 张三. 甲研究[J]. 学报, 2023.
[2] 李四. 乙研究[J]. 学报, 2022.
"""
        p = self._write("cite_order.md", md)
        rc, out, _ = run_main([p, "--lang", "zh"])
        self.assertEqual(rc, 0, out)
        self.assertIn("REF_CITE_ORDER", out)
        self.assertEqual(run_main([p, "--strict"])[0], 1)
        p2 = self._write("cite_order_ok.md", md.replace("先引用文献[2]再引用文献[1]。", "先引用文献[1]再引用文献[2]。"))
        self.assertNotIn("REF_CITE_ORDER", run_main([p2, "--lang", "zh"])[1])

    def test_layout_md_skip_and_clean_docx(self):
        rc, out, _ = run_main(["--demo", "--checks", "layout", "--lang", "zh"])
        self.assertEqual(rc, 0, out)
        self.assertIn("LAYOUT_SKIP", out)
        clean_docx = os.path.join(self.dir, "layout_ok.docx")
        write_docx(clean_docx, [
            ("p", "如图 3-1 与表 3-1 所示，本节给出电路结构以及对应测试数据汇总。"),
            ("img", ""),
            ("p", "图 3-1 系统总体电路结构框图"),
            ("p", "系统框图用于展示各个功能模块之间的连接关系与信号流向说明。"),
            ("p", "表 3-1 系统实测误差数据表"),
            ("table", [["指标", "数值"], ["误差", "0.5"]]),
        ])
        rc2, out2, _ = run_main([clean_docx, "--checks", "layout", "--lang", "zh"])
        self.assertEqual(rc2, 0, out2)
        self.assertIn("LAYOUT_INFO", out2)
        for bad_code in ("FIG_CAP_ABOVE", "TAB_CAP_BELOW", "FIG_NO_IMG", "TAB_NO_TBL", "PAGE_SIZE_WARN", "PAGE_MARGIN_TIGHT"):
            self.assertNotIn(bad_code, out2, out2)

    def test_layout_docx_issues_detected_warn_only(self):
        bad_docx = os.path.join(self.dir, "layout_bad.docx")
        blocks = [
            ("p", "图 3-1 图题跑在图上方了"),
            ("img", ""),
            ("table", [["a", "b"]]),
            ("p", "表 3-2 表题跑到表格下方了"),
            ("p", "正文段落一用于拉开图题距离，说明硬件连接关系与测试步骤安排。"),
            ("p", "正文段落二继续拉开距离，记录不同工况下的参数设定与仪器读数。"),
            ("p", "正文段落三描述实验环境温湿度条件以及样品预处理的具体过程。"),
            ("p", "正文段落四补充误差来源分析，说明仪器精度与重复测量次数。"),
            ("p", "图 3-9 附近没有任何图片对象的孤立题注"),
        ]
        for i in range(6):
            sz = 24 if i < 3 else 32
            blocks.append(("font", (f"Body paragraph number {i} with explicit font size for mixing test.", sz)))
        write_docx(bad_docx, blocks, pg_sz=(15000, 16838), pg_mar=(1000, 400, 1000, 1000), base_sz=24)
        tpl_docx = os.path.join(self.dir, "tpl_margin.docx")
        write_docx(tpl_docx, [("p", "模板正文")], pg_mar=(1701, 1701, 1701, 1701))
        rc, out, _ = run_main([bad_docx, "--checks", "layout", "--template", tpl_docx, "--lang", "zh"])
        self.assertEqual(rc, 0, out)  # 版面全部 WARN，不硬判 FAIL
        for want in ("PAGE_SIZE_WARN", "PAGE_MARGIN_TIGHT", "PAGE_MARGIN_DIFF", "BODY_FONT_MIX",
                     "FIG_CAP_ABOVE", "TAB_CAP_BELOW", "FIG_NO_IMG"):
            self.assertIn(want, out, "missing %s in:\n%s" % (want, out))
        self.assertIn("FAIL 0", out)
        self.assertEqual(run_main([bad_docx, "--checks", "layout", "--strict"])[0], 1)

    def test_new_en_layout_messages_clean(self):
        bad_docx = os.path.join(self.dir, "layout_bad_en.docx")
        blocks = [("p", "Figure 3-1 caption above its image object"), ("img", ""),
                  ("p", "Figure 3-9 orphan caption with no nearby image at all")]
        for i in range(6):
            blocks.append(("font", (f"English body paragraph number {i} for font size mix check.", 24 if i < 2 else 30)))
        write_docx(bad_docx, blocks, pg_sz=(15000, 16838), pg_mar=(1000, 300, 1000, 1000), base_sz=24)
        p_ord = self._write("order_en.md", "# Introduction\nWe cite [2] before [1].\n# References\n[1] A. Smith, \"First study,\" IEEE J, 2022.\n[2] B. Lee, \"Second study,\" IEEE J, 2021.\n")
        rc1, out1, _ = run_main([bad_docx, "--checks", "layout", "--lang", "en"])
        rc2, out2, _ = run_main([p_ord, "--checks", "xref", "--lang", "en", "--style", "ieee"])
        self.assertEqual(rc1, 0)
        self.assertEqual(rc2, 0)
        self.assertIn("LAYOUT_INFO", out1)
        self.assertIn("REF_CITE_ORDER", out2)
        self.assertNotRegex(out1, r"[一-龥]")
        self.assertNotRegex(out2, r"[一-龥]")



    def test_apa_clean_and_citation_crosscheck(self):
        md = """# Report Title

## Abstract
Prior work confirms calibration accuracy (Smith, 2021) and robust sensing (Jones, 2020).

## References
Smith, J. K., & Lee, B. (2021). Calibration of low-cost humidity sensors. Journal of Sensors, 12(3), 45-60.
Jones, A. (2020). Robust humidity sensing under drift conditions. Sensors Today, 8(2), 11-19.
"""
        fp = self._write("apa_ok.md", md)
        rc, out, _ = run_main([fp, "--checks", "refs,xref", "--style", "apa", "--lang", "en"])
        self.assertEqual(rc, 0, out)
        self.assertNotIn("REF_APA_CITE_MISSING", out)
        self.assertNotIn("REF_UNCITED", out)
        self.assertNotIn("REF_FORMAT", out)
        self.assertNotRegex(out, r"[一-龥]")

    def test_apa_missing_year_duplicate_and_unmatched_cite(self):
        md = """# Report

## Abstract
We cite (Brown, 2022) and (Smith, 2020) and (Ghost, 2019).

## References
Smith, J. K. (2021). Calibration of low-cost humidity sensors. Journal A, 1(1), 1-9.
Smith, L. (2020). Calibration of low-cost humidity sensors. Journal B, 2(1), 2-8.
Adams, R. (n.d.). Draft survey notes without publication year yet. Unpublished manuscript draft.
"""
        fp = self._write("apa_bad.md", md)
        rc, out, _ = run_main([fp, "--checks", "refs,xref", "--style", "harvard", "--lang", "en"])
        self.assertEqual(rc, 1, out)  # duplicate title FAIL
        self.assertIn("REF_DUPLICATE", out)
        self.assertIn("REF_APA_CITE_MISSING", out)
        self.assertIn("ghost, 2019", out.lower())
        self.assertIn("REF_UNCITED", out)  # Adams (n.d.) never cited
        self.assertNotRegex(out, r"[一-龥]")

    def test_latex_tex_bib_clean_and_missing_keys(self):
        tex_ok = r"""% Overleaf export snippet (synthetic)
\documentclass{article}
\begin{document}
\section{Introduction}
Our accuracy reaches 95\% and Figure~\ref{fig:arch} shows the architecture. Prior work \cite{smith2021} is relevant.
\begin{figure}
\caption{System architecture}
\label{fig:arch}
\end{figure}
\section{Testing}
Response time is 1.2 s (\ref{tab:none} is intentionally absent).
\bibliography{refs}
\end{document}
"""
        tex_bad = tex_ok.replace(r"\cite{smith2021}", r"\cite{smith2021,unknown2024}").replace(r"\ref{fig:arch}", r"\ref{fig:missing}")
        bib = """@article{smith2021,
  author = {Smith, John K.},
  title = {Calibration of sensors},
  year = {2021}
}
@misc{unused2020,
  title = {Uncited web resource}
}
"""
        self._write("refs.bib", bib)
        fp = self._write("main_ok.tex", tex_ok)
        rc0, out0, _ = run_main([fp, "--lang", "en", "--format", "json"])
        self.assertEqual(rc0, 0, out0)
        self.assertNotIn("BIB_CITE_MISSING", out0)
        self.assertIn("BIB_UNCITED", out0)  # unused2020 WARN
        self.assertIn("BIB_ENTRY_FORMAT", out0)  # missing author/year WARN

        fp2 = self._write("main_bad.tex", tex_bad)
        rc1, out1, _ = run_main([fp2, "--lang", "en"])
        self.assertEqual(rc1, 1, out1)  # undefined cite key is FAIL
        self.assertIn("unknown2024", out1)
        self.assertIn("fig:missing", out1)
        self.assertNotRegex(out1, r"[一-龥]")

    def test_latex_without_bib_degrades_gracefully(self):
        tex = r"\section{Introduction}" + "\n" + r"Test accuracy is 90\% and see \ref{sec:x}." + "\n"
        fp = self._write("solo.tex", tex)
        rc, out, _ = run_main([fp, "--lang", "en", "--checks", "xref,refs"])
        self.assertEqual(rc, 0, out)
        self.assertIn("BIB_INFO", out)
        self.assertIn("sec:x", out)
        self.assertNotRegex(out, r"[一-龥]")


    def _baseline_fixtures(self):
        import shutil as _sh, json as _j
        ex = os.path.join(os.path.dirname(HERE), "examples")
        good_md = os.path.join(ex, "demo_baseline_thesis.md")
        good_json = os.path.join(ex, "demo_baseline.json")
        # a compact CSV trace matrix that exercises ms target vs s text unit
        import csv as _csv
        csv_p = self._write("matrix_direct.csv",
            "ID,Priority,Requirement,Keywords,Target,Measured,TestCase,Source\n"
            "M1,Must,响应时间,response time;响应时间,<=500ms,420ms,TC1,task-book\n"
            "M2,Must,转速稳态误差,speed error;转速稳态误差,<=2%,1.6%,TC2,task-book\n")
        return good_md, good_json, csv_p

    def test_baseline_demo_clean_and_auto_added(self):
        good_md, good_json, _csv_p = self._baseline_fixtures()
        rc, out, err = run_main([good_md, "--checks", "baseline", "--baseline", good_json, "--lang", "en"])
        self.assertEqual(rc, 0, out + err)
        self.assertIn("BASELINE_SUMMARY", out)
        self.assertNotIn("[WARN]", out)
        self.assertNotIn("[FAIL]", out)
        # passing --baseline without --checks auto-includes baseline section
        rc2, out2, _ = run_main([good_md, "--baseline", good_json, "--format", "json", "--lang", "en"])
        rep = json.loads(out2)
        self.assertIn("baseline", rep["files"][0]["sections"])

    def test_baseline_target_miss_and_unit_conversion(self):
        _g, _gj, csv_p = self._baseline_fixtures()
        p = self._write("bad_thesis_base.md",
            "# Abstract\nMeasured speed error 3.1% and response time 0.6 s.\n"
            "# 5 Testing and Results\nMeasured speed error 3.1% and response time 0.6 s.\n")
        rc, out, _ = run_main([p, "--checks", "baseline", "--baseline", csv_p, "--lang", "en", "--format", "json"])
        self.assertEqual(rc, 1, out)
        codes = [i["code"] for i in json.loads(out)["files"][0]["sections"]["baseline"]]
        self.assertEqual(codes.count("BASELINE_TARGET_MISS"), 2, codes)
        self.assertIn("BASELINE_DRIFT", codes)
        # good unit-equivalent 0.42 s passes <=500ms and matches 420ms measured
        ok_p = self._write("ok_unit_thesis.md",
            "# Abstract\nResponse time 0.42 s and speed error 1.6%.\n"
            "# 5 Testing and Results\nResponse time measured 0.42 s, speed error measured 1.6%.\n")
        rc_ok, out_ok, _ = run_main([ok_p, "--checks", "baseline", "--baseline", csv_p, "--lang", "en", "--format", "json"])
        self.assertEqual(rc_ok, 0, out_ok)
        b_items = json.loads(out_ok)["files"][0]["sections"]["baseline"]
        self.assertEqual([i["code"] for i in b_items], ["BASELINE_SUMMARY"], b_items)

    def test_baseline_drift_missing_comparison_guard_and_long_kw(self):
        _g, _gj, csv_p = self._baseline_fixtures()
        # drift: speed error 2.4%? target is <=2% so use a target <=3% trace for pure-drift check
        import csv as _csv, io as _io
        # pure drift on response time: target <=500ms, measured 420ms, thesis says 460ms (meets <=500ms but differs by >1% of 0.42s=4.7ms)
        drift_p = self._write("drift_thesis.md",
            "# Abstract\nResponse time 460 ms.\n# 5 Testing and Results\nResponse time measured 460 ms.\n")
        drift_csv = self._write("drift_only.csv", "ID,Priority,Requirement,Keywords,Target,Measured\nT1,Must,Response time,response time,<=500ms,420ms\n")
        rc_d, out_d, _ = run_main([drift_p, "--checks", "baseline", "--baseline", drift_csv, "--lang", "en", "--format", "json"])
        self.assertEqual(rc_d, 0, out_d)  # WARN non-blocking by default
        dcodes = [i["code"] for i in json.loads(out_d)["files"][0]["sections"]["baseline"]]
        self.assertIn("BASELINE_DRIFT", dcodes)
        self.assertNotIn("BASELINE_TARGET_MISS", dcodes)
        self.assertEqual(run_main([drift_p, "--checks", "baseline", "--baseline", drift_csv, "--lang", "en", "--strict"])[0], 1)
        # comparison guard: before 5% vs after 1.6% in same clause must NOT trigger target miss or drift
        cmp_p = self._write("cmp_guard.md",
            "# Abstract\nBefore tuning speed error 5.0%, after optimization speed error 1.6%.\n"
            "# 5 Testing and Results\nSpeed error comparison: 5.0% before tuning, 1.6% after optimization.\n")
        _rc_c, out_c, _ = run_main([cmp_p, "--checks", "baseline", "--baseline", csv_p, "--lang", "en", "--format", "json"])
        ccodes = [i["code"] for i in json.loads(out_c)["files"][0]["sections"]["baseline"]]
        self.assertNotIn("BASELINE_TARGET_MISS", ccodes, ccodes)
        self.assertNotIn("BASELINE_DRIFT", ccodes, ccodes)
        # missing Must vs keyword-without-number
        miss_p = self._write("miss_thesis.md", "# Abstract\nThis chapter introduces hardware blocks.\n")
        rc_m, out_m, _ = run_main([miss_p, "--checks", "baseline", "--baseline", csv_p, "--lang", "en", "--format", "json"])
        mcodes = [i["code"] for i in json.loads(out_m)["files"][0]["sections"]["baseline"]]
        self.assertEqual(mcodes.count("BASELINE_MISSING"), 2, mcodes)
        self.assertEqual(rc_m, 0, out_m)  # missing baseline on slides/thesis is WARN, never silent FAIL
        # long requirement without keywords -> BASELINE_NO_KEYWORD INFO only
        long_csv = self._write("long_kw.csv",
            "ID,Priority,Requirement,Target,Measured\n"
            "L1,Must,A very long system performance requirement without explicit keywords,<=5%,2%\n")
        none_p = self._write("none_kw.md", "# Abstract\nNothing numeric here.\n")
        rc_l, out_l, _ = run_main([none_p, "--checks", "baseline", "--baseline", long_csv, "--lang", "en", "--format", "json"])
        self.assertEqual(rc_l, 0)
        self.assertIn("BASELINE_NO_KEYWORD", [i["code"] for i in json.loads(out_l)["files"][0]["sections"]["baseline"]])

    def test_baseline_threshold_prefix_not_treated_as_measured(self):
        _g, _gj, csv_p = self._baseline_fixtures()
        # markdown table row: target cell <=2% must NOT count as measured and mask 3.2%
        p = self._write("table_thresh.md",
            "# 摘要\n本设计实现了转速控制，详见测试章。\n"
            "# 第5章 系统测试与分析\n| 指标 | 目标 | 实测 |\n|---|---|---|\n| speed error 指标 | <=2% | 3.2% |\n")
        rc, out, _ = run_main([p, "--checks", "baseline", "--baseline", csv_p, "--lang", "en", "--format", "json"])
        self.assertEqual(rc, 1, out)
        items = json.loads(out)["files"][0]["sections"]["baseline"]
        r1_miss = [i for i in items if i["code"] == "BASELINE_TARGET_MISS" and "R1" not in i["msg"]]
        # R2 is speed error / 转速稳态误差 item id M2
        miss_ids = [i["msg"] for i in items if i["code"] == "BASELINE_TARGET_MISS"]
        self.assertTrue(any("M2" in m for m in miss_ids), items)

    def test_baseline_bad_inputs_rc2_no_traceback(self):
        good_md, _gj, _cp = self._baseline_fixtures()
        rc1, _o, e1 = run_main([good_md, "--checks", "baseline", "--baseline", os.path.join(self.dir, "nope.json"), "--lang", "en"])
        self.assertEqual(rc1, 2)
        self.assertNotIn("Traceback", e1)
        bad_j = self._write("broken_baseline.json", "{not valid json")
        rc2, _o2, e2 = run_main([good_md, "--checks", "baseline", "--baseline", bad_j, "--lang", "en"])
        self.assertEqual(rc2, 2)
        self.assertNotIn("Traceback", e2)
        wrong_sch = self._write("wrong_schema.json", json.dumps({"schema": "other/v9", "items": []}))
        self.assertEqual(run_main([good_md, "--checks", "baseline", "--baseline", wrong_sch])[0], 2)

if __name__ == "__main__":
    unittest.main(verbosity=2)
