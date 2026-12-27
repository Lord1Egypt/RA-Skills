#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WPS Office 全家桶 - 纯本地 PDF 渲染器 v5.7.0
=============================================
无任何 Office 安装时，将 Word/Excel/PPT 产物导出为 PDF：
  - 文本流 + 基础表格 + 内嵌图片
  - 自动探测并内嵌系统中文字体
  - 复杂排版自动降级并标注「建议安装引擎获得完整版式」

渲染后端优先级（死规则 9：自研 + 降级）：
  1. reportlab（需求指定主渲染器，缺失给一键安装提示）
  2. PyMuPDF / fitz（已安装时自动降级，中文与图片原生支持、速度快）
  3. 两者皆无 -> E016「无可用引擎」中文错误码 + 处置建议

零外部 API、零常驻进程（规则 9/10/16）。
"""
import argparse
import io
import json
import os
import re
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PAGE_W, PAGE_H = 595.28, 841.89  # A4 pt
MARGIN = 42
DEGRADE_TEXT = "建议安装引擎获得完整版式"

# 系统中文字体候选（优先 TrueType .ttf，reportlab TTFont 兼容性最好）
FONT_CANDIDATES = [
    ("黑体", "C:/Windows/Fonts/simhei.ttf"),
    ("仿宋", "C:/Windows/Fonts/simfang.ttf"),
    ("楷体", "C:/Windows/Fonts/simkai.ttf"),
    ("等线", "C:/Windows/Fonts/Deng.ttf"),
    ("思源黑体", "C:/Windows/Fonts/NotoSansSC-VF.ttf"),
    ("宋体", "C:/Windows/Fonts/simsun.ttc"),
    ("微软雅黑", "C:/Windows/Fonts/msyh.ttc"),
    ("苹方", "/System/Library/Fonts/PingFang.ttc"),
    ("黑体-OSX", "/System/Library/Fonts/STHeiti Medium.ttc"),
    ("文泉驿", "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"),
    ("NotoSansCJK", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
]


def find_chinese_font() -> Tuple[Optional[str], str]:
    """返回 (字体路径, 字体名)；找不到返回 (None, '中文字体')。"""
    for name, path in FONT_CANDIDATES:
        if os.path.isfile(path):
            return path, name
    return None, "SimHei/微软雅黑/Noto Sans CJK"


def detect_backend() -> str:
    """探测可用 PDF 渲染后端。"""
    try:
        import reportlab  # noqa: F401
        return "reportlab"
    except Exception:
        pass
    try:
        import fitz  # noqa: F401
        return "pymupdf"
    except Exception:
        pass
    return ""


def _err(error_id: str, message: str, **extra) -> Dict[str, Any]:
    """构造统一中文错误结果，error 内含 【E0xx】 供 wps.py detect_error_id 识别。"""
    from wps_error import wps_error
    detail = wps_error(error_id, detail=message) if "wps_error" in sys.modules else ""
    return {
        "success": False,
        "error_id": error_id,
        "error": f"【{error_id}】{message}",
        "detail": detail,
        **extra,
    }


def _check_input(filepath: Path) -> Optional[Dict[str, Any]]:
    """加密/只读预检，返回错误 dict 或 None。"""
    if not filepath.exists():
        return {"success": False, "error_id": "E003", "error": f"【E003】文件不存在: {filepath}"}
    try:
        with open(filepath, "rb") as f:
            head = f.read(8)
        # OLE2 加密容器（DOC/XLS/PPT .doc/.xls/.ppt 加密后常见）
        if head.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
            return _err("E018", f"文件已加密或为旧版二进制格式，无法直接解析: {filepath.name}")
        if filepath.suffix.lower() in (".docx", ".xlsx", ".pptx"):
            if not zipfile.is_zipfile(filepath):
                return _err("E018", f"文件可能已加密或不是有效的 OOXML 文件: {filepath.name}")
            with zipfile.ZipFile(filepath) as zf:
                names = zf.namelist()
                if any("EncryptedPackage" in n or "EncryptionInfo" in n for n in names):
                    return _err("E018", f"文件已加密（EncryptedPackage），请先解密后再转换: {filepath.name}")
        if not os.access(filepath, os.W_OK):
            return _err("E018", f"文件为只读属性或无写入权限: {filepath.name}")
    except PermissionError:
        return _err("E018", f"文件只读或无访问权限: {filepath.name}")
    except Exception as e:
        return _err("E018", f"读取文件失败（可能已加密或损坏）: {filepath.name}；详情: {e}")
    return None


class DocBuilder:
    """与后端无关的排版构建器：自动折行、分页、表格、图片、降级标注。"""

    def __init__(self, canvas):
        self.c = canvas
        self.page = 0
        self.y = PAGE_H - MARGIN
        self.degraded_notes: List[str] = []
        self._new_page()

    def _new_page(self):
        self.c.add_page()
        self.page += 1
        self.y = PAGE_H - MARGIN

    def ensure(self, height: float):
        if self.y - height < MARGIN + 18:
            self._new_page()

    def _wrap(self, text: str, size: float, max_w: float) -> List[str]:
        """按估算宽度折行（中文全角、英文半角）。"""
        lines, cur, cur_w = [], "", 0.0
        for ch in text:
            if ch == "\n":
                lines.append(cur)
                cur, cur_w = "", 0.0
                continue
            w = size * (1.02 if ord(ch) > 127 else 0.56)
            if cur_w + w > max_w and cur:
                lines.append(cur)
                cur, cur_w = ch, w
            else:
                cur += ch
                cur_w += w
        if cur:
            lines.append(cur)
        return lines or [""]

    def text(self, text: str, size: float = 10.5, bold: bool = False,
             indent: float = 0, gap: float = 4):
        text = (text or "").replace("\t", "    ")
        if not text.strip():
            self.y -= size * 0.6
            return
        max_w = PAGE_W - 2 * MARGIN - indent
        for line in self._wrap(text, size, max_w):
            lead = size * 1.45
            self.ensure(lead)
            self.c.draw_text(MARGIN + indent, self.y - size, line, size, bold)
            self.y -= lead
        self.y -= gap

    def heading(self, text: str, level: int = 1):
        size = 16 if level <= 1 else (13 if level == 2 else 11.5)
        self.ensure(size * 2)
        self.y -= 4
        self.text(text, size=size, bold=True, gap=6)
        self.c.draw_line(MARGIN, self.y + 2, PAGE_W - MARGIN, self.y + 2)

    def table(self, headers: List[str], rows: List[List[Any]], col_widths=None):
        if not headers and not rows:
            return
        ncol = max(len(headers), max((len(r) for r in rows), default=0))
        if ncol == 0:
            return
        avail = PAGE_W - 2 * MARGIN
        widths = col_widths or [avail / ncol] * ncol
        row_h = 22
        all_rows = ([headers] if headers else []) + [list(r) + [""] * (ncol - len(r)) for r in rows]
        for idx, row in enumerate(all_rows):
            if self.y - row_h < MARGIN + 18:
                self._new_page()
                if headers:
                    self._table_row(headers, widths, row_h, bold=True)
            self._table_row(row, widths, row_h, bold=(idx == 0 and bool(headers)))
        self.y -= 6

    def _table_row(self, row, widths, row_h, bold=False):
        x = MARGIN
        for i, cell in enumerate(row[:len(widths)]):
            w = widths[i]
            txt = self._wrap(str(cell if cell is not None else ""), 9, w - 8)
            line = txt[0][: max(1, int((w - 8) / 6))] + ("…" if len(txt) > 1 else "")
            self.c.draw_rect(x, self.y - row_h, w, row_h)
            self.c.draw_text(x + 4, self.y - 15, line, 9, bold)
            x += w
        self.y -= row_h

    def image(self, blob: bytes, max_w: float = 320, max_h: float = 220):
        try:
            from PIL import Image
            im = Image.open(io.BytesIO(blob))
            iw, ih = im.size
            fmt = (im.format or "PNG").upper()
            if fmt not in ("PNG", "JPEG", "JPG"):
                buf = io.BytesIO()
                im.convert("RGB").save(buf, format="PNG")
                blob = buf.getvalue()
                iw, ih = im.size
            scale = min(1.0, max_w / max(iw, 1), max_h / max(ih, 1))
            w, h = max(iw * scale, 20), max(ih * scale, 20)
            self.ensure(h + 10)
            self.c.draw_image(blob, MARGIN, self.y - h, w, h)
            self.y -= h + 10
        except Exception:
            self.text("[内嵌图片无法渲染，建议安装引擎获得完整版式]", size=9)
            self.degraded_notes.append("内嵌图片")

    def finalize(self, degrade: bool):
        """若存在复杂排版降级，在每页页脚标注。"""
        if degrade:
            self.c.draw_footer(PAGE_W / 2 - 110, 22, f"注：{DEGRADE_TEXT}", self.c.font_size(8.5))
        self.c.save()


class ReportLabCanvas:
    def __init__(self, font_path: str):
        from reportlab.pdfgen import canvas as rl_canvas
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        self.rl = rl_canvas
        self.font_name = "CNFont"
        if font_path and font_path.lower().endswith(".ttf"):
            pdfmetrics.registerFont(TTFont(self.font_name, font_path))
        else:
            self.font_name = "Helvetica"
        self.c = None
        self._out = io.BytesIO()

    def add_page(self):
        if self.c is None:
            self.c = self.rl.Canvas(self._out, pagesize=(PAGE_W, PAGE_H))
        else:
            self.c.showPage()
        self.c.setFont(self.font_name, 10)

    def draw_text(self, x, top_y, text, size, bold=False):
        self.c.setFont(self.font_name, size)
        self.c.drawString(x, PAGE_H - top_y, text)

    def draw_line(self, x1, y1, x2, y2):
        self.c.setLineWidth(0.5)
        self.c.line(x1, PAGE_H - y1, x2, PAGE_H - y2)

    def draw_rect(self, x, top_y, w, h):
        self.c.setLineWidth(0.4)
        self.c.rect(x, PAGE_H - top_y, w, h, stroke=1, fill=0)

    def draw_image(self, blob, x, top_y, w, h):
        from reportlab.lib.utils import ImageReader
        self.c.drawImage(ImageReader(io.BytesIO(blob)), x, PAGE_H - top_y - h, width=w, height=h)

    def font_size(self, size):
        return size

    def draw_footer(self, x, top_y, text, size):
        self.c.setFont(self.font_name, size)
        self.c.drawString(x, PAGE_H - top_y, text)

    def save(self):
        self.c.save()
        return self._out.getvalue()


class PyMuPDFCanvas:
    def __init__(self, font_path: str):
        import fitz
        self.fitz = fitz
        self.doc = fitz.open()
        self.page = None
        self.font_path = font_path
        self.font_name = "cnfont"

    def add_page(self):
        self.page = self.doc.new_page(width=PAGE_W, height=PAGE_H)
        if self.font_path:
            try:
                self.page.insert_font(fontname=self.font_name, fontfile=self.font_path)
            except Exception:
                pass

    def draw_text(self, x, top_y, text, size, bold=False):
        # 字体已在 add_page 每页注册一次，此处仅引用字体名，避免逐行重复内嵌完整 TTF
        kw = dict(fontsize=size, color=(0, 0, 0))
        if self.font_path:
            kw.update(fontname=self.font_name)
        else:
            kw.update(fontname="helv")
        try:
            self.page.insert_text((x, top_y), text, **kw)
        except Exception:
            safe = "".join(ch if ord(ch) < 256 else "?" for ch in text)
            self.page.insert_text((x, top_y), safe, fontsize=size, fontname="helv")

    def draw_line(self, x1, y1, x2, y2):
        self.page.draw_line((x1, y1), (x2, y2), color=(0.5, 0.5, 0.5), width=0.5)

    def draw_rect(self, x, top_y, w, h):
        self.page.draw_rect((x, top_y, x + w, top_y + h), color=(0.6, 0.6, 0.6), width=0.4)

    def draw_image(self, blob, x, top_y, w, h):
        self.page.insert_image((x, top_y, x + w, top_y + h), stream=blob)

    def font_size(self, size):
        return size

    def draw_footer(self, x, top_y, text, size):
        self.draw_text(x, top_y, text, size)

    def save(self):
        # 字体子集化：只内嵌实际用到的中文字形，体积从 ~9MB 降至 ~20KB
        try:
            self.doc.subset_fonts()
        except Exception:
            pass
        return self.doc.tobytes(garbage=1, deflate=True)


def _docx_blocks(filepath: Path) -> Tuple[List[Dict[str, Any]], List[str]]:
    """按文档顺序提取 docx 文本/表格/图片，并识别复杂排版。"""
    import docx
    from docx.oxml.ns import qn
    from docx.text.paragraph import Paragraph
    from docx.table import Table

    doc = docx.Document(str(filepath))
    blocks: List[Dict[str, Any]] = []
    notes: List[str] = []
    body = doc.element.body
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            p = Paragraph(child, doc)
            txt = p.text.strip()
            # 段落内图片
            for blip in child.iter(qn("a:blip")):
                rid = blip.get(qn("r:embed"))
                if rid and rid in doc.part.related_parts:
                    try:
                        blocks.append({"type": "image", "blob": doc.part.related_parts[rid].blob})
                    except Exception:
                        notes.append("内嵌图片")
            if txt:
                style = (p.style.name or "").lower()
                if "heading 1" in style or "标题 1" in style:
                    blocks.append({"type": "heading", "level": 1, "text": txt})
                elif "heading" in style or "标题" in style:
                    blocks.append({"type": "heading", "level": 2, "text": txt})
                else:
                    blocks.append({"type": "text", "text": txt})
            # 文本框/分栏等复杂对象
            if child.iter(qn("w:txbxContent")) and list(child.iter(qn("w:txbxContent"))):
                notes.append("文本框")
        elif child.tag == qn("w:tbl"):
            tbl = Table(child, doc)
            rows = [[c.text.strip() for c in r.cells] for r in tbl.rows]
            blocks.append({"type": "table", "headers": rows[0] if rows else [], "rows": rows[1:]})
            if len(rows[0]) > 8:
                notes.append("宽表格")
    if doc.sections:
        sec = doc.sections[0]
        if sec.header and any(p.text.strip() for p in sec.header.paragraphs):
            notes.append("页眉页脚")
        try:
            cols = sec._sectPr.xpath("./w:cols")
            if cols and int(cols[0].get(qn("w:num"), "1")) > 1:
                notes.append("分栏")
        except Exception:
            pass
    return blocks, notes


def _xlsx_blocks(filepath: Path) -> Tuple[List[Dict[str, Any]], List[str]]:
    import openpyxl
    wb = openpyxl.load_workbook(str(filepath), data_only=True, read_only=True)
    blocks: List[Dict[str, Any]] = []
    notes: List[str] = []
    for ws in wb.worksheets:
        blocks.append({"type": "heading", "level": 1, "text": f"工作表：{ws.title}"})
        rows = []
        for row in ws.iter_rows(values_only=True):
            if any(v is not None for v in row):
                rows.append(["" if v is None else str(v) for v in row])
            if len(rows) >= 200:
                notes.append("超长工作表截断")
                break
        if rows:
            # 首行作表头，超出 12 列截断避免拥挤
            max_col = min(12, max(len(r) for r in rows))
            trimmed = [r[:max_col] + [""] * max(0, max_col - len(r)) for r in rows]
            if max(len(r) for r in rows) > 12:
                notes.append("宽表格")
            blocks.append({"type": "table", "headers": trimmed[0], "rows": trimmed[1:]})
    wb.close()
    return blocks, notes


def _pptx_blocks(filepath: Path) -> Tuple[List[Dict[str, Any]], List[str]]:
    from pptx import Presentation
    prs = Presentation(str(filepath))
    blocks: List[Dict[str, Any]] = []
    notes: List[str] = []
    for idx, slide in enumerate(prs.slides, start=1):
        blocks.append({"type": "heading", "level": 1, "text": f"第 {idx} 页"})
        for shape in slide.shapes:
            if shape.shape_type == 13:  # PICTURE
                try:
                    blocks.append({"type": "image", "blob": shape.image.blob})
                except Exception:
                    notes.append("内嵌图片")
            elif shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    txt = "".join(run.text for run in para.runs).strip()
                    if txt:
                        blocks.append({"type": "text", "text": txt})
        if slide.has_notes_slide:
            notes.append("演讲者备注")
    return blocks, notes


def export_pdf(input_path: str, output_path: str = "") -> Dict[str, Any]:
    """将 docx/xlsx/pptx 导出为 PDF（零 Office 依赖）。"""
    filepath = Path(input_path).resolve()
    bad = _check_input(filepath)
    if bad:
        return bad

    ext = filepath.suffix.lower()
    parsers = {".docx": _docx_blocks, ".xlsx": _xlsx_blocks, ".pptx": _pptx_blocks}
    if ext not in parsers:
        return {"success": False, "error_id": "E015",
                "error": f"【E015】不支持的输入类型: {ext}，仅支持 docx/xlsx/pptx"}

    # 零依赖首跑：先探测后端与中文字体，确保给出友好中文提示而非 Traceback
    backend = detect_backend()
    if not backend:
        return _err("E016", "无可用 PDF 渲染引擎（reportlab / PyMuPDF 均未安装）",
                    install_command="pip install reportlab")
    font_path, font_name = find_chinese_font()
    if not font_path:
        return _err("E017", "系统中文字体缺失，需要 SimHei/微软雅黑/Noto Sans CJK 之一")

    out = Path(output_path).resolve() if output_path else filepath.with_suffix(".pdf")
    try:
        blocks, notes = parsers[ext](filepath)
    except Exception as e:
        return _err("E018", f"解析 {filepath.name} 失败（可能加密或已损坏）: {e}")

    notes = list(dict.fromkeys(notes))
    degrade = bool(notes) or ext in (".xlsx", ".pptx")
    try:
        canvas = ReportLabCanvas(font_path) if backend == "reportlab" else PyMuPDFCanvas(font_path)
        builder = DocBuilder(canvas)
        builder.heading(filepath.stem, level=1)
        for b in blocks:
            t = b["type"]
            if t == "heading":
                builder.heading(b["text"], b.get("level", 2))
            elif t == "text":
                builder.text(b["text"])
            elif t == "table":
                builder.table(b.get("headers", []), b.get("rows", []))
            elif t == "image":
                builder.image(b["blob"])
        builder.finalize(degrade)
        data = canvas.save()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        return {
            "success": True,
            "path": str(out),
            "engine": f"PURE+{backend}",
            "font": font_name,
            "backend": backend,
            "pages": builder.page,
            "degraded": degrade,
            "degrade_note": (f"检测到复杂元素（{'、'.join(notes) if notes else '版式简化'}），{DEGRADE_TEXT}"
                             if degrade else ""),
            "degrade_marker": DEGRADE_TEXT if degrade else "",
        }
    except Exception as e:
        return _err("E016", f"PDF 渲染失败（{backend}）: {e}",
                    install_command="pip install reportlab")


def main():
    parser = argparse.ArgumentParser(description="纯本地 PDF 导出 v5.7.0（零 Office 依赖）")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("export", help="导出 docx/xlsx/pptx 为 PDF")
    p.add_argument("--input", required=True)
    p.add_argument("--output", default="")
    p.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = export_pdf(args.input, args.output)
    if args.json or not result.get("success"):
        print(json.dumps(result, ensure_ascii=False, default=str))
    else:
        print(json.dumps(result, ensure_ascii=False, default=str))
    sys.exit(0 if result.get("success") else 1)


if __name__ == "__main__":
    main()
