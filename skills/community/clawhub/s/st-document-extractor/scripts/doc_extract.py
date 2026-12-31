#!/usr/bin/env python3
"""document-extractor: документы (PDF/DOCX/XLSX/PPTX/TXT/MD/HTML) -> markdown + оценка токенов.

Использование:
    python3 doc_extract.py FILE [--out out.md] [--tokens] [--budget N] [--demo]
Только стандартная библиотека. Сеть и внешние API не нужны.
"""
from __future__ import annotations
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))
import argparse, html, io, json, re, sys, zipfile, zlib
from pathlib import Path
from xml.etree import ElementTree as ET

W="{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
S="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
A="{http://schemas.openxmlformats.org/drawingml/2006/main}"
P="{http://schemas.openxmlformats.org/presentationml/2006/main}"

def est_tokens(text):
    """Детерминированная ОЦЕНКА токенов: латиница ~4 симв./токен, кириллица ~2."""
    lat=len(re.findall(r"[A-Za-z0-9]",text)); cyr=len(re.findall(r"[А-Яа-яЁё]",text)); other=len(text)-lat-cyr
    return int(round(lat/4+cyr/2+other/2.5))+1

def from_text(t): return t
def from_html(t):
    t=re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>"," ",t)
    t=re.sub(r"(?i)<br\s*/?>","\n",t); t=re.sub(r"(?i)</(p|div|li|tr|h[1-6])>","\n",t)
    t=re.sub(r"(?i)<li[^>]*>","- ",t); t=re.sub(r"(?i)<h1[^>]*>","# ",t); t=re.sub(r"(?i)<h2[^>]*>","## ",t)
    t=re.sub(r"<[^>]+>"," ",t); t=html.unescape(t)
    return re.sub(r"\n{3,}","\n\n",t).strip()
def from_docx(data):
    z=zipfile.ZipFile(io.BytesIO(data)); out=[]
    x=ET.fromstring(z.read("word/document.xml"))
    for p in x.iter(W+"p"):
        t="".join(n.text or "" for n in p.iter(W+"t"))
        style=p.find(W+"pPr/"+W+"pStyle")
        if t.strip():
            if style is not None and "Heading" in (style.get(W+"val") or ""):
                lvl=re.search(r"(\d+)",style.get(W+"val")); n=int(lvl.group(1)) if lvl else 1
                out.append("#"*min(n,6)+" "+t.strip())
            else: out.append(t.strip())
    return "\n\n".join(out)
def from_xlsx(data):
    z=zipfile.ZipFile(io.BytesIO(data)); shared=[]
    if "xl/sharedStrings.xml" in z.namelist():
        sx=ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in sx.iter(S+"si"): shared.append("".join(t.text or "" for t in si.iter(S+"t")))
    out=[]
    for nm in sorted(n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$",n)):
        sx=ET.fromstring(z.read(nm)); rows=[]
        for row in sx.iter(S+"row"):
            vals=[]
            for c in row.iter(S+"c"):
                v=c.find(S+"v"); t=c.get("t")
                if v is None: vals.append(""); continue
                vals.append(shared[int(v.text)] if t=="s" else (v.text or ""))
            rows.append(vals)
        if rows:
            out.append("### "+nm.split("/")[-1].replace(".xml",""))
            out.append("| "+" | ".join(rows[0])+" |")
            out.append("|"+"---|"*len(rows[0]))
            for r in rows[1:]: out.append("| "+" | ".join(r)+" |")
    return "\n\n".join(out)
def from_pptx(data):
    z=zipfile.ZipFile(io.BytesIO(data)); out=[]
    for nm in sorted(n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$",n)):
        x=ET.fromstring(z.read(nm)); texts=[t.text or "" for t in x.iter(A+"t")]
        out.append("## "+nm.split("/")[-1].replace(".xml",""))
        out.append("\n".join(t for t in texts if t.strip()))
    return "\n\n".join(out)
def from_pdf(data):
    out=[]
    for m in re.finditer(rb"stream\r?\n(.*?)endstream",data,re.S):
        raw=m.group(1)
        try: raw=zlib.decompress(raw)
        except Exception: pass
        for tm in re.finditer(rb"\((?:\\.|[^\\()])*\)",raw):
            s=tm.group(0)[1:-1]
            s=re.sub(rb"\\([()\\])",rb"\1",s)
            try: out.append(s.decode("latin-1"))
            except Exception: pass
    text=" ".join(out)
    return text if text.strip() else "В PDF не найден текстовый слой — нужен OCR (этот скилл OCR не делает)."
def extract(path):
    data=path.read_bytes(); ext=path.suffix.lower()
    if ext==".pdf": return from_pdf(data),"pdf"
    if ext==".docx": return from_docx(data),"docx"
    if ext==".xlsx": return from_xlsx(data),"xlsx"
    if ext==".pptx": return from_pptx(data),"pptx"
    if ext in (".html",".htm"): return from_html(data.decode("utf-8","ignore")),"html"
    return from_text(data.decode("utf-8","ignore")),"text"
def main():
    ap=argparse.ArgumentParser(description="Извлечение текста и структуры из документов")
    ap.add_argument("file",nargs="?",help="файл документа")
    ap.add_argument("--out",help="куда сохранить markdown")
    ap.add_argument("--tokens",action="store_true",help="показать оценку токенов")
    ap.add_argument("--budget",type=int,help="лимит токенов: код 3, если превышен")
    ap.add_argument("--demo",action="store_true")
    a=ap.parse_args()
    if a.demo:
        md="# Демо\n\nТекст из документа: 8 000 ₽ за м², срок 3 месяца.\n\n- пункт 1\n- пункт 2"
        fmt="demo"
    else:
        if not a.file:
            ap.print_help(); return 2
        p=Path(a.file)
        if not p.exists():
            print("Файл не найден: %s"%p,file=sys.stderr); return 2
        md,fmt=extract(p)
    if a.out:
        Path(a.out).write_text(md,encoding="utf-8"); print("Записан: %s"%a.out)
    else:
        print(md)
    tk=est_tokens(md)
    if a.demo:
        print("\n[демо] Извлечён текст и таблицы из демо-документа.")
        print("[демо] Ориентировочно %d токенов текста (оценка, не счётчик провайдера)." % tk)
        print("[демо] Код выхода 0 — успех, 3 — превышен бюджет токенов.")
    if a.tokens or a.budget:
        print("\n[оценка] ~%d токенов (оценка, не счётчик провайдера)"%tk,file=sys.stderr)
    if a.budget and tk>a.budget:
        print("Бюджет превышен: %d > %d"%(tk,a.budget),file=sys.stderr); return 3
    return 0
if __name__=="__main__": sys.exit(main())
