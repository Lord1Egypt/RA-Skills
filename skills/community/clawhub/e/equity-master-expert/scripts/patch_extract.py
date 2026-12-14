#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""补提器：处理 HTML 政策原文 + 扫描版 PDF 的 OCR。"""
import os, re, sys, json, subprocess, tempfile
from pathlib import Path

SRC = Path("/Users/wdj/Downloads/股权文件夹 2")
CORPUS = Path("/Users/wdj/WorkBuddy/2026-12-13-20-13-24/.equity-build/corpus")
META = Path("/Users/wdj/WorkBuddy/2026-12-13-20-13-24/.equity-build/meta/manifest.json")
SOFFICE = "/opt/homebrew/bin/soffice"


def html_to_text(p: Path) -> str:
    raw = p.read_text(encoding="utf-8", errors="ignore")
    raw = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", raw)
    try:
        import lxml.html
        t = lxml.html.fromstring(raw).text_content()
    except Exception:
        t = re.sub(r"<[^>]+>", " ", raw)
    t = re.sub(r"&nbsp;", " ", t)
    t = re.sub(r"&[a-z]+;", " ", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n\n", t)
    return t.strip()


def ocr_pdf(src: Path, out: Path) -> tuple:
    # ocrmypdf 生成带文本层的临时PDF，再 pdftotext
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "ocr.pdf"
        r = subprocess.run(
            ["ocrmypdf", "--language", "chi_sim+eng", "--rotate-pages",
             "--deskew", "--skip-text", "--jobs", "4", "--quiet",
             str(src), str(tmp)],
            capture_output=True, timeout=1200,
        )
        if tmp.exists() and tmp.stat().st_size > 0:
            subprocess.run(["/opt/homebrew/bin/pdftotext", "-layout", "-enc", "UTF-8",
                            str(tmp), str(out)], timeout=300)
            if out.exists() and out.stat().st_size > 0:
                return "ocrmypdf", ""
        return "fail", f"ocrmypdf rc={r.returncode}: {r.stderr.decode('utf-8','ignore')[-200:]}"


def ppt_via_soffice(src: Path, out: Path) -> tuple:
    with tempfile.TemporaryDirectory() as td:
        r = subprocess.run([SOFFICE, "--headless", "--convert-to", "pdf",
                            "--outdir", td, str(src)], capture_output=True, timeout=300)
        pdfs = list(Path(td).glob("*.pdf"))
        if pdfs:
            txt = out.with_suffix(".pdf.txt")
            subprocess.run(["/opt/homebrew/bin/pdftotext", "-layout", "-enc", "UTF-8",
                            str(pdfs[0]), str(txt)], timeout=300)
            if txt.exists() and txt.stat().st_size > 0:
                out.write_text(txt.read_text(encoding="utf-8", errors="ignore"), encoding="utf-8")
                return "soffice+pdftotext", ""
    return "fail", "soffice ppt 转换失败"


def safe_name(name):
    import re
    return re.sub(r"[^\w\u4e00-\u9fff.-]+", "_", name).strip("_")


def main():
    records = json.loads(META.read_text(encoding="utf-8"))
    by_name = {r["source_name"]: r for r in records}
    patched = 0

    # 1. HTML 政策原文
    htmls = [p for p in SRC.rglob("*.html")]
    print(f"[HTML] 发现 {len(htmls)} 份政策原文")
    for p in htmls:
        rec = by_name.get(p.name)
        if not rec:
            continue
        text = html_to_text(p)
        out = CORPUS / rec["corpus_file"]
        out.write_text(text, encoding="utf-8")
        rec.update(method="lxml", status="ok" if len(text) > 0 else "fail",
                   chars=len(text), lines=text.count("\n") + 1,
                   preview=text[:2000], error="")
        patched += 1
        print(f"  OK {len(text):>7}字  {p.name[:55]}")

    # 2. 扫描版 PDF（正文 < 1000 字的大文件）
    scans = [r for r in records if r["ext"] == ".pdf" and 0 < r["chars"] < 1000
             and r["size_bytes"] > 5 * 1024 * 1024]
    print(f"\n[OCR] 发现 {len(scans)} 份扫描版PDF")
    for rec in scans:
        src = Path(rec["source_file"])
        out = CORPUS / rec["corpus_file"]
        print(f"  处理中: {src.name[:55]} ({rec['size_bytes']//1024//1024}MB) ...")
        method, err = ocr_pdf(src, out)
        if out.exists():
            txt = out.read_text(encoding="utf-8", errors="ignore")
            rec.update(method=method, status="ok" if len(txt) > 0 else "fail",
                       chars=len(txt), lines=txt.count("\n") + 1,
                       preview=txt[:2000], error=err)
            print(f"  {method} {len(txt)}字")
        else:
            rec.update(method=method, status="fail", error=err)
            print(f"  FAIL {err}")
        patched += 1

    # 3. PPT via soffice（若有）
    ppts = [r for r in records if r["ext"] == ".ppt" and r["status"] == "fail"]
    for rec in ppts:
        src = Path(rec["source_file"])
        out = CORPUS / rec["corpus_file"]
        method, err = ppt_via_soffice(src, out)
        if out.exists():
            txt = out.read_text(encoding="utf-8", errors="ignore")
            rec.update(method=method, status="ok", chars=len(txt),
                       lines=txt.count("\n") + 1, preview=txt[:2000], error="")
            print(f"[PPT] OK {len(txt)}字 {src.name[:50]}")
        else:
            rec.update(method=method, status="fail", error=err)
            print(f"[PPT] FAIL {err}")
        patched += 1

    META.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    ok = sum(1 for r in records if r["status"] == "ok")
    real = [r for r in records if not r["source_name"].startswith(".DS_Store")]
    real_ok = sum(1 for r in real if r["status"] == "ok")
    print(f"\n补提 {patched} 份。清单: {ok}/{len(records)} ok；有效文件 {real_ok}/{len(real)} ok")


if __name__ == "__main__":
    main()
