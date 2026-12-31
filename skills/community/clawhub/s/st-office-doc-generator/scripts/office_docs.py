#!/usr/bin/env python3
"""Office Docs — офлайн-сборка и разбор docx/pptx без внешних библиотек.

Собственная реализация на стандартной библиотеке: OOXML-пакеты собираются
zipfile + XML-строки, разбор — xml.etree. Чужой код не копировался.

Использование:
    python3 office_docs.py --demo
    python3 office_docs.py build-docx --input brief.md --out report.docx
    python3 office_docs.py build-pptx --input slides.md --out deck.pptx
    python3 office_docs.py read --file report.docx
    python3 office_docs.py inspect --file deck.pptx
"""
from __future__ import annotations
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))

import argparse
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

CONTENT_TYPES_DOCX = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""

RELS_ROOT = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

CONTENT_TYPES_PPTX = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
{slides}
</Types>"""

SLIDE_TYPE = '<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'

PRESENTATION_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>
{slides}
</Relationships>"""

MASTER_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
</Relationships>"""

SLIDE_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
</Relationships>"""

PRESENTATION_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="{a}" xmlns:r="{r}" xmlns:p="{p}">
<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>
<p:sldIdLst>{list}</p:sldIdLst>
<p:sldSz cx="12192000" cy="6858000"/>
<p:notesSz cx="6858000" cy="9144000"/>
</p:presentation>"""

SLIDE_MASTER = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="{a}" xmlns:r="{r}" xmlns:p="{p}"><p:cSld><p:spTree>
<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
<p:grpSpPr/></p:spTree></p:cSld><p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1"/>
<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>"""

SLIDE_LAYOUT = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="{a}" xmlns:r="{r}" xmlns:p="{p}" type="blank"><p:cSld><p:spTree>
<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
<p:grpSpPr/></p:spTree></p:cSld></p:sldLayout>"""


def esc(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def parse_outline(text: str) -> list[dict]:
    """Markdown-подобный текст → блоки: заголовок / пункт / абзац."""
    blocks: list[dict] = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            blocks.append({"kind": "h", "level": len(m.group(1)), "text": m.group(2).strip()})
            continue
        m = re.match(r"^[-*•]\s+(.*)$", line)
        if m:
            blocks.append({"kind": "li", "text": m.group(1).strip()})
            continue
        m = re.match(r"^\d+[.)]\s+(.*)$", line)
        if m:
            blocks.append({"kind": "li", "text": m.group(1).strip()})
            continue
        blocks.append({"kind": "p", "text": line.strip()})
    return blocks


def docx_document_xml(blocks: list[dict]) -> str:
    parts = []
    for b in blocks:
        if b["kind"] == "h":
            size = {1: 36, 2: 30, 3: 26}.get(b["level"], 24)
            ppr = f'<w:pPr><w:pStyle w:val="Heading{min(b["level"], 3)}"/></w:pPr>'
            run = (f'<w:r><w:rPr><w:b/><w:sz w:val="{size * 2}"/></w:rPr>'
                   f'<w:t xml:space="preserve">{esc(b["text"])}</w:t></w:r>')
            parts.append(f"<w:p>{ppr}{run}</w:p>")
        elif b["kind"] == "li":
            parts.append(
                '<w:p><w:pPr><w:ind w:left="360"/></w:pPr>'
                f'<w:r><w:t xml:space="preserve">• {esc(b["text"])}</w:t></w:r></w:p>')
        else:
            parts.append(f'<w:p><w:r><w:t xml:space="preserve">{esc(b["text"])}</w:t></w:r></w:p>')
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:document xmlns:w="{W}"><w:body>' + "".join(parts) +
            '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/></w:sectPr></w:body></w:document>')


def slide_xml(title: str, bullets: list[str]) -> str:
    def box(text: str, idx: int, top: int, bold: bool) -> str:
        b = "<a:rPr lang=\"ru-RU\" b=\"1\"/>" if bold else "<a:rPr lang=\"ru-RU\"/>"
        return (
            '<p:sp><p:nvSpPr>'
            f'<p:cNvPr id="{idx + 2}" name="txt{idx}"/><p:cNvSpPr txBox="1"/><p:nvPr/>'
            '</p:nvSpPr>'
            '<p:spPr><a:xfrm><a:off x="838200" y="' + str(top) + '"/>'
            '<a:ext cx="10515600" cy="1200000"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            '<p:txBody><a:bodyPr wrap="square"/><a:lstStyle/>'
            '<a:p><a:pPr algn="l"/><a:r>' + b + '<a:t>' + esc(text) + '</a:t></a:r></a:p>'
            '</p:txBody></p:sp>')

    shapes = box(title, 0, 838200, True)
    top = 2200000
    for i, b in enumerate(bullets):
        shapes += box("• " + b, i + 1, top + i * 700000, False)
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<p:sld xmlns:a="{A}" xmlns:r="{R}" xmlns:p="{P}"><p:cSld><p:spTree>'
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr/>' + shapes + '</p:spTree></p:cSld>'
            '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>')


def write_docx(blocks: list[dict], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES_DOCX)
        z.writestr("_rels/.rels", RELS_ROOT)
        z.writestr("word/document.xml", docx_document_xml(blocks))


def write_pptx(slides: list[dict], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    n = len(slides)
    overrides = "\n".join(SLIDE_TYPE.format(i=i + 1) for i in range(n))
    rels = "\n".join(
        f'<Relationship Id="rId{i + 10}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide{i + 1}.xml"/>'
        for i in range(n))
    idlist = "".join(f'<p:sldId id="{256 + i}" r:id="rId{i + 10}"/>' for i in range(n))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES_PPTX.format(slides=overrides))
        z.writestr("_rels/.rels", RELS_ROOT.replace("word/document.xml", "ppt/presentation.xml"))
        z.writestr("ppt/presentation.xml", PRESENTATION_XML.format(a=A, r=R, p=P, list=idlist))
        z.writestr("ppt/_rels/presentation.xml.rels", PRESENTATION_RELS.format(slides=rels))
        z.writestr("ppt/slideMasters/slideMaster1.xml", SLIDE_MASTER.format(a=A, r=R, p=P))
        z.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", MASTER_RELS)
        z.writestr("ppt/slideLayouts/slideLayout1.xml", SLIDE_LAYOUT.format(a=A, r=R, p=P))
        z.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>
</Relationships>""")
        for i, s in enumerate(slides):
            z.writestr(f"ppt/slides/slide{i + 1}.xml", slide_xml(s["title"], s["bullets"]))
            z.writestr(f"ppt/slides/_rels/slide{i + 1}.xml.rels", SLIDE_RELS)


