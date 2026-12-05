# Python (`python-docx`) 调库指南（优先加载内置母版）

安装依赖：`pip install python-docx`

## 1. 首选方式：直接加载 `templates/*.docx` 中文母版（零底层样式代码）

本技能 `templates/` 目录已内置调好全部 200+ 样式与多级自动编号的 `.docx` 母版：
- `紧凑模式模板.docx`（版心宽 `15.8 cm`，`1 / 1.1 / 1.1.1` 自动编号）
- `标准模式模板.docx`（版心宽 `15.0 cm`，封面 + 摘要/目录 + `第1章 / 1.1 / 1.1.1` 分章编号）
- `论文模式模板.docx`（版心宽 `15.0 cm`，通用论文全套前后置部件）
- `清华大学研究生学位论文模板.docx` / `清华大学综合论文训练论文模板.docx`（清华原版）

加载 `紧凑模式模板.docx` 清空示例正文后直接套内置样式写入：

```python
from pathlib import Path
from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


def el(tag: str, **attrs) -> OxmlElement:
    node = OxmlElement(tag)
    for k, v in attrs.items():
        node.set(qn(f"w:{k}"), str(v))
    return node


def load_clean_template(template_path: str | Path) -> Document:
    doc = Document(str(template_path))
    body = doc.element.body
    for child in list(body):
        if child.tag != qn("w:sectPr"):
            body.remove(child)
    return doc


def add_tpl_three_line_table(
    doc: Document,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
    widths_cm: list[float],
    aligns: list[str] | None = None,
    note: str = "",
):
    if caption:
        p_cap = doc.add_paragraph(style=doc.styles["表注"])
        p_cap.paragraph_format.keep_with_next = True
        p_cap.add_run(caption)

    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = doc.styles["三线表"]
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False

    tbl_pr = t._tbl.tblPr
    for old in tbl_pr.findall(qn("w:tblLayout")):
        tbl_pr.remove(old)
    tbl_pr.append(el("w:tblLayout", type="fixed"))
    mar = OxmlElement("w:tblCellMar")
    for edge, dxa in (("top", 60), ("bottom", 60), ("left", 90), ("right", 90)):
        mar.append(el(f"w:{edge}", w=str(dxa), type="dxa"))
    tbl_pr.append(mar)

    t.rows[0]._tr.get_or_add_trPr().append(el("w:tblHeader", val="true"))
    for row in t.rows:
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))

    for c_idx, w in enumerate(widths_cm):
        t.columns[c_idx].width = Cm(w)
        for cell in t.columns[c_idx].cells:
            cell.width = Cm(w)

    al_map = {"left": WD_ALIGN_PARAGRAPH.LEFT, "center": WD_ALIGN_PARAGRAPH.CENTER, "right": WD_ALIGN_PARAGRAPH.RIGHT}
    resolved = aligns or ["center"] + ["left"] * (len(headers) - 1)

    for c_idx, h_txt in enumerate(headers):
        cell = t.rows[0].cells[c_idx]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.style = doc.styles["表格文字"]
        p.alignment = al_map[resolved[c_idx]]
        p.paragraph_format.keep_with_next = True
        p.add_run(h_txt, style=doc.styles["Strong"])

    for r_idx, row_vals in enumerate(rows, start=1):
        for c_idx, val in enumerate(row_vals):
            cell = t.rows[r_idx].cells[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.style = doc.styles["表格文字"]
            p.alignment = al_map[resolved[c_idx]]
            p.add_run(str(val))

    if note:
        doc.add_paragraph(note, style=doc.styles["图表附注"])
    return t


def save_with_word_wrap(doc: Document, output_path: str | Path) -> None:
    for p in doc.element.body.iter(qn("w:p")):
        ppr = p.get_or_add_pPr()
        for old in ppr.findall(qn("w:wordWrap")):
            ppr.remove(old)
        ppr.insert(0, el("w:wordWrap", val="1"))
    doc.save(str(output_path))
```

常用内置样式直接调用速查（无需手动拼编号前导词）：
- `doc.add_paragraph("总体边界", style="Heading 1")`
- `doc.add_paragraph("输入输出契约", style="Heading 2")`
- `doc.add_paragraph("正文内容自动首行缩进两字符。")`
- `doc.add_paragraph("一级无序条目", style="List Bullet")`
- `doc.add_paragraph("一级有序步骤", style="List Number")`
- `doc.add_paragraph("SELECT * FROM orders;", style="行间代码")`
- `doc.add_paragraph("文献条目文本", style="参考文献条目")`

---

## 2. 兜底方式：无母版文件时从零初始化 `Document()`

```python
from docx.enum.text import WD_LINE_SPACING
from docx.shared import RGBColor


def set_fonts(rpr: OxmlElement, cjk: str = "SimSun", west: str = "Times New Roman") -> None:
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = el("w:rFonts")
        rpr.insert(0, rf)
    rf.set(qn("w:ascii"), west)
    rf.set(qn("w:hAnsi"), west)
    rf.set(qn("w:cs"), west)
    rf.set(qn("w:eastAsia"), cjk)
    rf.set(qn("w:hint"), "eastAsia")


def init_readable_doc_from_scratch(compact: bool = False) -> Document:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    m = (2.5, 2.5, 2.6, 2.6) if compact else (3.0, 3.0, 3.0, 3.0)
    sec.top_margin, sec.bottom_margin, sec.left_margin, sec.right_margin = (Cm(x) for x in m)
    sec.header_distance, sec.footer_distance = Cm(1.8 if compact else 2.2), Cm(1.5)
    sec._sectPr.remove_all("w:docGrid")
    sec._sectPr.insert_element_before(el("w:docGrid", type="default"), "w:printerSettings", "w:sectPrChange")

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

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    set_fonts(normal.element.get_or_add_rPr(), "SimSun", "Times New Roman")
    npf = normal.paragraph_format
    npf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    npf.line_spacing_rule = WD_LINE_SPACING.AT_LEAST
    npf.line_spacing = Pt(20)
    npf.space_before = npf.space_after = Pt(0)
    ind = normal.element.get_or_add_pPr().get_or_add_ind()
    ind.set(qn("w:firstLineChars"), "200")
    ind.set(qn("w:firstLine"), "480")

    for lvl, size_pt, before_pt, after_pt in ((1, 16, 24, 18), (2, 14, 20, 6), (3, 13, 12, 6)):
        st = doc.styles[f"Heading {lvl}"]
        st.font.name = "Arial"
        st.font.size = Pt(size_pt)
        st.font.bold = False
        st.font.color.rgb = RGBColor(0, 0, 0)
        set_fonts(st.element.get_or_add_rPr(), "SimHei", "Arial")
        pf = st.paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.CENTER if (lvl == 1 and not compact) else WD_ALIGN_PARAGRAPH.LEFT
        pf.space_before, pf.space_after = Pt(before_pt), Pt(after_pt)
        pf.keep_with_next = True
        h_ind = st.element.get_or_add_pPr().get_or_add_ind()
        h_ind.set(qn("w:firstLineChars"), "0")
        h_ind.set(qn("w:firstLine"), "0")

    return doc
```
