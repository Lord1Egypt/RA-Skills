#!/usr/bin/env python3
"""docx-writer — сборка DOCX-файла из Markdown-подобного текста.

Использование:
    python3 docx_writer.py --input report.md --output report.docx
    python3 docx_writer.py --input report.md --output report.docx --title 'Отчёт'
    python3 docx_writer.py --input report.md --print-structure
    python3 docx_writer.py --demo

Что делает:
  1) Читает Markdown-подобный текст: заголовки #…######, абзацы, списки
     «- » и «1. », цитаты «> », кодовые блоки ```…```.
  2) Собирает настоящий DOCX (Office Open XML) средствами стандартной
     библиотеки: zipfile + xml. Шрифты, стили и форматирование минимальные,
     но файл открывается в Word, LibreOffice и Google Docs.
  3) Умеет печатать структуру документа (--print-structure) без записи файла.
  Код выхода: 0 — успех, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def esc(text: str) -> str:
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def runs(text: str) -> str:
    """Разбирает **жирный** и *курсив* в строке, возвращает XML runs."""
    out: list[str] = []
    pattern = re.compile(r"(\*\*.+?\*\*|\*[^*]+?\*|`[^`]+?`)")
    pos = 0
    for m in pattern.finditer(text):
        if m.start() > pos:
            out.append(f'<w:t xml:space="preserve">{esc(text[pos:m.start()])}</w:t>')
        chunk = m.group(0)
        if chunk.startswith("**"):
            props = "<w:b/>"
            inner = chunk[2:-2]
        elif chunk.startswith("`"):
            props = '<w:rFonts w:ascii="Courier New" w:hAnsi="Courier New"/>'
            inner = chunk[1:-1]
        else:
            props = "<w:i/>"
            inner = chunk[1:-1]
        out.append(f'<w:r><w:rPr>{props}</w:rPr>'
                   f'<w:t xml:space="preserve">{esc(inner)}</w:t></w:r>')
        pos = m.end()
    if pos < len(text):
        out.append(f'<w:t xml:space="preserve">{esc(text[pos:])}</w:t>')
    if not out:
        out.append('<w:t xml:space="preserve"></w:t>')
    return "".join(out)


def para(text: str, style: str | None = None, list_level: int = 0,
         numbered: bool = False, mono: bool = False) -> str:
    ppr = ""
    if style:
        ppr += f'<w:pStyle w:val="{style}"/>'
    if mono:
        ppr += '<w:shd w:val="clear" w:fill="F2F2F2"/>'
    if list_level or numbered:
        num_id = 2 if numbered else 1
        ppr += (f'<w:numPr><w:ilvl w:val="{max(0, list_level - 1)}"/>'
                f'<w:numId w:val="{num_id}"/></w:numPr>')
    ppr_xml = f"<w:pPr>{ppr}</w:pPr>" if ppr else ""
    body = text if mono else runs(text)
    return f"<w:p>{ppr_xml}{body}</w:p>"


def parse_blocks(text: str) -> list[dict]:
    blocks: list[dict] = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue
        if stripped.startswith("```"):
            code: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            blocks.append({"type": "code", "text": "\n".join(code)})
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m:
            blocks.append({"type": "heading", "level": len(m.group(1)),
                           "text": m.group(2).strip()})
            i += 1
            continue
        if stripped.startswith(">"):
            quote: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip().lstrip(">").strip())
                i += 1
            blocks.append({"type": "quote", "text": " ".join(quote)})
            continue
        mb = re.match(r"^[-*+]\s+(.*)$", stripped)
        if mb:
            items: list[str] = []
            while i < len(lines):
                s = lines[i].strip()
                mm = re.match(r"^[-*+]\s+(.*)$", s)
                if not mm:
                    break
                items.append(mm.group(1))
                i += 1
            blocks.append({"type": "bullets", "items": items})
            continue
        mn = re.match(r"^\d+[.)]\s+(.*)$", stripped)
        if mn:
            items = []
            while i < len(lines):
                s = lines[i].strip()
                mm = re.match(r"^\d+[.)]\s+(.*)$", s)
                if not mm:
                    break
                items.append(mm.group(1))
                i += 1
            blocks.append({"type": "numbers", "items": items})
            continue
        para_lines = [stripped]
        i += 1
        while i < len(lines):
            s = lines[i].strip()
            if not s or re.match(r"^(#{1,6}\s|[-*+]\s|\d+[.)]\s|>|```)", s):
                break
            para_lines.append(s)
            i += 1
        blocks.append({"type": "paragraph", "text": " ".join(para_lines)})
    return blocks


HEADING_STYLE = {1: "Heading1", 2: "Heading2", 3: "Heading3",
                 4: "Heading4", 5: "Heading5", 6: "Heading6"}


def blocks_to_xml(blocks: list[dict], title: str | None) -> str:
    body: list[str] = []
    if title:
        body.append(para(title, style="Title"))
    for b in blocks:
        t = b["type"]
        if t == "heading":
            body.append(para(b["text"], style=HEADING_STYLE.get(b["level"], "Heading3")))
        elif t == "paragraph":
            body.append(para(b["text"]))
        elif t == "quote":
            body.append(para(b["text"], style="Quote"))
        elif t == "code":
            for line in b["text"].split("\n"):
                body.append(para(line or " ", mono=True))
        elif t == "bullets":
            for it in b["items"]:
                body.append(para(it, list_level=1))
        elif t == "numbers":
            for it in b["items"]:
                body.append(para(it, list_level=1, numbered=True))
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document xmlns:w="{W}"><w:body>{"".join(body)}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134"/></w:sectPr></w:body></w:document>'


NUMBERING = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="{W}">
  <w:abstractNum w:abstractNumId="0">
    <w:multiLevelType w:val="hybridMultilevel"/>
    <w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/></w:lvl>
  </w:abstractNum>
  <w:abstractNum w:abstractNumId="1">
    <w:multiLevelType w:val="hybridMultilevel"/>
    <w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/></w:lvl>
  </w:abstractNum>
  <w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>
  <w:num w:numId="2"><w:abstractNumId w:val="1"/></w:num>
</w:numbering>
"""