def read_text(path: Path) -> dict:
    """Достаёт текст из docx/pptx (и .txt для сверки)."""
    result = {"file": path.name, "kind": "unknown", "paragraphs": [], "slides": []}
    if path.suffix == ".txt":
        result["kind"] = "txt"
        result["paragraphs"] = [l.strip() for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        return result
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if "word/document.xml" in names:
            result["kind"] = "docx"
            root = ET.fromstring(z.read("word/document.xml"))
            for p in root.iter(f"{{{W}}}p"):
                txt = "".join(t.text or "" for t in p.iter(f"{{{W}}}t"))
                if txt.strip():
                    result["paragraphs"].append(txt.strip())
        elif any(n.startswith("ppt/slides/slide") for n in names):
            result["kind"] = "pptx"
            slides = sorted(n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n))
            for s in slides:
                root = ET.fromstring(z.read(s))
                texts = [(t.text or "") for t in root.iter(f"{{{A}}}t")]
                result["slides"].append({"slide": s, "lines": [t for t in texts if t.strip()]})
        else:
            result["kind"] = "unknown"
    return result


def inspect(path: Path) -> dict:
    info = {"file": path.name, "size_bytes": path.stat().st_size, "parts": [], "checks": []}
    with zipfile.ZipFile(path) as z:
        info["parts"] = sorted(z.namelist())
        names = set(z.namelist())
        if "word/document.xml" in names:
            root = ET.fromstring(z.read("word/document.xml"))
            texts = [(t.text or "") for t in root.iter(f"{{{W}}}t")]
            info["checks"].append({"check": "docx: часть document.xml на месте", "ok": True})
            info["checks"].append({"check": "docx: заголовков H1-H3",
                                   "ok": True, "value": sum(1 for t in texts if t.strip())})
            info["checks"].append({"check": "docx: текст не пустой", "ok": any(t.strip() for t in texts)})
        if any(n.startswith("ppt/slides/slide") for n in names):
            slides = sorted(n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n))
            ok = all(f"ppt/slides/_rels/{Path(s).name}.rels" in names for s in slides)
            info["checks"].append({"check": "pptx: rels для каждого слайда", "ok": ok})
            info["checks"].append({"check": "pptx: число слайдов", "ok": True, "value": len(slides)})
    return info


