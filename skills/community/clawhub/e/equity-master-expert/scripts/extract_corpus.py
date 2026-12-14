#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
equity-master-expert 资料提取器
将多格式股权资料批量提取为 UTF-8 纯文本语料库，并记录元数据。

用法:
    python3 extract_corpus.py <源目录> <输出语料目录> <元数据目录>

支持: PDF / EPUB / MOBI / XLSX / XLS / PPTX / PPT / DOC / DOCX / TXT / MD
"""
import os
import sys
import re
import json
import subprocess
import tempfile
import zipfile
from pathlib import Path

PDFTOTEXT = "/opt/homebrew/bin/pdftotext"
SOFFICE = "/opt/homebrew/bin/soffice"

TEXT_EXT = {".txt", ".md", ".csv"}


def safe_name(name: str) -> str:
    return re.sub(r"[^\w\u4e00-\u9fff.-]+", "_", name).strip("_")


def run(cmd, timeout=300):
    try:
        return subprocess.run(cmd, capture_output=True, timeout=timeout)
    except Exception as e:
        return subprocess.CompletedProcess(cmd, -1, b"", str(e).encode())


def extract_pdf(src: Path, out: Path):
    r = run([PDFTOTEXT, "-layout", "-enc", "UTF-8", str(src), str(out)])
    if out.exists() and out.stat().st_size > 0:
        return "pdftotext", ""
    # 回退 PyMuPDF
    try:
        import fitz
        doc = fitz.open(str(src))
        text = "\n".join(p.get_text() for p in doc)
        out.write_text(text, encoding="utf-8")
        return "pymupdf", ""
    except Exception as e:
        return "fail", f"pdf: {e}"


def extract_epub(src: Path, out: Path):
    try:
        import lxml.html
        texts = []
        with zipfile.ZipFile(src) as z:
            names = sorted(n for n in z.namelist() if n.lower().endswith((".html", ".xhtml", ".htm")))
            for n in names:
                raw = z.read(n)
                try:
                    doc = lxml.html.fromstring(raw)
                    texts.append(doc.text_content())
                except Exception:
                    texts.append(re.sub(r"<[^>]+>", " ", raw.decode("utf-8", "ignore")))
        out.write_text("\n\n".join(texts), encoding="utf-8")
        return "zip+lxml", ""
    except Exception as e:
        return "fail", f"epub: {e}"


def extract_mobi(src: Path, out: Path):
    try:
        import mobi
        tmpdir, filepath = mobi.extract(str(src))
        p = Path(filepath)
        if p.suffix.lower() in TEXT_EXT or p.suffix.lower() == ".txt":
            out.write_text(p.read_text(encoding="utf-8", errors="ignore"), encoding="utf-8")
        else:
            # mobi 解出的通常是 html
            import lxml.html
            doc = lxml.html.fromstring(p.read_bytes())
            out.write_text(doc.text_content(), encoding="utf-8")
        return "mobi", ""
    except Exception:
        # 回退 soffice
        return extract_via_soffice(src, out, "mobi")


def extract_xlsx(src: Path, out: Path):
    try:
        import openpyxl
        wb = openpyxl.load_workbook(src, data_only=True, read_only=True)
        lines = []
        for ws in wb.worksheets:
            lines.append(f"\n===== Sheet: {ws.title} =====")
            for row in ws.iter_rows(values_only=True):
                vals = [str(c) for c in row if c is not None]
                if vals:
                    lines.append(" | ".join(vals))
        out.write_text("\n".join(lines), encoding="utf-8")
        return "openpyxl", ""
    except Exception as e:
        return "fail", f"xlsx: {e}"


def extract_xls(src: Path, out: Path):
    try:
        import xlrd
        wb = xlrd.open_workbook(str(src))
        lines = []
        for ws in wb.sheets():
            lines.append(f"\n===== Sheet: {ws.name} =====")
            for r in range(ws.nrows):
                vals = [str(ws.cell_value(r, c)) for c in range(ws.ncols) if ws.cell_value(r, c) != ""]
                if vals:
                    lines.append(" | ".join(vals))
        out.write_text("\n".join(lines), encoding="utf-8")
        return "xlrd", ""
    except Exception:
        return extract_via_soffice(src, out, "xls")


def extract_pptx(src: Path, out: Path):
    try:
        from pptx import Presentation
        prs = Presentation(str(src))
        lines = []
        for i, slide in enumerate(prs.slides, 1):
            lines.append(f"\n===== Slide {i} =====")
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        t = "".join(run.text for run in para.runs)
                        if t.strip():
                            lines.append(t)
                if getattr(shape, "has_table", False):
                    for row in shape.table.rows:
                        lines.append(" | ".join(cell.text for cell in row.cells))
        out.write_text("\n".join(lines), encoding="utf-8")
        return "python-pptx", ""
    except Exception as e:
        return "fail", f"pptx: {e}"


def extract_via_soffice(src: Path, out: Path, label: str):
    with tempfile.TemporaryDirectory() as td:
        r = run([SOFFICE, "--headless", "--convert-to", "txt:Text (encoded):UTF8",
                 "--outdir", td, str(src)], timeout=180)
        candidates = list(Path(td).glob("*.txt"))
        if candidates:
            out.write_text(candidates[0].read_text(encoding="utf-8", errors="ignore"), encoding="utf-8")
            return "soffice", ""
    return "fail", f"{label}: soffice 转换失败"


def extract_doc(src: Path, out: Path):
    # macOS textutil 对 doc 效果好
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / (safe_name(src.stem) + ".txt")
        r = run(["/usr/bin/textutil", "-convert", "txt", "-encoding", "UTF-8",
                 "-output", str(tmp), str(src)], timeout=120)
        if tmp.exists() and tmp.stat().st_size > 0:
            out.write_text(tmp.read_text(encoding="utf-8", errors="ignore"), encoding="utf-8")
            return "textutil", ""
    return extract_via_soffice(src, out, "doc")


def extract_ppt(src: Path, out: Path):
    return extract_via_soffice(src, out, "ppt")


def main():
    if len(sys.argv) < 4:
        print("用法: python3 extract_corpus.py <源目录> <语料目录> <元数据目录>")
        sys.exit(1)
    src_dir, corpus_dir, meta_dir = map(Path, sys.argv[1:4])
    corpus_dir.mkdir(parents=True, exist_ok=True)
    meta_dir.mkdir(parents=True, exist_ok=True)

    files = sorted(p for p in src_dir.rglob("*") if p.is_file())
    records = []
    for i, src in enumerate(files, 1):
        ext = src.suffix.lower()
        name = safe_name(src.stem)
        idx = f"{i:02d}"
        out = corpus_dir / f"{idx}__{name}.txt"
        meta = {"index": i, "source_file": str(src), "source_name": src.name,
                "ext": ext, "size_bytes": src.stat().st_size, "corpus_file": out.name}
        if ext in TEXT_EXT:
            out.write_text(src.read_text(encoding="utf-8", errors="ignore"), encoding="utf-8")
            meta["method"], meta["error"] = "copy", ""
        elif ext == ".pdf":
            meta["method"], meta["error"] = extract_pdf(src, out)
        elif ext == ".epub":
            meta["method"], meta["error"] = extract_epub(src, out)
        elif ext == ".mobi":
            meta["method"], meta["error"] = extract_mobi(src, out)
        elif ext == ".xlsx":
            meta["method"], meta["error"] = extract_xlsx(src, out)
        elif ext == ".xls":
            meta["method"], meta["error"] = extract_xls(src, out)
        elif ext == ".pptx":
            meta["method"], meta["error"] = extract_pptx(src, out)
        elif ext == ".ppt":
            meta["method"], meta["error"] = extract_ppt(src, out)
        elif ext in {".doc", ".docx"}:
            meta["method"], meta["error"] = extract_doc(src, out)
        else:
            meta["method"], meta["error"] = "skip", f"不支持的扩展名 {ext}"

        if out.exists():
            txt = out.read_text(encoding="utf-8", errors="ignore")
            meta["chars"] = len(txt)
            meta["lines"] = txt.count("\n") + 1
            # 供摘要用的前2000字
            meta["preview"] = txt[:2000]
        else:
            meta["chars"] = 0
            meta["lines"] = 0
            meta["preview"] = ""
        meta["status"] = "ok" if meta["chars"] > 0 else "fail"
        records.append(meta)
        flag = "OK" if meta["status"] == "ok" else "FAIL"
        print(f"[{i:02d}/{len(files)}] {flag:4} {meta['method']:10} {meta['chars']:>8}字  {src.name[:50]}")

    manifest = meta_dir / "manifest.json"
    manifest.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = sum(1 for r in records if r["status"] == "ok")
    print(f"\n完成: {ok}/{len(records)} 成功; 清单 -> {manifest}")


if __name__ == "__main__":
    main()
