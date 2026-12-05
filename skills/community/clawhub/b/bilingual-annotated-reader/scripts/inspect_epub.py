#!/usr/bin/env python3
"""
Inspect an EPUB's table of contents / spine, locate inline footnote markers,
and extract clean paragraphs to JSON.
Uses Python 3 standard library only (zero third-party packages required).
"""

import argparse
import html
import json
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path


def list_entries(epub_path: Path):
    with zipfile.ZipFile(epub_path, "r") as z:
        for name in z.namelist():
            if name.endswith((".xhtml", ".html", ".htm", ".ncx", ".opf")):
                print(name)


def print_toc(epub_path: Path):
    with zipfile.ZipFile(epub_path, "r") as z:
        ncx_names = [n for n in z.namelist() if n.endswith(".ncx")]
        if not ncx_names:
            print("No .ncx TOC found. Listing HTML entries:")
            list_entries(epub_path)
            return
        raw = z.read(ncx_names[0]).decode("utf-8", errors="replace")
        raw_no_ns = re.sub(r'\sxmlns="[^"]+"', "", raw, count=1)
        root = ET.fromstring(raw_no_ns)

        def walk(node, depth=0):
            for np in node.findall("navPoint"):
                label = "".join(np.findtext("navLabel/text") or "").strip()
                content = np.find("content")
                src = content.attrib.get("src", "") if content is not None else ""
                indent = "  " * depth
                print(f"{indent}- {label}  [{src}]")
                walk(np, depth + 1)

        nav_map = root.find("navMap")
        if nav_map is not None:
            walk(nav_map)


def slice_xhtml(xhtml_str: str, start_id: str = "", end_id: str = "") -> str:
    if start_id:
        m_start = re.search(rf'id=["\']{re.escape(start_id)}["\']', xhtml_str)
        if not m_start:
            raise ValueError(f"start_id {start_id!r} not found")
        start_pos = xhtml_str.rfind("<", 0, m_start.start())
        xhtml_str = xhtml_str[max(0, start_pos):]
    if end_id:
        m_end = re.search(rf'id=["\']{re.escape(end_id)}["\']', xhtml_str)
        if not m_end:
            raise ValueError(f"end_id {end_id!r} not found")
        end_pos = xhtml_str.rfind("<", 0, m_end.start())
        xhtml_str = xhtml_str[:max(0, end_pos)]
    return xhtml_str


def clean_xhtml_to_paragraphs(xhtml_str: str, start_id: str = "", end_id: str = "") -> list[str]:
    xhtml_str = slice_xhtml(xhtml_str, start_id=start_id, end_id=end_id)
    body_m = re.search(r"<body[^>]*>(.*)</body>", xhtml_str, re.S | re.I)
    body = body_m.group(1) if body_m else xhtml_str
    body = re.sub(
        r'<div[^>]*>\s*<p><a href="https://oceanofpdf\.com".*?</div>',
        "",
        body,
        flags=re.S | re.I,
    )
    blocks = re.findall(r"<(?:p|h[1-6])[^>]*>.*?</(?:p|h[1-6])>", body, flags=re.S | re.I)
    paras = []
    for b in blocks:
        s = re.sub(r"<(/?)(?:i|em)\b[^>]*>", r"<\1em>", b, flags=re.I)
        s = re.sub(r"<(/?)sup\b[^>]*>", r"<\1sup>", s, flags=re.I)
        s = re.sub(r"<(?!/?(?:em|sup)\b)[^>]+>", "", s)
        s = html.unescape(s)
        s = s.replace("\xa0", " ").replace("\xad", "")
        s = re.sub(r"\s+", " ", s).strip()
        if s:
            paras.append(s)
    return paras


def extract_footnote_defs(full_xhtml: str) -> dict[str, str]:
    """Collect footnote definitions from common EPUB footnote blocks."""
    defs = {}
    # Pattern 1: <p class="fnote"><a ...>(1)</a> text</p> or similar
    for m in re.finditer(
        r'<p[^>]*class=["\'][^"\']*(?:fnote|footnote|note)[^"\']*["\'][^>]*>(.*?)</p>',
        full_xhtml,
        flags=re.S | re.I,
    ):
        txt = re.sub(r"<[^>]+>", "", html.unescape(m.group(1))).replace("\xa0", " ")
        txt = re.sub(r"\s+", " ", txt).strip()
        num_m = re.match(r"[\[(]?(\d+)[\])]?\s*(.*)", txt)
        if num_m:
            defs[num_m.group(1)] = num_m.group(2)
    # Pattern 2: <div id="fn1"> or <li id="note-1">
    if not defs:
        for m in re.finditer(
            r'<(?:div|li|aside|p)[^>]*id=["\'](?:fn|note|ch|endnote)[-_]?(\d+)["\'][^>]*>(.*?)</(?:div|li|aside|p)>',
            full_xhtml,
            flags=re.S | re.I,
        ):
            txt = re.sub(r"<[^>]+>", "", html.unescape(m.group(2))).replace("\xa0", " ")
            txt = re.sub(r"\s+", " ", txt).strip()
            defs[m.group(1)] = txt
    return defs