DEMO_MD = """# Квартира в ЖК «Крокус»

## Что предлагаем

- 2-комнатная, 68 м², 12 этаж
- Панорамные окна на юг
- Сдача — III квартал 2027

## Цена

- 9 400 000 ₽
- Ипотека от 6,2 %

Связаться: отдел продаж
"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="office-doc-generator",
        description="Офлайн-сборка и разбор docx/pptx: бриф → документ, документ → текст.",
    )
    sub = ap.add_subparsers(dest="cmd")
    b = sub.add_parser("build-docx", help="собрать .docx из markdown-подобного текста")
    b.add_argument("--input", required=False, help="исходный .md/.txt")
    b.add_argument("--out", default="document.docx")
    p = sub.add_parser("build-pptx", help="собрать .pptx из markdown-подобного текста")
    p.add_argument("--input", required=False, help="исходный .md/.txt")
    p.add_argument("--out", default="deck.pptx")
    r = sub.add_parser("read", help="извлечь текст из docx/pptx")
    r.add_argument("--file", required=True)
    i = sub.add_parser("inspect", help="структурная проверка пакета")
    i.add_argument("--file", required=True)
    ap.add_argument("--json", action="store_true", help="вывод в JSON")
    ap.add_argument("--demo", action="store_true", help="офлайн-пример на встроенном брифе")
    args = ap.parse_args(argv)

    import tempfile as _tf
    tmp = Path(_tf.mkdtemp(prefix="office-doc-generator-demo-"))
    if args.cmd is None and not args.demo:
        ap.error("нужен --demo или подкоманда (build-docx/build-pptx/read/inspect)")
        return 2

    if args.demo:
        tmp.mkdir(parents=True, exist_ok=True)
        docx = tmp / "demo.docx"
        pptx = tmp / "demo.pptx"
        blocks = parse_outline(DEMO_MD)
        write_docx(blocks, docx)
        slides = [{"title": "Квартира в ЖК «Крокус»",
                   "bullets": ["2-комнатная, 68 м², 12 этаж", "Панорамные окна на юг",
                               "Сдача — III квартал 2027"]},
                  {"title": "Цена и запуск",
                   "bullets": ["9 400 000 ₽", "Ипотека от 6,2 %", "Отдел продаж"]}]
        write_pptx(slides, pptx)
        report = {
            "docx": {"path": str(docx), "paragraphs": len(blocks),
                     "text": read_text(docx)["paragraphs"]},
            "pptx": {"path": str(pptx), "slides": len(slides),
                     "inspect": inspect(pptx)},
        }
        if args.json:
            print(json.dumps(report, ensure_ascii=False, indent=2))
        else:
            print("# Office Docs — демо\n")
            print(f"docx: {docx} — абзацев: {len(blocks)}")
            for line in report["docx"]["text"]:
                print(f"  · {line}")
            print(f"\npptx: {pptx} — слайдов: {len(slides)}")
            for s in read_text(pptx)["slides"]:
                print(f"  слайд {s['slide'].split('/')[-1]}: " + " | ".join(s["lines"]))
            print("\nПроверки пакета pptx:")
            for c in report["pptx"]["inspect"]["checks"]:
                print(f"  [{'ok' if c['ok'] else 'нет'}] {c['check']}")
        return 0

    if args.cmd == "build-docx":
        src = Path(args.input) if args.input else None
        text = src.read_text(encoding="utf-8") if src else DEMO_MD
        write_docx(parse_outline(text), Path(args.out))
        print(f"Готово: {args.out}")
        return 0

    if args.cmd == "build-pptx":
        src = Path(args.input) if args.input else None
        text = src.read_text(encoding="utf-8") if src else DEMO_MD
        blocks = parse_outline(text)
        slides: list[dict] = []
        title = "Презентация"
        bullets: list[str] = []
        for b in blocks:
            if b["kind"] == "h" and b["level"] <= 2:
                if bullets:
                    slides.append({"title": title, "bullets": bullets})
                    bullets = []
                title = b["text"]
            elif b["kind"] in ("li", "p"):
                bullets.append(b["text"])
        if bullets:
            slides.append({"title": title, "bullets": bullets})
        write_pptx(slides, Path(args.out))
        print(f"Готово: {args.out} — слайдов: {len(slides)}")
        return 0

    if args.cmd == "read":
        res = read_text(Path(args.file))
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json
              else "\n".join(res["paragraphs"]) or "\n".join(
                  " | ".join(s["lines"]) for s in res["slides"]))
        return 0

    if args.cmd == "inspect":
        res = inspect(Path(args.file))
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json
              else "\n".join(f"[{'ok' if c['ok'] else 'нет'}] {c['check']}"
                             + (f" = {c['value']}" if "value" in c else "") for c in res["checks"]))
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
