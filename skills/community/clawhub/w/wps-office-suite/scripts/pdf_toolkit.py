#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WPS Office 全家桶 - PDF 常用三件套 v5.7.0
=========================================
merge（合并）/ split（拆分）/ page-watermark（页码水印）
独立实现，不桥接 dgngjx-skill，保持 skill 独立性原则（规则 9）。

后端：pypdf 优先，PyMuPDF(fitz) 高性能降级；水印优先 fitz（中文+旋转文字）。
加密/只读输入统一报 E018，不改原文件；200 页文档流式逐页处理 ≤30 秒（规则 10）。
"""
import argparse
import io
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pdf_render import PAGE_W, PAGE_H, find_chinese_font


def _err(error_id: str, message: str, **extra) -> Dict[str, Any]:
    return {"success": False, "error_id": error_id,
            "error": f"【{error_id}】{message}", **extra}


def _check_pdf(path: Path, for_write: bool = False) -> Optional[Dict[str, Any]]:
    if not path.exists():
        if for_write:
            if path.parent.exists() and not os.access(path.parent, os.W_OK):
                return _err("E018", f"输出目录只读或无写入权限: {path.parent}")
            return None  # 输出文件尚未生成属正常，父目录由调用方创建
        return _err("E003", f"文件不存在: {path}")
    try:
        if for_write and not os.access(path, os.W_OK):
            return _err("E018", f"输出文件为只读属性，无法覆盖: {path.name}")
        if not for_write and not os.access(path, os.R_OK):
            return _err("E018", f"文件只读或无读取权限: {path.name}")
    except Exception as e:
        return _err("E018", f"文件权限检查失败: {e}")
    return None


def _is_encrypted(path: Path) -> bool:
    """不依赖具体后端探测加密状态。"""
    try:
        import pypdf
        return pypdf.PdfReader(str(path)).is_encrypted
    except Exception:
        pass
    try:
        import fitz
        with fitz.open(str(path)) as d:
            return bool(d.is_encrypted)
    except Exception:
        return False
    return False


def parse_pages(spec: str, total: int) -> List[int]:
    """解析 '1-3,5,8-10' 为升序 0-based 页码列表。"""
    out = set()
    for part in (spec or "").split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, _, b = part.partition("-")
            try:
                s, e = int(a), int(b)
            except ValueError:
                continue
            if s > e:
                s, e = e, s
            for i in range(max(1, s), min(total, e) + 1):
                out.add(i - 1)
        else:
            try:
                i = int(part)
            except ValueError:
                continue
            if 1 <= i <= total:
                out.add(i - 1)
    return sorted(out)


def _backend_for(kind: str) -> str:
    if kind == "watermark":
        try:
            import fitz  # noqa: F401
            return "pymupdf"
        except Exception:
            pass
        try:
            import pypdf  # noqa: F401
            import reportlab  # noqa: F401
            return "pypdf+reportlab"
        except Exception:
            return ""
    try:
        import pypdf  # noqa: F401
        return "pypdf"
    except Exception:
        pass
    try:
        import fitz  # noqa: F401
        return "pymupdf"
    except Exception:
        return ""


def pdf_merge(inputs: List[str], output: str) -> Dict[str, Any]:
    t0 = time.time()
    paths = [Path(x).resolve() for x in inputs]
    if len(paths) < 2:
        return _err("E015", "合并至少需要 2 个 PDF 文件")
    for p in paths:
        bad = _check_pdf(p)
        if bad:
            return bad
        if _is_encrypted(p):
            return _err("E018", f"文件已加密，请先解密: {p.name}")
    out = Path(output).resolve()
    bad = _check_pdf(out, for_write=True)
    if bad:
        return bad
    backend = _backend_for("merge")
    if not backend:
        return _err("E016", "无可用 PDF 处理库（pypdf / PyMuPDF 均未安装）",
                    install_command="pip install pypdf")
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        if backend == "pypdf":
            from pypdf import PdfReader, PdfWriter
            writer = PdfWriter()
            cache = {}
            for p in paths:
                key = str(p)
                if key not in cache:
                    cache[key] = PdfReader(key)
                for page in cache[key].pages:
                    writer.add_page(page)
            with open(out, "wb") as f:
                writer.write(f)
            pages = len(writer.pages)
            writer.close()
        else:
            import fitz
            doc = fitz.open()
            cache = {}
            for p in paths:
                key = str(p)
                if key not in cache:
                    cache[key] = fitz.open(key)
                doc.insert_pdf(cache[key])
            for src_doc in cache.values():
                src_doc.close()
            try:
                doc.subset_fonts()
            except Exception:
                pass
            doc.save(str(out), garbage=1, deflate=True)
            pages = doc.page_count
            doc.close()
        return {"success": True, "command": "merge", "output": str(out),
                "pages": pages, "inputs": len(paths), "backend": backend,
                "elapsed": round(time.time() - t0, 3)}
    except Exception as e:
        return _err("E018", f"合并失败（文件可能损坏或只读）: {e}")


def pdf_split(input_path: str, pages_spec: str, output: str) -> Dict[str, Any]:
    t0 = time.time()
    src = Path(input_path).resolve()
    bad = _check_pdf(src)
    if bad:
        return bad
    if _is_encrypted(src):
        return _err("E018", f"文件已加密，请先解密: {src.name}")
    out = Path(output).resolve()
    bad = _check_pdf(out, for_write=True)
    if bad:
        return bad
    backend = _backend_for("split")
    if not backend:
        return _err("E016", "无可用 PDF 处理库（pypdf / PyMuPDF 均未安装）",
                    install_command="pip install pypdf")
    try:
        if backend == "pypdf":
            from pypdf import PdfReader, PdfWriter
            reader = PdfReader(str(src))
            total = len(reader.pages)
        else:
            import fitz
            d = fitz.open(str(src))
            total = d.page_count
            d.close()
        idxs = parse_pages(pages_spec, total)
        if not idxs:
            return _err("E015", f"页码范围无效: '{pages_spec}'（共 {total} 页，示例 1-3,5）")
        out.parent.mkdir(parents=True, exist_ok=True)
        if backend == "pypdf":
            writer = PdfWriter()
            for i in idxs:
                writer.add_page(reader.pages[i])
            with open(out, "wb") as f:
                writer.write(f)
            writer.close()
        else:
            import fitz
            dst = fitz.open()
            with fitz.open(str(src)) as s:
                for i in idxs:
                    dst.insert_pdf(s, from_page=i, to_page=i)
            dst.save(str(out), garbage=1, deflate=True)
            dst.close()
        return {"success": True, "command": "split", "output": str(out),
                "pages": len(idxs), "total_pages": total, "backend": backend,
                "elapsed": round(time.time() - t0, 3)}
    except Exception as e:
        return _err("E018", f"拆分失败（文件可能损坏或只读）: {e}")


def pdf_page_watermark(input_path: str, output: str, watermark_text: str = "",
                       page_number: bool = True, font_size: float = 10) -> Dict[str, Any]:
    """页码水印：每页加「第 X 页 / 共 N 页」与可选斜向文字水印。"""
    t0 = time.time()
    src = Path(input_path).resolve()
    bad = _check_pdf(src)
    if bad:
        return bad
    if _is_encrypted(src):
        return _err("E018", f"文件已加密，请先解密: {src.name}")
    out = Path(output).resolve()
    bad = _check_pdf(out, for_write=True)
    if bad:
        return bad
    backend = _backend_for("watermark")
    if not backend:
        return _err("E016", "无可用 PDF 处理库（PyMuPDF 或 pypdf+reportlab 未安装）",
                    install_command="pip install pymupdf")
    font_path, _ = find_chinese_font()
    if not font_path:
        return _err("E017", "系统中文字体缺失，无法渲染中文页码水印")
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        if backend == "pymupdf":
            import fitz
            with fitz.open(str(src)) as doc:
                total = doc.page_count
                for i, page in enumerate(doc, start=1):
                    try:
                        page.insert_font(fontname="wn", fontfile=font_path)
                        fname = "wn"
                    except Exception:
                        fname = "helv"
                    if page_number:
                        label = f"第 {i} 页 / 共 {total} 页"
                        try:
                            tw = fitz.get_text_length(label, fontname="china-s", fontsize=font_size)
                        except Exception:
                            tw = sum(font_size * (1.0 if ord(ch) > 127 else 0.55) for ch in label)
                        page.insert_text((PAGE_W - tw - 36, PAGE_H - 24), label,
                                         fontsize=font_size, fontname=fname,
                                         color=(0.25, 0.25, 0.25))
                    if watermark_text:
                        wm_size = 28
                        try:
                            page.insert_text((120, PAGE_H / 2), watermark_text,
                                             fontsize=wm_size, fontname=fname,
                                             color=(0.85, 0.85, 0.85),
                                             morph=(fitz.Point(120, PAGE_H / 2),
                                                    fitz.Matrix(-35)))
                        except Exception:
                            page.insert_text((120, PAGE_H / 2), watermark_text,
                                             fontsize=wm_size, fontname=fname,
                                             color=(0.85, 0.85, 0.85))
                try:
                    doc.subset_fonts()
                except Exception:
                    pass
                doc.save(str(out), garbage=1, deflate=True)
                pages = total
        else:
            from pypdf import PdfReader, PdfWriter
            from reportlab.pdfgen import canvas as rl_canvas
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            if font_path.lower().endswith(".ttf"):
                pdfmetrics.registerFont(TTFont("WN", font_path))
                rl_font = "WN"
            else:
                rl_font = "Helvetica"
            reader = PdfReader(str(src))
            writer = PdfWriter()
            total = len(reader.pages)
            for i, page in enumerate(reader.pages, start=1):
                buf = io.BytesIO()
                c = rl_canvas.Canvas(buf, pagesize=(float(page.mediabox.width),
                                                    float(page.mediabox.height)))
                c.setFont(rl_font, font_size)
                if page_number:
                    c.drawString(40, 20, f"第 {i} 页 / 共 {total} 页")
                if watermark_text:
                    c.setFillGray(0.85)
                    c.drawString(80, 300, watermark_text)
                c.save()
                buf.seek(0)
                overlay = PdfReader(buf).pages[0]
                page.merge_page(overlay)
                writer.add_page(page)
            with open(out, "wb") as f:
                writer.write(f)
            writer.close()
            pages = total
        return {"success": True, "command": "page-watermark", "output": str(out),
                "pages": pages, "page_number": page_number,
                "watermark_text": watermark_text, "backend": backend,
                "elapsed": round(time.time() - t0, 3)}
    except Exception as e:
        return _err("E018", f"页码水印失败（文件可能损坏或只读）: {e}")


def main():
    parser = argparse.ArgumentParser(description="PDF 三件套 v5.7.0（合并/拆分/页码水印）")
    sub = parser.add_subparsers(dest="command", required=True)

    p1 = sub.add_parser("merge", help="合并多个 PDF")
    p1.add_argument("--inputs", nargs="+", required=True)
    p1.add_argument("--output", required=True)

    p2 = sub.add_parser("split", help="按页码拆分 PDF（如 1-3,5）")
    p2.add_argument("--input", required=True)
    p2.add_argument("--pages", required=True)
    p2.add_argument("--output", required=True)

    p3 = sub.add_parser("page-watermark", help="添加页码与文字水印")
    p3.add_argument("--input", required=True)
    p3.add_argument("--output", required=True)
    p3.add_argument("--text", default="")
    p3.add_argument("--no-page-number", action="store_true")
    p3.add_argument("--font-size", type=float, default=10)

    args = parser.parse_args()
    if args.command == "merge":
        result = pdf_merge(args.inputs, args.output)
    elif args.command == "split":
        result = pdf_split(args.input, args.pages, args.output)
    elif args.command == "page-watermark":
        result = pdf_page_watermark(args.input, args.output, args.text,
                                    not args.no_page_number, args.font_size)
    else:
        result = _err("E015", f"未知子命令: {args.command}")
    print(json.dumps(result, ensure_ascii=False, default=str))
    sys.exit(0 if result.get("success") else 1)


if __name__ == "__main__":
    main()