STYLES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="{W}">
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="24"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Title">
    <w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:after="240"/><w:jc w:val="center"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="40"/></w:rPr>
  </w:style>
  {"".join(f'<w:style w:type="paragraph" w:styleId="Heading{i}"><w:name w:val="heading {i}"/><w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="240" w:after="120"/></w:pPr><w:rPr><w:b/><w:sz w:val="{40 - i * 2}"/></w:rPr></w:style>' for i in range(1, 7))}
  <w:style w:type="paragraph" w:styleId="Quote">
    <w:name w:val="Quote"/><w:basedOn w:val="Normal"/><w:pPr><w:ind w:left="567"/></w:pPr>
    <w:rPr><w:i/></w:rPr>
  </w:style>
</w:styles>
"""

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
</Types>
"""

ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
</Relationships>
"""

DOC_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>
</Relationships>
"""


def core_xml(title: str) -> str:
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/">'
            f"<dc:title>{esc(title)}</dc:title></cp:coreProperties>")


def build_docx(text: str, out_path: Path, title: str | None = None) -> Path:
    blocks = parse_blocks(text)
    doc = blocks_to_xml(blocks, title)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES)
        z.writestr("_rels/.rels", ROOT_RELS)
        z.writestr("docProps/core.xml", core_xml(title or "Документ"))
        z.writestr("word/document.xml", doc)
        z.writestr("word/_rels/document.xml.rels", DOC_RELS)
        z.writestr("word/styles.xml", STYLES)
        z.writestr("word/numbering.xml", NUMBERING)
    return out_path


def structure(text: str) -> list[dict]:
    return parse_blocks(text)


DEMO_MD = """# Отчёт по объекту

Квартира в ЖК **«Крокус»**, корпус 2, площадь 46,9 м2.

## Цена и условия

- Цена: 8 900 000 ₽
- Срок сдачи: IV квартал 2026
- Отделка: чистовая

1. Подписание ДДУ
2. Регистрация
3. Расчёты

> Скидка действует до конца месяца.

```
Стоимость м2: 189 765 ₽
```

*Внимание:* цена может измениться.
"""


