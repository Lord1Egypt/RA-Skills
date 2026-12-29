#!/usr/bin/env python3
"""米赋诊断报告 - 材料文字提取工具
用法:
  python extract_materials.py <文件1> [文件2 ...] [--out 合并输出.txt]

支持: .pdf (含逐页), .docx (含表格), .txt/.md
扫描件PDF文字层为空时输出提示(需改用视觉模型OCR)。
"""
import sys
import os


def extract_pdf(path):
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    doc = fitz.open(path)
    parts = [f"===== {os.path.basename(path)} | PAGES: {len(doc)} ====="]
    empty_pages = 0
    for i, page in enumerate(doc):
        t = page.get_text().strip()
        if not t:
            empty_pages += 1
            t = f"[第{i+1}页无可提取文字层——扫描件,请用视觉模型OCR]"
        parts.append(f"----- PAGE {i+1} -----\n{t}")
    if empty_pages:
        parts.append(f"[提示: 共{empty_pages}页无文字层, 属扫描件, 需OCR]")
    return "\n".join(parts)


def extract_docx(path):
    from docx import Document
    doc = Document(path)
    parts = [f"===== {os.path.basename(path)} | DOCX ====="]
    for p in doc.paragraphs:
        t = p.text.strip()
        if t:
            parts.append(t)
    for i, tb in enumerate(doc.tables):
        parts.append(f"----- TABLE {i+1} ({len(tb.rows)}x{len(tb.columns)}) -----")
        for row in tb.rows:
            parts.append(" | ".join(c.text.strip().replace("\n", " / ") for c in row.cells))
    return "\n".join(parts)


def extract_text(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        return f"===== {os.path.basename(path)} | TXT =====\n" + f.read()


def main():
    args = sys.argv[1:]
    out_path = None
    if "--out" in args:
        i = args.index("--out")
        out_path = args[i + 1]
        args = args[:i] + args[i + 2:]
    if not args:
        print(__doc__)
        sys.exit(1)

    chunks = []
    for path in args:
        ext = os.path.splitext(path)[1].lower()
        try:
            if ext == ".pdf":
                chunks.append(extract_pdf(path))
            elif ext == ".docx":
                chunks.append(extract_docx(path))
            elif ext in (".txt", ".md"):
                chunks.append(extract_text(path))
            else:
                chunks.append(f"[不支持的格式: {path}]")
        except Exception as e:  # noqa: BLE001
            chunks.append(f"[提取失败 {path}: {e}]")

    result = "\n\n".join(chunks)
    if out_path:
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(result)
        print(f"已写出: {out_path} ({len(result)} 字符)")
    else:
        print(result)


if __name__ == "__main__":
    main()
