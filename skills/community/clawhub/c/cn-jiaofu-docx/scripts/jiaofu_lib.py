# -*- coding: utf-8 -*-
"""jiaofu_lib — 高质感中文教辅 docx 渲染库

与 `cn-jiaofu-docx` skill 配套使用。本模块封装了中文教辅手册所需的全部版式原语：
字体 / 颜色 / 标题 / 正文 / 4 种语义色块 / 表格（带竖向合并）/ 页眉页脚 / 封面 /
使用说明页 / 目录域。所有中文文档请直接 import 本模块，不要自己重新发明。

依赖：python-docx（1.1+）。安装：
    C:\\Users\\<用户名>\\.workbuddy\\binaries\\python\\envs\\default\\Scripts\\pip install python-docx
"""
import re
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

__all__ = [
    'COLORS', 'FONTS', 'SECTION_MARGINS', 'CONTENT_WIDTH_CM',
    'new_doc', 'set_core_props',
    'set_run_font', 'rich',
    'first_line_chars', 'para_shade', 'para_left_bar', 'para_border_bottom',
    'shade_cell', 'set_table_borders', 'set_cell_margins',
    'fixed_layout', 'repeat_header', 'add_field',
    'spacer', 'body', 'li', 'bar_block',
    'h1', 'h2', 'h3',
    'callout', 'problem_box', 'model_box', 'answer_box',
    'make_table',
    'cover', 'configure_section', 'setup_header_footer',
    'usage_page', 'toc_page',
    'add_module_break', 'page_break',
]

# ============================================================
# 常量
# ============================================================

COLORS = {
    'navy':          RGBColor(0x1F, 0x4E, 0x79),
    'steel':         RGBColor(0x2E, 0x5B, 0x9F),
    'red':           RGBColor(0xC0, 0x00, 0x00),
    'grey':          RGBColor(0x59, 0x59, 0x59),
    'dark':          RGBColor(0x26, 0x26, 0x26),
    'white':         RGBColor(0xFF, 0xFF, 0xFF),
    'amber_t':       RGBColor(0x9C, 0x6A, 0x00),
    'green_t':       RGBColor(0x1E, 0x6B, 0x33),
    'blue_t':        RGBColor(0x1F, 0x4E, 0x79),
    'answer_t':      RGBColor(0x40, 0x40, 0x40),
    'amber_fill':    'FFF8E1', 'amber_border':  'E8B84B',
    'green_fill':    'E8F5E9', 'green_border':  'A9D8B5',
    'grey_fill':     'F2F2F2', 'grey_border':   'BFBFBF',
    'info_fill':     'EEF3FA', 'info_border':   '8FAADC',
    'map_fill':      'F7F9FC', 'map_border':    'B4C7E7',
    'zebra':         'EDF2F9',
    'shade_bar':     'F3F6FB',  # 反思追问左竖栏底色
}

FONTS = {'hei': '黑体', 'song': '宋体', 'kai': '楷体', 'latin': 'Times New Roman'}

SECTION_MARGINS = dict(top=2.3, bottom=2.0, left=2.5, right=2.2,
                        header=1.2, footer=1.0)  # 全部 cm

CONTENT_WIDTH_CM = 16.3  # A4 - left 2.5 - right 2.2


# ============================================================
# 字体与底层工具
# ============================================================

def set_run_font(run, east=FONTS['song'], size=10.5, bold=False,
                 color=None, italic=False, latin=FONTS['latin']):
    """设置 run 字体。中文文档必须走此函数。"""
    run.font.name = latin
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rpr.get_or_add_rFonts().set(qn('w:eastAsia'), east)


def rich(p, text, east=FONTS['song'], size=10.5,
         color=COLORS['dark'], bold_color=None):
    """在段落 p 内追加 rich text，解析 **加粗** 内联标记。"""
    for part in re.split(r'(\*\*.+?\*\*)', text):
        if not part:
            continue
        if part.startswith('**') and part.endswith('**'):
            r = p.add_run(part[2:-2])
            set_run_font(r, east, size, True, bold_color or color)
        else:
            r = p.add_run(part)
            set_run_font(r, east, size, False, color)