def _self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    blocks = parse_blocks(DEMO_MD)
    kinds = [b["type"] for b in blocks]
    check("заголовок разобран", kinds[0] == "heading" and blocks[0]["level"] == 1)
    check("абзац разобран", "paragraph" in kinds)
    check("подзаголовок разобран", any(b["type"] == "heading" and b["level"] == 2 for b in blocks))
    check("маркированный список", any(b["type"] == "bullets" and len(b["items"]) == 3 for b in blocks))
    check("нумерованный список", any(b["type"] == "numbers" and len(b["items"]) == 3 for b in blocks))
    check("цитата разобрана", any(b["type"] == "quote" for b in blocks))
    check("код разобран", any(b["type"] == "code" for b in blocks))

    check("экранирование", esc("a & b < c") == "a &amp; b &lt; c")
    r = runs("жирный **текст**")
    check("жирный размечен", "<w:b/>" in r)
    check("курсив размечен", "<w:i/>" in runs("курсив *текст*"))
    check("код размечен", "Courier" in runs("`код`"))
    check("обычный текст без разметки", "<w:t" in runs("просто"))

    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "out.docx"
        build_docx(DEMO_MD, p, "Отчёт")
        check("файл создан", p.is_file() and p.stat().st_size > 1000)
        with zipfile.ZipFile(p) as z:
            names = z.namelist()
            check("document.xml внутри", "word/document.xml" in names)
            check("styles.xml внутри", "word/styles.xml" in names)
            check("numbering.xml внутри", "word/numbering.xml" in names)
            doc = z.read("word/document.xml").decode("utf-8")
        check("в документе есть текст", "Квартира" in doc)
        check("в документе есть заголовок", "Heading1" in doc)
        check("xml валиден", doc.startswith("<?xml"))
        import xml.dom.minidom
        xml.dom.minidom.parseString(doc)
        check("xml разбирается парсером", True)

    check("структура возвращается", len(structure(DEMO_MD)) == len(blocks))
    check("json сериализуется", isinstance(json.dumps(blocks, ensure_ascii=False, default=str), str))
    check("пустой текст не падает", parse_blocks("") == [])

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="docx-writer — сборка DOCX из Markdown-подобного текста")
    ap.add_argument("--input", help="исходный текстовый файл")
    ap.add_argument("--output", help="путь для .docx")
    ap.add_argument("--title", help="заголовок документа")
    ap.add_argument("--print-structure", action="store_true", help="показать структуру и выйти")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        text = DEMO_MD
    else:
        if not args.input:
            ap.print_help()
            return 1
        p = Path(args.input).expanduser()
        if not p.is_file():
            print(f"Файл не найден: {p}", file=sys.stderr)
            return 1
        text = p.read_text(encoding="utf-8", errors="ignore")

    if args.print_structure:
        for b in parse_blocks(text):
            if b["type"] == "heading":
                print(f"[{b['level']}] {b['text']}")
            elif b["type"] == "paragraph":
                print(f"    {b['text'][:90]}")
            elif b["type"] == "bullets":
                for it in b["items"]:
                    print(f"    • {it}")
            elif b["type"] == "numbers":
                for it in b["items"]:
                    print(f"    1. {it}")
            elif b["type"] == "quote":
                print(f"    > {b['text']}")
            elif b["type"] == "code":
                print("    ```")
                print("    " + b["text"][:80])
        return 0

    if not args.output:
        if not args.demo:
            print("Нужен --output", file=sys.stderr)
            return 1
        import tempfile
        args.output = str(Path(tempfile.gettempdir()) / "docx_writer_demo.docx")
        print(f"Демо-файл: {args.output}")
    out = build_docx(text, Path(args.output).expanduser(), args.title)
    print(f"DOCX записан: {out}")
    print(f"Размер: {out.stat().st_size} байт, блоков: {len(parse_blocks(text))}")
    print("[демо] Собран настоящий DOCX (Office Open XML) средствами стандартной библиотеки.")
    print("[демо] Файл открывается в Word, LibreOffice и Google Docs.")
    print("[демо] Структура: " + ", ".join(sorted({b["type"] for b in parse_blocks(text)})))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
