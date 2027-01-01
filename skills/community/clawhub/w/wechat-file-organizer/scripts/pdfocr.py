# -*- coding: utf-8 -*-
"""pdfocr — 扫描版 PDF OCR 兜底（P1，2026-12-31，纯标准库 + 选装渲染器）。

PDF 页面光栅化是纯 stdlib 做不到的事，因此做成**选装增强**：探测到
pymupdf(fitz) 或 pypdfium2 任一渲染库即启用；两者都未安装时所有入口
返回空，调用方回退到「扫描件标记」的现状行为（P2 已落地）。

管线：无文本层 PDF → 逐页渲染为 PNG（内置 stdlib PNG 编码器，不依赖
Pillow）→ 复用 ocr_image 进程内 OCR（Windows.Media.Ocr / libtesseract
C API，零子进程）→ 逐页拼接。页数上限防索引耗时失控；临时 PNG
即用即删。加密件由调用方先行拦截，本模块不尝试解密。
"""

import os
import re
import struct
import threading
import zlib

import invoice  # v2.7 发票识别（SCANNED_PDF_MARK）
import pdfout  # P1-PDF 元数据（加密判定）

_PNG_SIG = b"\x89PNG\r\n\x1a\n"
PDF_OCR_MAX_PAGES = 3      # 扫描件通常 1～2 页；上限防大合同拖慢索引
PDF_OCR_MAX_DIM = 1700     # 渲染最长边像素上限（A4 约 145dpi，OCR 够用）

_RENDERER = None
_RENDERER_LOCK = threading.Lock()


def _pymupdf():
    """加载 PyMuPDF：优先新顶级模块 pymupdf，老版本回退 fitz。

    PyMuPDF 2.x 对 ``import fitz`` 发 FutureWarning（建议优先 ``import pymupdf``）；
    先试新名即可消除警告，同时保留对旧版 PyMuPDF 的兼容。
    """
    try:
        import pymupdf
        return pymupdf
    except ImportError:
        import fitz
        return fitz


def available():
    """探测可选 PDF 渲染器：优先 pymupdf(fitz)，其次 pypdfium2。

    返回渲染器名称（"pymupdf" / "pypdfium2"）或 ""（未安装）。
    只探测一次，进程内缓存；探测结果可在测试中替换。
    """
    global _RENDERER
    with _RENDERER_LOCK:
        if _RENDERER is None:
            name = ""
            try:
                mod = _pymupdf()
                if hasattr(mod, "open"):
                    name = "pymupdf"
            except Exception:
                pass
            if not name:
                try:
                    import pypdfium2  # noqa: F401
                    name = "pypdfium2"
                except Exception:
                    pass
            _RENDERER = name
        return _RENDERER


def _chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))


def _png_from_raw(buf, w, h, stride, n, bgr):
    """原始像素缓冲 → PNG（RGB 8bit）字节串。

    bgr=True 表示字节序为 BGR/BGRA（pdfium 家族），False 为 RGB（fitz）。
    stride 允许行尾填充；n=4 时丢弃 alpha。全部用带步长切片搬移，避免逐像素循环。
    """
    if w <= 0 or h <= 0 or n not in (3, 4):
        raise ValueError("bad pixmap")
    step = stride or n * w
    n3 = 3 * w
    rgb = bytearray(n3 * h)
    src = memoryview(buf)
    for y in range(h):
        row = src[y * step:y * step + n * w]
        dst = y * n3
        if bgr:
            rgb[dst:dst + n3:3] = row[2::n]
            rgb[dst + 1:dst + n3:3] = row[1::n]
            rgb[dst + 2:dst + n3:3] = row[0::n]
        else:
            rgb[dst:dst + n3:3] = row[0::n]
            rgb[dst + 1:dst + n3:3] = row[1::n]
            rgb[dst + 2:dst + n3:3] = row[2::n]
    raw = bytearray()
    for y in range(h):
        raw += b"\x00" + rgb[y * n3:(y + 1) * n3]   # 每行前置 filter 0
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    return (_PNG_SIG + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 3))
            + _chunk(b"IEND", b""))


def _fitz_pngs(path, max_pages, max_dim):
    mod = _pymupdf()
    out = []
    doc = mod.open(path)
    try:
        for page in doc:
            if len(out) >= max_pages:
                break
            rect = page.rect
            z = min(2.0, max_dim / max(rect.width, rect.height, 1.0))
            pix = page.get_pixmap(matrix=mod.Matrix(z, z), alpha=False)
            out.append(_png_from_raw(pix.samples, pix.width, pix.height,
                                     pix.stride, 3, bgr=False))
    finally:
        try:
            doc.close()
        except Exception:
            pass
    return out