def first_line_chars(p, chars=200, twips='420'):
    """首行缩进 N 个字符（按当前字号宽度）。中文 2 字符用 chars=200。"""
    pPr = p._p.get_or_add_pPr()
    ind = pPr.find(qn('w:ind'))
    if ind is None:
        ind = OxmlElement('w:ind')
        pPr.append(ind)
    ind.set(qn('w:firstLineChars'), str(chars))
    ind.set(qn('w:firstLine'), twips)


def para_shade(p, fill):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:fill'), fill)
    pPr.append(shd)


def para_left_bar(p, color='2E5B9F', sz='18', space='8'):
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    left = OxmlElement('w:left')
    left.set(qn('w:val'), 'single')
    left.set(qn('w:sz'), sz)
    left.set(qn('w:space'), space)
    left.set(qn('w:color'), color)
    pBdr.append(left)
    pPr.append(pBdr)


def para_border_bottom(p, color='1F4E79', sz='12', space='4'):
    pPr = p._p.get_or_add_pPr()
    pBdr = pPr.find(qn('w:pBdr'))
    if pBdr is None:
        pBdr = OxmlElement('w:pBdr')
        pPr.append(pBdr)
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), sz)
    bottom.set(qn('w:space'), space)
    bottom.set(qn('w:color'), color)
    pBdr.append(bottom)


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:fill'), fill)
    tcPr.append(shd)


def set_table_borders(table, color='8FAADC', sz='4'):
    tblPr = table._tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        el = OxmlElement('w:' + edge)
        el.set(qn('w:val'), 'single')
        el.set(qn('w:sz'), sz)
        el.set(qn('w:color'), color)
        borders.append(el)
    tblPr.append(borders)


def set_cell_margins(table, top=60, bottom=60, left=100, right=100):
    """dxa 单位。表级 tblCellMar。"""
    tblPr = table._tbl.tblPr
    mar = OxmlElement('w:tblCellMar')
    for tag, val in (('top', top), ('left', left), ('bottom', bottom), ('right', right)):
        el = OxmlElement('w:' + tag)
        el.set(qn('w:w'), str(val))
        el.set(qn('w:type'), 'dxa')
        mar.append(el)
    tblPr.append(mar)


def fixed_layout(table):
    tblPr = table._tbl.tblPr
    layout = OxmlElement('w:tblLayout')
    layout.set(qn('w:type'), 'fixed')
    tblPr.append(layout)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement('w:tblHeader')
    el.set(qn('w:val'), 'true')
    trPr.append(el)


def add_field(p, instr, size=9):
    """在段落 p 内追加 Word 域（PAGE / NUMPAGES / TOC 等）。"""
    r1 = p.add_run()
    f1 = OxmlElement('w:fldChar')
    f1.set(qn('w:fldCharType'), 'begin')
    r1._element.append(f1)
    r2 = p.add_run()
    it = OxmlElement('w:instrText')
    it.set(qn('xml:space'), 'preserve')
    it.text = instr
    r2._element.append(it)
    r3 = p.add_run()
    f3 = OxmlElement('w:fldChar')
    f3.set(qn('w:fldCharType'), 'end')
    r3._element.append(f3)
    for r in (r1, r2, r3):
        set_run_font(r, FONTS['song'], size)


# ============================================================
# 段落与列表
# ============================================================

def spacer(doc, pt=6):
    """表格之间必须插入 spacer，否则 Word 会把两张相邻表格合并。"""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.line_spacing = Pt(pt)
    r = p.add_run('')
    set_run_font(r, FONTS['song'], 6)
    return p


