# -*- coding: utf-8 -*-
"""beautify_book.py — docx 样式美化 + 插入封面页（变式填空练习册管线·第 2 步，不含 COM）

用法：
    python beautify_book.py --config style.json

config 格式见 references/format-spec.md 第三节。

关键坑（实战验证）：
- pandoc 的 --toc 目录是 w:sdt 结构而非普通段落——封面段落必须在文末建好后
  整体 first.addprevious() 移到 body 首元素之前；用 insert_paragraph_before(paragraphs[0])
  会插到目录后面（踩过）。
- 目标 docx 被占用时自动改处理「（新版）」文件。
"""
import json, os, sys, argparse

# python-docx 位置：按本机 venv 调整
sys.path.insert(0, r"C:\Users\<用户名>\.workbuddy\binaries\python\envs\default\Lib\site-packages")
from docx import Document
from docx.shared import Pt, RGBColor, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml.ns import qn

DARK = RGBColor(0x1F, 0x3B, 0x63)
MID = RGBColor(0x2E, 0x5C, 0x8A)
GRAY = RGBColor(0x59, 0x59, 0x59)


def set_run(run, ea_font, size, bold=False, color=None, ascii_font="Calibri"):
    run.font.name = ascii_font
    run.font.size = Pt(size)
    run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = rpr.makeelement(qn('w:rFonts'), {})
        rpr.append(rfonts)
    rfonts.set(qn('w:eastAsia'), ea_font)


def set_font(style, ascii_font, ea_font, size, bold=None, color=None):
    style.font.name = ascii_font
    style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if color is not None:
        style.font.color.rgb = RGBColor(*color)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = rpr.makeelement(qn('w:rFonts'), {})
        rpr.append(rfonts)
    rfonts.set(qn('w:eastAsia'), ea_font)


def writable(path):
    try:
        with open(path, "r+b"):
            pass
        return True
    except OSError:
        return False


def resolve(path):
    if writable(path):
        return path
    root, ext = os.path.splitext(path)
    return root + "（新版）" + ext


def add_cover(doc, cfg):
    """在文档最前面（含目录 SDT 之前）插入封面页。cfg 字段：
    kicker（眉题）/ title（主标题）/ subtitle_lines / meta_lines / date"""
    body = doc.element.body
    first = body[0]
    paras = []

    def cover(text, size, bold=False, color=None, ea="黑体", before=0, after=6):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        if text:
            r = p.add_run(text)
            set_run(r, ea, size, bold=bold, color=color)
        paras.append(p)
        return p

    cover("", 12, after=0); cover("", 12, after=0); cover("", 12, after=0)
    cover(cfg.get("kicker", ""), 16, color=GRAY, ea="微软雅黑", after=18)
    cover(cfg["title"], 30, bold=True, color=DARK, after=10)
    for line in cfg.get("subtitle_lines", []):
        cover(line, 19, bold=True, color=MID, after=6)
    cover("", 10, after=0)
    cover("———————————— ◆ ————————————", 12, color=GRAY, ea="微软雅黑", after=20)
    for line in cfg.get("meta_lines", []):
        cover(line, 12, color=GRAY, ea="微软雅黑", after=8)
    cover("", 12, after=0); cover("", 12, after=0)
    cover(cfg.get("date", ""), 13, color=GRAY, ea="微软雅黑", after=0)
    pb = doc.add_paragraph()
    pb.add_run().add_break(WD_BREAK.PAGE)
    paras.append(pb)
    for p in paras:
        first.addprevious(p._element)


def beautify(path, cover_cfg):
    path = resolve(path)
    doc = Document(path)
    st = doc.styles
    if 'Normal' in [s.name for s in st]:
        n = st['Normal']
        set_font(n, 'Cambria Math', '宋体', 10.5)
        n.paragraph_format.line_spacing = 1.3
        n.paragraph_format.space_after = Pt(3)
    for name, size, color in [('Title', 22, (0x1F, 0x3B, 0x63)),
                              ('Subtitle', 14, (0x44, 0x44, 0x44)),
                              ('Heading 1', 16, (0x1F, 0x3B, 0x63)),
                              ('Heading 2', 13.5, (0x1F, 0x4E, 0x79)),
                              ('Heading 3', 12, (0x2E, 0x5C, 0x8A))]:
        try:
            s = st[name]
            ea = '黑体' if name.startswith('Heading') or name == 'Title' else '微软雅黑'
            set_font(s, 'Calibri', ea, size, bold=True, color=color)
            if name in ('Title', 'Subtitle'):
                s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        except KeyError:
            pass
    for sec in doc.sections:
        sec.top_margin = Cm(2.2); sec.bottom_margin = Cm(2.2)
        sec.left_margin = Cm(2.4); sec.right_margin = Cm(2.4)
    if cover_cfg:
        add_cover(doc, cover_cfg)
    doc.save(path)
    print("styled+cover:", os.path.basename(path), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = json.loads(open(args.config, encoding="utf-8").read())
    for d in cfg["docs"]:
        beautify(d["path"], d.get("cover"))
    print("ALL DONE")


if __name__ == "__main__":
    main()
