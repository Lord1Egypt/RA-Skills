#!/usr/bin/env python3
"""Export a Hollywood-standard formatted screenplay (.docx) from Markdown or JSON."""

import argparse
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt


def _add_page_number(run) -> None:
    fld_char1 = OxmlElement("w:fldChar")
    fld_char1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_char2 = OxmlElement("w:fldChar")
    fld_char2.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char1)
    run._r.append(instr)
    run._r.append(fld_char2)


def _configure_doc(doc: Document, lang: str, page_numbers: bool) -> tuple[str, str]:
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11.0)
    section.top_margin = Inches(1.0)
    section.bottom_margin = Inches(1.0)
    section.left_margin = Inches(1.5)
    section.right_margin = Inches(1.0)

    latin_font = "Courier New"
    cjk_font = "Songti SC" if lang == "zh" else "Courier New"

    normal = doc.styles["Normal"]
    normal.font.name = latin_font
    normal.font.size = Pt(12)
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), cjk_font)

    if page_numbers:
        header = section.header
        hp = header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hrun = hp.add_run()
        hrun.font.name = latin_font
        hrun.font.size = Pt(11)
        _add_page_number(hrun)

    return latin_font, cjk_font


def _add_styled_p(
    doc: Document,
    text: str,
    left_in: float = 0.0,
    right_in: float = 0.0,
    bold: bool = False,
    italic: bool = False,
    align=WD_ALIGN_PARAGRAPH.LEFT,
    space_before: int = 0,
    space_after: int = 6,
    font_size: int = 12,
) -> None:
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.left_indent = Inches(left_in)
    pf.right_indent = Inches(right_in)
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(font_size)


def _parse_markdown_lines(text: str) -> dict:
    title = "UNTITLED SCREENPLAY"
    writer = ""
    elements: list[dict] = []
    lines = text.splitlines()
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# ") and title == "UNTITLED SCREENPLAY":
            title = line[2:].strip()
            continue
        if line.lower().startswith("writer:") or line.lower().startswith("written by:"):
            writer = line.split(":", 1)[-1].strip()
            continue
        if re.match(r"^(INT\.|EXT\.|INT/EXT\.|I/E\.)", line, re.I):
            elements.append({"type": "slug", "text": line.upper() if line[0].isascii() else line})
        elif re.match(r"^(FADE IN|FADE OUT|CUT TO:|DISSOLVE TO:|SMASH CUT TO:)", line, re.I):
            elements.append({"type": "transition", "text": line})
        elif line.startswith("@"):
            elements.append({"type": "character", "text": line[1:].strip()})
        elif line.startswith("(") and line.endswith(")"):
            elements.append({"type": "parenthetical", "text": line})
        elif elements and elements[-1]["type"] in {"character", "parenthetical"}:
            elements.append({"type": "dialogue", "text": line})
        else:
            elements.append({"type": "action", "text": line})
    return {"title": title, "writer": writer, "cover": True, "elements": elements, "appendices": []}


def build_docx(payload: dict, output_path: Path, lang: str, page_numbers: bool) -> None:
    doc = Document()
    _configure_doc(doc, lang, page_numbers)

    if payload.get("cover", True):
        _add_styled_p(doc, "", space_before=140, space_after=12)
        _add_styled_p(
            doc,
            payload.get("title", "SCREENPLAY"),
            bold=True,
            align=WD_ALIGN_PARAGRAPH.CENTER,
            font_size=18,
            space_after=16,
        )
        if payload.get("writer"):
            label = "Written by "
            _add_styled_p(doc, f"{label}{payload['writer']}", align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
        if payload.get("date"):
            _add_styled_p(doc, str(payload["date"]), align=WD_ALIGN_PARAGRAPH.CENTER, space_after=12)
        doc.add_page_break()

    for item in payload.get("elements", []):
        etype = item.get("type", "action").lower()
        text = str(item.get("text", "")).strip()
        if not text:
            continue
        if etype == "slug":
            _add_styled_p(doc, text, bold=True, space_before=14, space_after=6)
        elif etype == "action":
            _add_styled_p(doc, text, space_after=8)
        elif etype == "character":
            _add_styled_p(doc, text, left_in=2.2, bold=True, space_before=8, space_after=0)
        elif etype == "parenthetical":
            _add_styled_p(doc, text, left_in=1.6, right_in=1.6, italic=True, space_before=0, space_after=0)
        elif etype == "dialogue":
            _add_styled_p(doc, text, left_in=1.0, right_in=1.5, space_before=0, space_after=6)
        elif etype == "transition":
            _add_styled_p(doc, text, align=WD_ALIGN_PARAGRAPH.RIGHT, bold=True, space_before=8, space_after=8)
        else:
            _add_styled_p(doc, text, space_after=6)

    for app in payload.get("appendices", []):
        doc.add_page_break()
        _add_styled_p(doc, str(app.get("title", "Appendix")), bold=True, font_size=14, space_after=10)
        for para in str(app.get("content", "")).splitlines():
            if para.strip():
                _add_styled_p(doc, para.strip(), space_after=6, font_size=11)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Export a standard screenplay JSON or Markdown file to a Hollywood-formatted .docx document."
    )
    parser.add_argument("--input", required=True, help="Input .json or .md screenplay file path")
    parser.add_argument("--output", required=True, help="Output .docx file path")
    parser.add_argument("--lang", default="en", choices=["zh", "en"])
    parser.add_argument("--no-page-numbers", action="store_true", help="Disable header page numbers")
    args = parser.parse_args()

    in_path = Path(args.input)
    raw = in_path.read_text(encoding="utf-8")
    payload = json.loads(raw) if in_path.suffix.lower() == ".json" else _parse_markdown_lines(raw)
    build_docx(payload, Path(args.output), args.lang, not args.no_page_numbers)
    print(f"Exported screenplay DOCX -> {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