def body(doc, text, indent=True, size=10.5, color=COLORS['dark'],
         after=4, line=1.4, align=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if indent:
        first_line_chars(p)
    if align:
        p.alignment = align
    rich(p, text, size=size, color=color)
    return p


def li(doc, text, level=0, size=10.5, color=COLORS['dark'], after=3, line=1.38):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(0.35 + 0.55 * level)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    rich(p, text, size=size, color=color)
    return p


def bar_block(doc, lines, east=FONTS['kai'], size=10.5,
              color=RGBColor(0x40, 0x40, 0x40)):
    """左侧 navy 竖栏 + 浅蓝底的引用块（反思追问、引用）。第一行黑体作标题。"""
    for i, text in enumerate(lines):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.left_indent = Cm(0.5)
        pf.space_before = Pt(5 if i == 0 else 0)
        pf.space_after = Pt(2 if i < len(lines) - 1 else 6)
        pf.line_spacing = 1.35
        para_left_bar(p)
        para_shade(p, COLORS['shade_bar'])
        if i == 0:
            rich(p, text, east=FONTS['hei'], size=size, color=COLORS['steel'])
        else:
            rich(p, text, east=east, size=size, color=color)


# ============================================================
# 标题
# ============================================================

def h1(doc, text, tag=None):
    p = doc.add_paragraph(style='Heading 1')
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(3)
    pf.line_spacing = 1.2
    r = p.add_run(text)
    set_run_font(r, FONTS['hei'], 16, True, COLORS['navy'])
    para_border_bottom(p, '1F4E79', '12')
    if tag:
        pt_ = doc.add_paragraph()
        pt_.paragraph_format.space_before = Pt(0)
        pt_.paragraph_format.space_after = Pt(10)
        rt = pt_.add_run(tag)
        set_run_font(rt, FONTS['kai'], 10, False, COLORS['grey'])
    return p


def h2(doc, text):
    p = doc.add_paragraph(style='Heading 2')
    pf = p.paragraph_format
    pf.space_before = Pt(10)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.25
    r = p.add_run(text)
    set_run_font(r, FONTS['hei'], 12.5, True, COLORS['steel'])
    para_left_bar(p, '2E5B9F', '20', '6')
    para_shade(p, 'EDF2F9')
    return p


def h3(doc, text, color=None):
    color = color or COLORS['red']
    p = doc.add_paragraph(style='Heading 3')
    pf = p.paragraph_format
    pf.space_before = Pt(9)
    pf.space_after = Pt(5)
    pf.line_spacing = 1.2
    r = p.add_run(text)
    set_run_font(r, FONTS['hei'], 11, True, color)
    return p


# ============================================================
# 框式容器（4 色语义）
# ============================================================

_KIND_CFG = {
    'info':         ('EEF3FA', '8FAADC', COLORS['blue_t']),
    'student_task': ('FFF8E1', 'E8B84B', COLORS['amber_t']),
    'coach_check':  ('E8F5E9', 'A9D8B5', COLORS['green_t']),
    'answer':       ('F2F2F2', 'BFBFBF', COLORS['answer_t']),
    'map':          ('F7F9FC', 'B4C7E7', COLORS['blue_t']),
}


def callout(doc, lines, title=None, kind='info', size=10.5):
    """通用框式容器。kind 见 _KIND_CFG。"""
    fill, border, tcolor = _KIND_CFG[kind]
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    fixed_layout(t)
    set_table_borders(t, border, '6')
    set_cell_margins(t, 100, 100, 140, 140)
    c = t.cell(0, 0)
    c.width = Cm(CONTENT_WIDTH_CM)
    shade_cell(c, fill)
    if title:
        p0 = c.paragraphs[0]
        p0.paragraph_format.space_after = Pt(4)
        r = p0.add_run(title)
        set_run_font(r, FONTS['hei'], 10.5, True, tcolor)
    for i, ln in enumerate(lines):
        p = c.paragraphs[0] if (title is None and i == 0) else c.add_paragraph()
        pf = p.paragraph_format
        pf.space_after = Pt(2)
        pf.line_spacing = 1.35
        if ln.startswith('- '):
            pf.left_indent = Cm(0.4)
            ln = ln[2:]
        rich(p, ln, size=size)
    spacer(doc, 6)
    return t


def problem_box(doc, lines):
    """简化：原题 / 变式 / 题干 框（kind=info）。"""
    return callout(doc, lines, kind='info')


def model_box(doc, lines):
    """简化：解题模型框（kind=map）。"""
    return callout(doc, lines, kind='map')


def answer_box(doc, lines):
    """简化：参考答案框（kind=answer）。"""
    return callout(doc, lines, kind='answer')


# ============================================================
# 表格
# ============================================================

def make_table(doc, headers, rows, widths, align_center_cols=(),
               font_size=9.5, merges=None):
    """构造样式化表格（navy 表头 + 隔行 zebra + 固定列宽 + 表头跨页重复）。

    merges: [(row_start, row_end, col), ...] 0-based。
    """
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    fixed_layout(t)
    set_table_borders(t, '8FAADC', '4')
    set_cell_margins(t, 60, 60, 90, 90)
    for i, w in enumerate(widths):
        for row in t.rows:
            row.cells[i].width = Cm(w)
    hr = t.rows[0]
    for i, htxt in enumerate(headers):
        c = hr.cells[i]
        shade_cell(c, '1F4E79')
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.2
        r = p.add_run(htxt)
        set_run_font(r, FONTS['hei'], font_size, True, COLORS['white'])
    repeat_header(hr)
    for ri, rdata in enumerate(rows):
        for ci, val in enumerate(rdata):
            c = t.cell(1 + ri, ci)
            if ri % 2 == 1:
                shade_cell(c, COLORS['zebra'])
            p = c.paragraphs[0]
            if ci in align_center_cols:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.25
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            rich(p, val, size=font_size)
    if merges:
        for (r1, r2, col) in merges:
            mc = t.cell(1 + r1, col).merge(t.cell(1 + r2, col))
            mc.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for para in list(mc.paragraphs)[1:]:
                if not para.text.strip():
                    para._element.getparent().remove(para._element)
    spacer(doc, 6)
    return t


# ============================================================
# 节、页眉页脚
# ============================================================

def configure_section(section, restart_page_numbering=True):
    s = SECTION_MARGINS
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(s['top'])
    section.bottom_margin = Cm(s['bottom'])
    section.left_margin = Cm(s['left'])
    section.right_margin = Cm(s['right'])
    section.header_distance = Cm(s['header'])
    section.footer_distance = Cm(s['footer'])
    if restart_page_numbering:
        pg = OxmlElement('w:pgNumType')
        pg.set(qn('w:start'), '1')
        section._sectPr.append(pg)


def setup_header_footer(section, header_text, footer_prefix='第 ',
                        footer_suffix=' 页'):
    section.header.is_linked_to_previous = False
    hp = section.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = hp.add_run(header_text)
    set_run_font(r, FONTS['song'], 8.5, False, COLORS['grey'])
    para_border_bottom(hp, 'BFBFBF', '4')

    section.footer.is_linked_to_previous = False
    fp = section.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = fp.add_run(footer_prefix)
    set_run_font(r, FONTS['song'], 9, False, COLORS['grey'])
    add_field(fp, ' PAGE ', 9)
    r = fp.add_run(footer_suffix)
    set_run_font(r, FONTS['song'], 9, False, COLORS['grey'])


# ============================================================
# 文档级：新建 / 封面 / 使用说明 / 目录 / 分页
# ============================================================

def new_doc():
    """新建 A4 文档；Normal 样式 eastAsia=宋体。"""
    doc = Document()
    st = doc.styles['Normal']
    st.font.name = FONTS['latin']
    st.font.size = Pt(10.5)
    st.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), FONTS['song'])
    s = SECTION_MARGINS
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin, sec.bottom_margin = Cm(s['top']), Cm(s['bottom'])
    sec.left_margin, sec.right_margin = Cm(s['left']), Cm(s['right'])
    return doc


