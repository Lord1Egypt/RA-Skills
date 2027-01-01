# -*- coding: utf-8 -*-
"""PDF 链路体验补强（P2，纯标准库 + 选装渲染器，零子进程、只读复核）。

补三块可解释性：
  1) 引擎状态：渲染器（pymupdf / pypdfium2）、进程内 OCR、可嵌入中文字体是否就绪，
     未就绪时给出可执行提示，而不是把降级藏在「扫描件」标记后面；
  2) 降级原因：加密件 / 无文本层 / 超页上限 / OCR 失败逐条给出可解释 code；
  3) 逐页 OCR 复核：只读返回每页文本（含页码与来源），供前端对照原件核对；
     不覆盖、不生成任意路径文件，路径仍由 pathguard 守卫。
"""
import os

import pdfocr
import pdfout

MAX_PDF_BYTES = 32 * 1024 * 1024
MAX_REVIEW_PAGES = 30

PDF_STATUS_STRINGS = {
    "v2.ps_title": {"zh": "PDF 识别引擎状态", "en": "PDF recognition engine"},
    "v2.ps_ready": {"zh": "就绪：{r} · 进程内 OCR · 中文字体可用", "en": "Ready: {r} · in-process OCR · CJK font available"},
    "v2.ps_no_renderer": {"zh": "未装 PDF 渲染器：扫描版 PDF 仅标记为扫描件（可选 `pip install pymupdf`）", "en": "No PDF renderer: scanned PDFs are flagged only (optional: pip install pymupdf)"},
    "v2.ps_no_font": {"zh": "未找到可嵌入中文字体：报销汇总 PDF 将降级为 ASCII 页脚", "en": "No embeddable CJK font: reimbursement PDF falls back to ASCII footer"},
    "v2.ps_no_ocr": {"zh": "未检测到进程内 OCR 引擎", "en": "In-process OCR engine unavailable"},
    "v2.ps_pages": {"zh": "查看逐页识别", "en": "Review pages"},
    "v2.ps_path_ph": {"zh": "归档 PDF 路径（只读复核）", "en": "Archived PDF path (read-only)"},
    "v2.ps_page": {"zh": "第 {n} 页", "en": "Page {n}"},
    "v2.ps_src_text": {"zh": "文本层", "en": "Text layer"},
    "v2.ps_src_ocr": {"zh": "OCR 识别", "en": "OCR"},
    "v2.ps_encrypted": {"zh": "已加密：无法提取文本或并入报销包", "en": "Encrypted: text extraction and packing unavailable"},
    "v2.ps_scanned": {"zh": "扫描件：未提取到可检索文字", "en": "Scanned: no searchable text extracted"},
    "v2.ps_limit": {"zh": "超出页数上限，仅处理前 {n} 页", "en": "Page limit reached; only first {n} pages processed"},
}


def status(renderer_fn=None, font_fn=None, ocr_fn=None):
    """返回引擎就绪状态与可解释降级提示。"""
    renderer = (renderer_fn or pdfocr.available)()
    font = (font_fn or pdfout.find_cjk_font)()
    if callable(ocr_fn):
        try:
            ocr = bool(ocr_fn())
        except Exception:
            ocr = False
    elif ocr_fn is not None:
        ocr = bool(ocr_fn)
    else:
        ocr = True
    reasons = []
    if not renderer:
        reasons.append("no_renderer")
    if font is None:
        reasons.append("no_font")
    if not ocr:
        reasons.append("no_ocr")
    return {"ok": True, "renderer": renderer or "", "ocr": ocr,
            "cjk_font": bool(font), "ready": not reasons, "reasons": reasons}


def explain_meta(meta, ocr_reasons=()):
    """把 pdf_meta 与 OCR 降级整理成前端可显示的原因 code 列表。"""
    meta = meta or {}
    out = []
    if meta.get("encrypted"):
        out.append("encrypted")
    if meta.get("scanned"):
        out.append("scanned")
    pages = meta.get("pages")
    if isinstance(pages, (int, float)) and pages > pdfocr.PDF_OCR_MAX_PAGES:
        out.append("limit")
    for r in ocr_reasons or ():
        if r not in out:
            out.append(r)
    return out


def _module():
    import wechat_manager as m
    return m


def page_review(path, m=None):
    """只读复核单份 PDF 的逐页文本；路径必须过授权守卫。"""
    m = m or _module()
    if not isinstance(path, str) or not path:
        return {"ok": False, "error": "invalid_path", "pages": []}
    ok, _reason = m._guard_input(path)
    if not ok or not os.path.isfile(path):
        return {"ok": False, "error": "unauthorized", "pages": []}
    try:
        if os.path.getsize(path) > MAX_PDF_BYTES:
            return {"ok": False, "error": "too_large", "pages": []}
    except OSError:
        return {"ok": False, "error": "unreadable", "pages": []}
    try:
        meta = pdfout.pdf_meta_file(path) or {}
        if meta.get("encrypted"):
            return {"ok": False, "error": "encrypted", "pages": []}
    except Exception:
        meta = {}
    try:
        pt = pdfout.page_texts(path)
    except Exception:
        pt = []
    if pt and any(str(p).strip() for p in pt):
        source = "text"
        pages = [str(p or "")[:4000] for p in pt[:MAX_REVIEW_PAGES]]
    else:
        source = "ocr"
        try:
            pages = [str(t or "")[:4000]
                     for t in pdfocr._ocr_pages(path, m.ocr_image)[:MAX_REVIEW_PAGES]]
        except Exception:
            pages = []
    out = [{"page": i + 1, "text": t,
            "source": "ocr" if source == "ocr" and t else ("empty" if not t else "text")}
           for i, t in enumerate(pages)]
    return {"ok": True, "source": source, "pages": out,
            "reasons": explain_meta(meta),
            "truncated": bool(meta.get("pages") and meta["pages"] > MAX_REVIEW_PAGES)}
