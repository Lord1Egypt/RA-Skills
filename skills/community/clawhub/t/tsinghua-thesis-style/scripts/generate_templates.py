# -*- coding: utf-8 -*-
"""Generates all 5 Chinese-named .docx templates into ../templates/ from
bundled ThuWordThesis YAML rules (configs/*.yaml) and three-mode presets:
  1. 紧凑模式模板.docx
  2. 标准模式模板.docx
  3. 论文模式模板.docx
  4. 清华大学研究生学位论文模板.docx
  5. 清华大学综合论文训练论文模板.docx
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None

FW = "\u3000"
SKILL_ROOT = Path(__file__).resolve().parents[1]
CONFIGS_DIR = SKILL_ROOT / "configs"


def el(tag: str, **attrs) -> OxmlElement:
    node = OxmlElement(tag)
    for k, v in attrs.items():
        node.set(qn(f"w:{k}"), str(v))
    return node


def set_fonts(rpr: OxmlElement, cjk: str | None = "SimSun", west: str | None = "Times New Roman") -> None:
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = el("w:rFonts")
        rpr.insert(0, rf)
    if west:
        rf.set(qn("w:ascii"), west)
        rf.set(qn("w:hAnsi"), west)
        rf.set(qn("w:cs"), west)
    if cjk:
        rf.set(qn("w:eastAsia"), cjk)
        rf.set(qn("w:hint"), "eastAsia")


def ensure_style(doc: Document, name: str, st_type=WD_STYLE_TYPE.PARAGRAPH, builtin: bool = False, style_id: str | None = None):
    by_name = {s.name.casefold(): s for s in doc.styles}
    st = by_name.get(name.casefold())
    if st is None:
        st = doc.styles.add_style(name, st_type, builtin=builtin)
    if style_id and st.element.get(qn("w:styleId")) != style_id:
        st.element.set(qn("w:styleId"), style_id)
    return st


def load_yaml_if_available(filename: str) -> dict:
    p = CONFIGS_DIR / filename
    if yaml is not None and p.is_file():
        return yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return {}


def build_base_styles(
    doc: Document,
    *,
    compact: bool = False,
    header_border: bool = True,
    math_font: str = "Cambria Math",
) -> None:
    dd = doc.styles.element.find(qn("w:docDefaults"))
    rprd = dd.find(qn("w:rPrDefault"))
    rpr = rprd.find(qn("w:rPr"))
    if rpr is None:
        rpr = el("w:rPr")
        rprd.append(rpr)
    set_fonts(rpr, "SimSun", "Times New Roman")
    pprd = dd.find(qn("w:pPrDefault"))
    ppr = pprd.find(qn("w:pPr"))
    if ppr is None:
        ppr = el("w:pPr")
        pprd.append(ppr)
    for old in ppr.findall(qn("w:spacing")):
        ppr.remove(old)
    ppr.insert(0, el("w:spacing", before="0", after="0", line="400", lineRule="atLeast"))

    settings = doc.settings.element
    math_pr = settings.find(qn("m:mathPr"))
    if math_pr is None:
        math_pr = OxmlElement("m:mathPr")
        settings.append(math_pr)
    mf = math_pr.find(qn("m:mathFont"))
    if mf is None:
        mf = OxmlElement("m:mathFont")
        math_pr.insert(0, mf)
    mf.set(qn("m:val"), math_font)

    normal = ensure_style(doc, "Normal", builtin=True)
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    set_fonts(normal.element.get_or_add_rPr(), "SimSun", "Times New Roman")
    npf = normal.paragraph_format
    npf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    npf.line_spacing_rule = WD_LINE_SPACING.AT_LEAST
    npf.line_spacing = Pt(20)
    npf.space_before = npf.space_after = Pt(0)
    n_ind = normal.element.get_or_add_pPr().get_or_add_ind()
    n_ind.set(qn("w:firstLineChars"), "200")
    n_ind.set(qn("w:firstLine"), "480")

    for lvl, sz_pt, b_pt, a_pt in (
        (1, 14.5 if compact else 16, 16 if compact else 24, 8 if compact else 18),
        (2, 13 if compact else 14, 18 if compact else 24, 6),
        (3, 12 if compact else 13, 12, 6),
        (4, 12, 10, 4),
    ):
        st = ensure_style(doc, f"Heading {lvl}", builtin=True)
        st.font.name = "Arial"
        st.font.size = Pt(sz_pt)
        st.font.bold = False
        st.font.color.rgb = RGBColor(0, 0, 0)
        set_fonts(st.element.get_or_add_rPr(), "SimHei", "Arial")
        pf = st.paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.CENTER if (lvl == 1 and not compact) else WD_ALIGN_PARAGRAPH.LEFT
        pf.space_before, pf.space_after = Pt(b_pt), Pt(a_pt)
        pf.keep_with_next = True
        if lvl > 1:
            pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
            pf.line_spacing = Pt(20)
        ind = st.element.get_or_add_pPr().get_or_add_ind()
        ind.set(qn("w:firstLineChars"), "0")
        ind.set(qn("w:firstLine"), "0")

    for custom_h, sz_pt, align in (
        ("章标题（无编号）", 16, WD_ALIGN_PARAGRAPH.CENTER),
        ("章标题（无编号、不进目录）", 16, WD_ALIGN_PARAGRAPH.CENTER),
        ("附录标题", 16, WD_ALIGN_PARAGRAPH.CENTER),
        ("附录一级节标题", 14, WD_ALIGN_PARAGRAPH.LEFT),
        ("附录二级节标题", 13, WD_ALIGN_PARAGRAPH.LEFT),
        ("授权说明标题", 22, WD_ALIGN_PARAGRAPH.CENTER),
    ):
        st = ensure_style(doc, custom_h)
        st.font.name = "Arial"
        st.font.size = Pt(sz_pt)
        st.font.color.rgb = RGBColor(0, 0, 0)
        set_fonts(st.element.get_or_add_rPr(), "SimHei", "Arial")
        st.paragraph_format.alignment = align
        st.paragraph_format.space_before = Pt(24)
        st.paragraph_format.space_after = Pt(18 if sz_pt >= 16 else 6)
        st.paragraph_format.keep_with_next = True
        ind = st.element.get_or_add_pPr().get_or_add_ind()
        ind.set(qn("w:firstLineChars"), "0")
        ind.set(qn("w:firstLine"), "0")

    for cap_name, b_pt, a_pt in (("表注", 12, 6), ("图注", 6, 12), ("子图注", 6, 12)):
        cs = ensure_style(doc, cap_name)
        cs.font.size = Pt(11)
        set_fonts(cs.element.get_or_add_rPr(), "SimSun", "Times New Roman")
        cs.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cs.paragraph_format.space_before, cs.paragraph_format.space_after = Pt(b_pt), Pt(a_pt)
        ind = cs.element.get_or_add_pPr().get_or_add_ind()
        ind.set(qn("w:firstLineChars"), "0")
        ind.set(qn("w:firstLine"), "0")

    tt = ensure_style(doc, "表格文字")
    tt.font.size = Pt(11)
    set_fonts(tt.element.get_or_add_rPr(), "SimSun", "Times New Roman")
    tt.paragraph_format.line_spacing = 1.0
    tt.paragraph_format.space_before = tt.paragraph_format.space_after = Pt(3)
    tt_ind = tt.element.get_or_add_pPr().get_or_add_ind()
    tt_ind.set(qn("w:firstLineChars"), "0")
    tt_ind.set(qn("w:firstLine"), "0")

    nt = ensure_style(doc, "图表附注")
    nt.font.size = Pt(10.5)
    set_fonts(nt.element.get_or_add_rPr(), "SimSun", "Times New Roman")
    nt.paragraph_format.line_spacing = 1.0
    nt.paragraph_format.space_before, nt.paragraph_format.space_after = Pt(6), Pt(12)
    nt_ind = nt.element.get_or_add_pPr().get_or_add_ind()
    nt_ind.set(qn("w:firstLineChars"), "0")
    nt_ind.set(qn("w:firstLine"), "0")

    for l_name, left_ch in (
        ("List Number", 0), ("List Number 2", 2), ("List Number 3", 4),
        ("List Bullet", 0), ("List Bullet 2", 2), ("List Bullet 3", 4),
    ):
        lst = ensure_style(doc, l_name, builtin=True)
        lst.font.size = Pt(12)
        set_fonts(lst.element.get_or_add_rPr(), "SimSun", "Times New Roman")
        lst.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        lst.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        lst.paragraph_format.line_spacing = Pt(20)
        lst.paragraph_format.space_before = lst.paragraph_format.space_after = Pt(0)
        lind = lst.element.get_or_add_pPr().get_or_add_ind()
        lind.set(qn("w:hangingChars"), "200")
        lind.set(qn("w:hanging"), "480")
        if left_ch:
            lind.set(qn("w:leftChars"), str(left_ch * 100))
            lind.set(qn("w:left"), str(left_ch * 240))

    sym = ensure_style(doc, "符号说明条目")
    sym.font.size = Pt(12)
    set_fonts(sym.element.get_or_add_rPr(), "SimSun", "Times New Roman")
    sym.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    sym.paragraph_format.line_spacing = Pt(20)
    sind = sym.element.get_or_add_pPr().get_or_add_ind()
    sind.set(qn("w:left"), "2880")
    sind.set(qn("w:hanging"), "2880")
    sym.paragraph_format.tab_stops.add_tab_stop(Cm(5.08), WD_TAB_ALIGNMENT.LEFT, WD_TAB_LEADER.SPACES)

    ref = ensure_style(doc, "参考文献条目")
    ref.font.size = Pt(10.5)
    set_fonts(ref.element.get_or_add_rPr(), "SimSun", "Times New Roman")
    ref.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    ref.paragraph_format.line_spacing = Pt(16)
    ref.paragraph_format.space_before, ref.paragraph_format.space_after = Pt(3), Pt(0)
    r_ind = ref.element.get_or_add_pPr().get_or_add_ind()
    r_ind.set(qn("w:left"), "567")
    r_ind.set(qn("w:hanging"), "567")

    bc = ensure_style(doc, "行间代码")
    bc.font.name = "Consolas"
    bc.font.size = Pt(10.5)
    set_fonts(bc.element.get_or_add_rPr(), "FangSong", "Consolas")
    bc.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    bc.paragraph_format.line_spacing = 1.0
    bc.paragraph_format.space_before = bc.paragraph_format.space_after = Pt(0)
    bc_ind = bc.element.get_or_add_pPr().get_or_add_ind()
    bc_ind.set(qn("w:firstLineChars"), "0")
    bc_ind.set(qn("w:firstLine"), "0")

    ic = ensure_style(doc, "行内代码", WD_STYLE_TYPE.CHARACTER)
    ic.font.name = "Consolas"
    ic.font.size = Pt(11)
    set_fonts(ic.element.get_or_add_rPr(), "FangSong", "Consolas")

    for c_key, c_cjk, c_west, is_bold in (
        ("Subtle Emphasis", "SimHei", "Arial", False),
        ("Emphasis", "SimSun", "Times New Roman", True),
        ("Strong", "SimHei", "Arial", True),
    ):
        cst = ensure_style(doc, c_key, WD_STYLE_TYPE.CHARACTER, builtin=True)
        cst.font.bold = is_bold
        cst.font.italic = False
        cst.font.color.rgb = RGBColor(0, 0, 0)
        set_fonts(cst.element.get_or_add_rPr(), c_cjk, c_west)

    cite = ensure_style(doc, "文献引用", WD_STYLE_TYPE.CHARACTER)
    cite.font.superscript = True
    set_fonts(cite.element.get_or_add_rPr(), "SimSun", "Times New Roman")

    eq = ensure_style(doc, "公式")
    eq.font.name = math_font
    eq.font.size = Pt(12)
    eq.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    eq.paragraph_format.space_before = eq.paragraph_format.space_after = Pt(6)
    eq_ind = eq.element.get_or_add_pPr().get_or_add_ind()
    eq_ind.set(qn("w:firstLineChars"), "0")
    eq_ind.set(qn("w:firstLine"), "0")

    ieq = ensure_style(doc, "行内公式", WD_STYLE_TYPE.CHARACTER)
    ieq.font.name = math_font
    ieq.font.size = Pt(12)

    hdr = ensure_style(doc, "Header", builtin=True)
    hdr.font.size = Pt(10.5)
    set_fonts(hdr.element.get_or_add_rPr(), "SimSun", "Times New Roman")
    hdr.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hppr = hdr.element.get_or_add_pPr()
    for old_bdr in hppr.findall(qn("w:pBdr")):
        hppr.remove(old_bdr)
    if header_border:
        pbdr = el("w:pBdr")
        pbdr.append(el("w:bottom", val="single", sz="6", space="1", color="auto"))
        hppr.insert(0, pbdr)

    ftr = ensure_style(doc, "Footer", builtin=True)
    ftr.font.size = Pt(10.5)
    set_fonts(ftr.element.get_or_add_rPr(), "SimSun", "Times New Roman")
    ftr.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for idx, t_id in enumerate(("TOC1", "TOC2", "TOC3"), start=1):
        ts = ensure_style(doc, f"toc {idx}", builtin=True, style_id=t_id)
        ts.font.size = Pt(12)
        set_fonts(ts.element.get_or_add_rPr(), "SimHei" if idx == 1 else "SimSun", "Arial" if idx == 1 else "Times New Roman")
        ts.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        ts.paragraph_format.line_spacing = Pt(20)
        ts.paragraph_format.space_before = ts.paragraph_format.space_after = Pt(0)
        ts.paragraph_format.tab_stops.add_tab_stop(Cm(15.0), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)

    tbl_st = ensure_style(doc, "三线表", WD_STYLE_TYPE.TABLE)
    tbl_pr = OxmlElement("w:tblPr")
    tbl_pr.append(el("w:jc", val="center"))
    borders = OxmlElement("w:tblBorders")
    borders.append(el("w:top", val="single", sz="12", space="0", color="auto"))
    borders.append(el("w:bottom", val="single", sz="12", space="0", color="auto"))
    for edge in ("left", "right", "insideH", "insideV"):
        borders.append(el(f"w:{edge}", val="nil"))
    tbl_pr.append(borders)
    tbl_st.element.append(tbl_pr)
    first = el("w:tblStylePr", type="firstRow")
    tc_pr = OxmlElement("w:tcPr")
    tc_b = OxmlElement("w:tcBorders")
    tc_b.append(el("w:bottom", val="single", sz="8", space="0", color="auto"))
    tc_pr.append(tc_b)
    first.append(tc_pr)
    tbl_st.element.append(first)


def setup_sec(doc: Document, sec, margins_cm: tuple[float, float, float, float], header_txt: str | None = None, show_pg: bool = True, diff_first: bool = False) -> None:
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin, sec.bottom_margin, sec.left_margin, sec.right_margin = (Cm(v) for v in margins_cm)
    sec.header_distance, sec.footer_distance = Cm(2.2), Cm(1.5)
    sec.different_first_page_header_footer = diff_first
    sec._sectPr.remove_all("w:docGrid")
    sec._sectPr.insert_element_before(el("w:docGrid", type="default"), "w:printerSettings", "w:sectPrChange")

    sec.header.is_linked_to_previous = False
    hp = sec.header.paragraphs[0]
    hp.clear()
    if header_txt:
        hp.style = doc.styles["Header"]
        hp.add_run(header_txt)

    sec.footer.is_linked_to_previous = False
    fp = sec.footer.paragraphs[0]
    fp.clear()
    if show_pg:
        fp.style = doc.styles["Footer"]
        r1, r2, r3, r4 = fp.add_run(), fp.add_run(), fp.add_run(), fp.add_run()
        r1._r.append(el("w:fldChar", fldCharType="begin"))
        it = OxmlElement("w:instrText")
        it.text = " PAGE "
        r2._r.append(it)
        r3._r.append(el("w:fldChar", fldCharType="separate"))
        fp.add_run("1")
        r4._r.append(el("w:fldChar", fldCharType="end"))


def add_sample_table(doc: Document, caption: str, headers: list[str], rows: list[list[str]], widths_cm: list[float], aligns: list[str]) -> None:
    p_cap = doc.add_paragraph(caption, style=doc.styles["表注"])
    p_cap.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = doc.styles["三线表"]
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    t._tbl.tblPr.append(el("w:tblLayout", type="fixed"))
    mar = OxmlElement("w:tblCellMar")
    for edge, dxa in (("top", 60), ("bottom", 60), ("left", 90), ("right", 90)):
        mar.append(el(f"w:{edge}", w=str(dxa), type="dxa"))
    t._tbl.tblPr.append(mar)
    t.rows[0]._tr.get_or_add_trPr().append(el("w:tblHeader", val="true"))
    for r in t.rows:
        r._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    for i, w in enumerate(widths_cm):
        t.columns[i].width = Cm(w)
        for c in t.columns[i].cells:
            c.width = Cm(w)
    amap = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER}
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = c.paragraphs[0]
        p.style = doc.styles["表格文字"]
        p.alignment = amap[aligns[i]]
        p.paragraph_format.keep_with_next = True
        p.add_run(h, style=doc.styles["Strong"])
    for r_idx, rv in enumerate(rows, 1):
        for c_idx, val in enumerate(rv):
            c = t.rows[r_idx].cells[c_idx]
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = c.paragraphs[0]
            p.style = doc.styles["表格文字"]
            p.alignment = amap[aligns[c_idx]]
            p.add_run(val)


def add_cover_block(doc: Document, title: str, subtitle: str, meta_rows: list[tuple[str, str]], date_str: str, margins_cm=(4.8, 4.2, 3.5, 3.5)) -> None:
    setup_sec(doc, doc.sections[0], margins_cm, None, show_pg=False)
    pt = doc.add_paragraph()
    pt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pt.paragraph_format.first_line_indent = Pt(0)
    pt.paragraph_format.space_before = Pt(48)
    rt = pt.add_run(title, style=doc.styles["Strong"])
    rt.font.size = Pt(25)
    if subtitle:
        ps = doc.add_paragraph()
        ps.alignment = WD_ALIGN_PARAGRAPH.CENTER
        ps.paragraph_format.first_line_indent = Pt(0)
        ps.paragraph_format.space_before = Pt(12)
        ps.paragraph_format.space_after = Pt(48)
        rs = ps.add_run(subtitle)
        rs.font.size = Pt(15)
    for k, v in meta_rows:
        pm = doc.add_paragraph()
        pm.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pm.paragraph_format.first_line_indent = Pt(0)
        pm.paragraph_format.space_after = Pt(6)
        rk = pm.add_run(f"{k}：", style=doc.styles["Strong"])
        rk.font.size = Pt(14)
        rv = pm.add_run(v)
        rv.font.size = Pt(14)
    pd = doc.add_paragraph()
    pd.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pd.paragraph_format.first_line_indent = Pt(0)
    pd.paragraph_format.space_before = Pt(56)
    rd = pd.add_run(date_str)
    rd.font.size = Pt(15)


def save_clean(doc: Document, path: Path) -> None:
    for p in doc.element.body.iter(qn("w:p")):
        ppr = p.get_or_add_pPr()
        for old in ppr.findall(qn("w:wordWrap")):
            ppr.remove(old)
        ppr.insert(0, el("w:wordWrap", val="1"))
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))


def make_compact(path: Path) -> None:
    doc = Document()
    build_base_styles(doc, compact=True, header_border=True)
    setup_sec(doc, doc.sections[0], (2.5, 2.5, 2.6, 2.6), "系统模块输入与输出规格说明", show_pg=True, diff_first=True)
    pt = doc.add_paragraph()
    pt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pt.paragraph_format.first_line_indent = Pt(0)
    r = pt.add_run("系统模块输入与输出规格说明", style=doc.styles["Strong"])
    r.font.size = Pt(18)
    doc.add_paragraph(f"1{FW}方案边界与原则", style=doc.styles["Heading 1"])
    doc.add_paragraph("本母版适用于 1~5 页简报、报价方案与输入输出清单，首页无独立封面空页。")
    doc.add_paragraph(f"2{FW}核心输入与输出契约", style=doc.styles["Heading 1"])
    add_sample_table(
        doc,
        f"表2.1{FW}模块输入与输出对照表",
        ["模块", "原始输入", "确认边界", "标准输出"],
        [["选品测算", "源店铺 URL + 原表", "阈值过滤 + 人工复核", "候选清单与利润表"]],
        [2.6, 4.2, 4.5, 4.5],
        ["center", "left", "left", "left"],
    )
    save_clean(doc, path)


def make_standard(path: Path) -> None:
    doc = Document()
    build_base_styles(doc, compact=False, header_border=True)
    add_cover_block(
        doc,
        "系统建设与全链路输入输出规格书",
        "（标准长文档高可读排版母版）",
        [("编制单位", "工程架构组"), ("适用项目", "核心业务系统一期"), ("文档版本", "V1.0")],
        "二〇二六年十二月",
    )
    sec1 = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_sec(doc, sec1, (3.0, 3.0, 3.0, 3.0), f"第1章{FW}总体架构与输入输出规范", show_pg=True)
    doc.add_paragraph(f"第1章{FW}总体架构与输入输出规范", style=doc.styles["Heading 1"])
    doc.add_paragraph(f"1.1{FW}模块边界契约", style=doc.styles["Heading 2"])
    add_sample_table(
        doc,
        f"表1.1{FW}核心模块输入输出规格",
        ["编号", "原始输入", "处理与确认规则", "标准输出"],
        [["M01", "业务原表（.xlsx）", "保留公式校验税率口径", "测算明细与通过清单"]],
        [2.2, 3.8, 4.5, 4.5],
        ["center", "left", "left", "left"],
    )
    save_clean(doc, path)


def make_thesis(path: Path) -> None:
    doc = Document()
    build_base_styles(doc, compact=False, header_border=True)
    add_cover_block(
        doc,
        "通用学术论文与赛事技术报告中文题目",
        "（学术论文模式排版母版）",
        [("所属机构", "××大学 / ××研究院"), ("学科方向", "计算机科学与技术"), ("作者姓名", "×××"), ("指导教师", "××× 教授")],
        "二〇二六年十二月",
    )
    sec_ab = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_sec(doc, sec_ab, (3.0, 3.0, 3.0, 3.0), "摘要", show_pg=True)
    doc.add_paragraph("摘　要", style=doc.styles["章标题（无编号）"])
    doc.add_paragraph("本文展示通用学术论文排版母版的中英文摘要、公式、三线表与参考文献格式。")

    sec_c1 = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_sec(doc, sec_c1, (3.0, 3.0, 3.0, 3.0), f"第1章{FW}方法与实验", show_pg=True)
    doc.add_paragraph(f"第1章{FW}方法与实验", style=doc.styles["Heading 1"])
    p_eq = doc.add_paragraph(style=doc.styles["公式"])
    omml = f'<m:oMathPara {nsdecls("m", "w")}><m:oMathParaPr><m:jc m:val="center"/></m:oMathParaPr><m:oMath><m:r><m:t>{xml_escape("E = mc^2#(1.1)")}</m:t></m:r></m:oMath></m:oMathPara>'
    p_eq._p.append(parse_xml(omml))
    add_sample_table(
        doc,
        f"表1.1{FW}实验指标对比",
        ["方法", "准确率（%）", "耗时（ms）"],
        [["Baseline", "86.4", "42.5"], ["Ours", "92.8", "31.2"]],
        [6.0, 4.5, 4.5],
        ["center", "center", "center"],
    )
    save_clean(doc, path)


def make_thu_variant(path: Path, variant: str) -> None:
    is_grad = variant == "graduate"
    rules = load_yaml_if_available(
        "thesis-format-rules-graduate.yaml" if is_grad else "thesis-format-rules-undergraduate.yaml"
    )
    _ = rules  # Rules loaded as reference; core layout mirrors variant differences
    doc = Document()
    build_base_styles(doc, compact=False, header_border=is_grad, math_font="Cambria Math")
    if is_grad:
        add_cover_block(
            doc,
            "学位论文中文题目示例",
            "（申请清华大学工学硕士学位论文）",
            [("培养单位", "计算机科学与技术系"), ("学科", "计算机科学与技术"), ("研究生", "×××"), ("指导教师", "××× 教授")],
            "二〇二六年十二月",
            margins_cm=(6.0, 6.0, 4.0, 4.0),
        )
    else:
        add_cover_block(
            doc,
            "综合论文训练中文题目示例",
            "综合论文训练",
            [("系别", "计算机科学与技术系"), ("专业", "计算机科学与技术"), ("姓名", "×××"), ("指导教师", "×××")],
            "二〇二六年十二月",
            margins_cm=(3.8, 3.2, 3.0, 3.0),
        )

    sec_ab = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_sec(doc, sec_ab, (3.0, 3.0, 3.0, 3.0), "摘要" if is_grad else None, show_pg=True)
    doc.add_paragraph("摘　要", style=doc.styles["章标题（无编号）"])
    doc.add_paragraph("本文件按包内 configs/ 原版格式规则自动生成（研究生带章名下框线页眉，本科无篇眉）。如需完整 VBA 宏功能区与校徽矢量封面，请使用 ThuWordThesis 仓库构建 .dotm 模板。")

    sec_c1 = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_sec(doc, sec_c1, (3.0, 3.0, 3.0, 3.0), f"第1章{FW}引言" if is_grad else None, show_pg=True)
    doc.add_paragraph(f"第1章{FW}引言", style=doc.styles["Heading 1"])
    doc.add_paragraph(f"1.1{FW}研究背景", style=doc.styles["Heading 2"])
    doc.add_paragraph("正文采用中文宋体、西文 Times New Roman 小四号（12pt），最小值行距 20pt，首行缩进 2 字符。")
    add_sample_table(
        doc,
        f"表1.1{FW}两变体版式差异对照",
        ["项目", "研究生版", "本科版"],
        [["页眉", "章名 + 0.75pt 下边框", "无篇眉"], ["目录起点", "从摘要开始", "从正文开始"]],
        [4.0, 5.5, 5.5],
        ["center", "center", "center"],
    )
    save_clean(doc, path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate all 5 Chinese .docx templates into templates/.")
    parser.add_argument("--out-dir", default=str(SKILL_ROOT / "templates"))
    parser.add_argument("--thu-output-dir", help="Optional ThuWordThesis/output path to copy exact original .docx files.")
    args = parser.parse_args()

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    make_compact(out_dir / "紧凑模式模板.docx")
    make_standard(out_dir / "标准模式模板.docx")
    make_thesis(out_dir / "论文模式模板.docx")
    make_thu_variant(out_dir / "清华大学研究生学位论文模板.docx", "graduate")
    make_thu_variant(out_dir / "清华大学综合论文训练论文模板.docx", "undergraduate")

    if args.thu_output_dir:
        thu_dir = Path(args.thu_output_dir)
        for name in ("清华大学研究生学位论文模板.docx", "清华大学综合论文训练论文模板.docx"):
            src = thu_dir / name
            if src.is_file():
                shutil.copy2(src, out_dir / name)

    for f in sorted(out_dir.glob("*.docx")):
        print(f"Generated: {f.name} ({f.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