def set_core_props(doc, title, author):
    doc.core_properties.title = title
    doc.core_properties.author = author


def cover(doc, title, subtitle, tagline, info_lines,
          publisher='', version=''):
    """封面：装饰横线 + 大标题 + 副标题 + 信息块 + 版本号。"""
    # 顶部标签
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(110)
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run('高考数学 · 专题特训营')
    set_run_font(r, FONTS['hei'], 14, False, COLORS['steel'])

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(38)
    r = p.add_run('MIFU  MATH  CAMP')
    set_run_font(r, FONTS['latin'], 9, False, COLORS['grey'])

    # 主标题
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run(title)
    set_run_font(r, FONTS['hei'], 42, True, COLORS['navy'])

    # 副标题
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(28)
    r = p.add_run(subtitle)
    set_run_font(r, FONTS['hei'], 16, False, COLORS['steel'])

    # 标语
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(tagline)
    set_run_font(r, FONTS['song'], 14, True, COLORS['dark'])

    # 数据编制声明
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(60)
    r = p.add_run('—— 依据多年高考真题大数据编制 ——')
    set_run_font(r, FONTS['kai'], 10, False, COLORS['grey'])

    # 信息块：每行 (标签：内容)
    after = 6
    for label, content in info_lines:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(after)
        r1 = p.add_run(label + '：')
        set_run_font(r1, FONTS['song'], 11, False, COLORS['dark'])
        r2 = p.add_run(content)
        set_run_font(r2, FONTS['song'], 11, False, COLORS['dark'])
        after = 6

    # 出版信息
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(40)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(publisher + '  编')
    set_run_font(r, FONTS['song'], 11, False, COLORS['dark'])
    para_border_bottom(p, '1F4E79', '6')

    if version:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(version)
        set_run_font(r, FONTS['kai'], 9.5, False, COLORS['grey'])