def show_inline_notes(paras: list[str], full_xhtml: str):
    """Print each paragraph's inline note marker alongside its surrounding text and definition."""
    defs = extract_footnote_defs(full_xhtml)
    found = 0
    for idx, p in enumerate(paras, 1):
        for m in re.finditer(r"<sup>\(?(\d+)\)?</sup>|\[\^?(\d+)\]", p):
            num = m.group(1) or m.group(2)
            start = max(0, m.start() - 25)
            end = min(len(p), m.end() + 25)
            ctx = p[start:end]
            fn_text = defs.get(num, "(footnote definition not matched automatically; inspect end of XHTML)")
            print(f"  [Para {idx:02d}] Note ({num}) near: ...{ctx}...")
            print(f"           Text: {fn_text}")
            found += 1
    if not found:
        print("  No inline note markers (<sup>(N)</sup> or [N]) found in extracted paragraphs.")


def main():
    parser = argparse.ArgumentParser(description="Inspect EPUB TOC and extract paragraphs to JSON.")
    parser.add_argument("--epub", required=True, type=Path, help="Path to .epub file")
    parser.add_argument("--toc", action="store_true", help="Print EPUB table of contents")
    parser.add_argument("--list", action="store_true", help="List HTML/NCX/OPF entries")
    parser.add_argument("--entry", help="Internal path in EPUB (e.g. OEBPS/Text/Section0004.xhtml)")
    parser.add_argument("--start-id", default="", help="Optional HTML id to start extraction")
    parser.add_argument("--end-id", default="", help="Optional HTML id to stop extraction (exclusive)")
    parser.add_argument("--skip-first", type=int, default=0, help="Skip first N paragraphs (e.g. title)")
    parser.add_argument("--strip-sup-notes", action="store_true", help="Remove inline <sup>(1)</sup> markers")
    parser.add_argument("--show-notes", action="store_true", help="Print inline note anchors and footnote definitions")
    parser.add_argument("--polish-en", action="store_true", help="Convert ' -- ' to em-dash and '. . .' to ellipsis")
    parser.add_argument("--out", type=Path, help="Output JSON file path")
    args = parser.parse_args()

    if args.list:
        list_entries(args.epub)
        return
    if args.toc:
        print_toc(args.epub)
        return

    if not args.entry:
        parser.error("Specify --toc, --list, or --entry")

    with zipfile.ZipFile(args.epub, "r") as z:
        raw = z.read(args.entry).decode("utf-8", errors="replace")

    paras = clean_xhtml_to_paragraphs(raw, start_id=args.start_id, end_id=args.end_id)
    if args.skip_first:
        paras = paras[args.skip_first :]

    if args.show_notes:
        print("Inline Footnotes Detected:")
        show_inline_notes(paras, raw)

    cleaned = []
    for p in paras:
        if args.strip_sup_notes:
            p = re.sub(r"<sup>\(\d+\)</sup>", "", p)
        if args.polish_en:
            p = p.replace(" -- ", " — ")
            p = re.sub(r"\.\s+\.\s+\.", "…", p)
            p = re.sub(r"\s+…", "…", p)
        cleaned.append(p)

    if args.skip_first < 0:
        parser.error("--skip-first must be >= 0")

    if args.out:
        if args.out.is_symlink():
            raise ValueError(f"Refusing to write to symlink target: {args.out}")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(cleaned, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Extracted {len(cleaned)} paragraphs -> {args.out}")
        if cleaned:
            print(f"  First [1]: {cleaned[0][:90]}")
            print(f"  Last  [{len(cleaned)}]: {cleaned[-1][:90]}")
    elif not args.show_notes:
        for idx, p in enumerate(cleaned, 1):
            print(f"[{idx:02d}] {p}")


if __name__ == "__main__":
    main()