def _pdfium_pngs(path, max_pages, max_dim):
    import pypdfium2 as pdfium
    out = []
    doc = pdfium.PdfDocument(path)
    try:
        for page in doc:
            if len(out) >= max_pages:
                break
            w_pt = max(page.get_width(), 1.0)
            h_pt = max(page.get_height(), 1.0)
            z = min(2.0, max_dim / max(w_pt, h_pt))
            bmp = page.render(scale=z)
            n = getattr(bmp, "n_channels", 4 if bmp.mode in (2, 4) else 3)
            out.append(_png_from_raw(bmp.buffer, bmp.width, bmp.height,
                                     bmp.stride, n, bgr=True))
    finally:
        try:
            doc.close()
        except Exception:
            pass
    return out


def render_pngs(path, max_pages=PDF_OCR_MAX_PAGES, max_dim=PDF_OCR_MAX_DIM):
    """渲染前 max_pages 页为 PNG 字节列表；无渲染器/打开失败/超限返回 []。不抛异常。"""
    name = available()
    if not name:
        return []
    try:
        if name == "pymupdf":
            return _fitz_pngs(path, max_pages, max_dim)
        return _pdfium_pngs(path, max_pages, max_dim)
    except Exception:
        return []


def _ocr_pages(path, ocr_fn, max_pages=PDF_OCR_MAX_PAGES):
    """逐页渲染 → OCR → 每页归一化文本列表（无渲染器/失败返回 []）。

    临时 PNG 用完即删；CJK 逐字空格归一按页进行（页间不跨页合并）。
    """
    pngs = render_pngs(path, max_pages)
    if not pngs:
        return []
    import tempfile
    out = []
    for png in pngs:
        fd, tmp = tempfile.mkstemp(suffix=".png", prefix="wfo_pdfocr_")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(png)
            t = (ocr_fn(tmp) or "").strip()
        finally:
            try:
                os.unlink(tmp)
            except OSError:
                pass
        out.append(re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", t))
    return out


def ocr_pdf(path, ocr_fn, max_pages=PDF_OCR_MAX_PAGES):
    """扫描件 PDF 兜底：逐页渲染 → ocr_fn(临时 PNG 路径) → 归一拼接。

    ocr_fn 为 wechat_manager.ocr_image；无渲染器、渲染失败或全页
    都识别不出文字时返回 ""。临时 PNG 用完即删，绝不残留。
    """
    text = "\n".join(t for t in _ocr_pages(path, ocr_fn, max_pages) if t).strip()
    return text


def extract_pdf_pages(path, text_fn, ocr_fn):
    """extract_pdf 的分页增强版：返回 (text, source, pages)。

    pages 为逐页文本 list[str]（用于检索命中页定位）；文本层按页树
    逐页提取（pdfout.page_texts），其口径覆盖不到的整文提不出来时回退
    text_fn 且 pages=None；OCR 兜底路径 pages 为逐页 OCR 文本；加密/
    扫描件标记路径 pages=None。
    """
    try:
        pt = pdfout.page_texts(path)
    except Exception:
        pt = []
    if pt and any(p.strip() for p in pt):        # 页存在但全空 → 视为无文本层
        return "\n".join(pt), "pdf", pt
    text = text_fn(path) or ""
    if text:
        return text, "pdf", None
    try:
        if pdfout.pdf_meta_file(path).get("encrypted"):
            return "[PDF 已加密：无法提取文本]", "pdf", None
    except Exception:
        pass
    pages = [t for t in _ocr_pages(path, ocr_fn) if t]
    if pages:
        return "\n".join(pages), "pdf-ocr", pages
    # 扫描件标记：静默失败变可解释结果，搜「扫描件」即可列出全部无文本层 PDF
    return "[%s：未提取到可检索文字]" % invoice.SCANNED_PDF_MARK, "pdf", None


def extract_pdf(path, text_fn, ocr_fn):
    """extract_content 的整个 PDF 分支（P1-PDF + P2 标记 + P1 OCR 兜底）。

    返回 (text, source)：文本层 → (文本, "pdf")；加密 → (提示, "pdf")；
    无文本层且装了渲染器 → (OCR 文本, "pdf-ocr")；否则 → (扫描件标记, "pdf")。
    """
    text, source, _pages = extract_pdf_pages(path, text_fn, ocr_fn)
    return text, source