def usage_page(doc, h1_text, h1_tag, intro_text,
               coach_box=None, student_box=None,
               route_headers=None, route_rows=None,
               route_widths=None):
    """使用说明页。coach_box/student_box 是 list[str] 或 None。"""
    h1(doc, h1_text, tag=h1_tag)
    body(doc, intro_text)
    if coach_box:
        callout(doc, coach_box, title='教练使用说明',
                kind='info')  # info 用蓝色作为"说明"而非"任务"
    if student_box:
        callout(doc, student_box, title='学生使用说明', kind='student_task')
    if route_headers and route_rows:
        h2(doc, '学习路线总览')
        widths = route_widths or [2.0, 7.0, 7.3]
        make_table(doc, route_headers, route_rows,
                   widths=widths, align_center_cols=(0,))


def toc_page(doc):
    r"""目录页：标题 + 自动 TOC 域（\o "1-2"）。"""
    page_break(doc)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(14)
    r = p.add_run('目　　录')
    set_run_font(r, FONTS['hei'], 16, True, COLORS['navy'])

    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.5
    r1 = p.add_run()
    f1 = OxmlElement('w:fldChar')
    f1.set(qn('w:fldCharType'), 'begin')
    r1._element.append(f1)
    r2 = p.add_run()
    it = OxmlElement('w:instrText')
    it.set(qn('xml:space'), 'preserve')
    it.text = ' TOC \\o "1-2" \\h \\z \\u '
    r2._element.append(it)
    r3 = p.add_run()
    f3 = OxmlElement('w:fldChar')
    f3.set(qn('w:fldCharType'), 'separate')
    r3._element.append(f3)
    r4 = p.add_run('【目录为自动域：全选（Ctrl+A）后按 F9 即可生成 / 更新目录】')
    set_run_font(r4, FONTS['song'], 10, False, COLORS['grey'])
    r5 = p.add_run()
    f5 = OxmlElement('w:fldChar')
    f5.set(qn('w:fldCharType'), 'end')
    r5._element.append(f5)


def add_module_break(doc):
    """模块独立分页。"""
    from docx.enum.text import WD_BREAK
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run()
    r.add_break(WD_BREAK.PAGE)


def page_break(doc):
    from docx.enum.text import WD_BREAK
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run()
    r.add_break(WD_BREAK.PAGE)