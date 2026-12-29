#!/usr/bin/env python3
"""Convert a WhatsApp chat export (the .zip, the folder, or the .txt) into a readable HTML page with photos, a PDF,
a CSV for Excel, Markdown and JSON, plus a report with message counts and the export file's SHA-256 fingerprint.

    python chat_export.py "WhatsApp Chat - Ana.zip" --out ana/ --me "Sam"
    python chat_export.py _chat.txt --out out/ --from 2025-01-01 --to 2025-06-30 --sender Ana --sender Sam
    python chat_export.py chat.zip --out out/ --formats pdf,csv --date-order mdy

--sender matches whole names (any case); add --sender-partial to match part of a name.
Options: --formats html,pdf,csv,md,json (default all), --embed (photos inside the HTML, one file),
--font PATH (TrueType font for the PDF), --title TEXT. Standard library only; nothing is uploaded.
"""
import argparse
import hashlib
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chat_parse import parse, read_export  # noqa: E402
from chat_writers import safe, write_csv, write_html, write_json, write_md, write_pdf  # noqa: E402

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export", help="WhatsApp export: .zip, folder or .txt")
    ap.add_argument("--out", default="whatsapp-export")
    ap.add_argument("--me", help="your name as it appears in the chat (your messages go on the right)")
    ap.add_argument("--from", dest="start")
    ap.add_argument("--to", dest="end")
    ap.add_argument("--sender", action="append", default=[], help="whole name, any case (repeatable)")
    ap.add_argument("--sender-partial", action="store_true", help="--sender matches part of a name")
    ap.add_argument("--formats", default="html,pdf,csv,md,json")
    ap.add_argument("--date-order", choices=["dmy", "mdy", "ymd"])
    ap.add_argument("--embed", action="store_true")
    ap.add_argument("--font")
    ap.add_argument("--title")
    a = ap.parse_args(argv)
    try:
        text, media, name, raw = read_export(a.export)
    except (OSError, ValueError) as e:
        sys.exit(f"{a.export}: {e}")
    msgs, info = parse(text, a.date_order)
    if not msgs:
        print(info["problems"][0])
        return 1
    people = []
    for m in msgs:
        if m["sender"] and m["sender"] not in people:
            people.append(m["sender"])
    if a.me and a.me not in people:
        close = [p for p in people if a.me.lower() in p.lower()]
        if len(close) == 1:
            a.me = close[0]
        else:
            print(f"--me {a.me!r} isn't a sender here; senders: {', '.join(people)}")
            return 2
    sel = msgs
    if a.start:
        sel = [m for m in sel if m["ts"].date() >= date.fromisoformat(a.start)]
    if a.end:
        sel = [m for m in sel if m["ts"].date() <= date.fromisoformat(a.end)]
    if a.sender:
        want = {s.strip().lower() for s in a.sender}
        hit = (lambda n: any(w in n for w in want)) if a.sender_partial else (lambda n: n in want)
        for w in want:
            if not any((w in p.lower()) if a.sender_partial else w == p.lower() for p in people):
                print(f"--sender {w!r} matches no sender; senders: {', '.join(people)}")
        sel = [m for m in sel if m["sender"] and hit(m["sender"].lower())]
    if not sel:
        print("No messages match those filters.")
        return 1
    title = a.title or (f"WhatsApp chat: {name}" if name else "WhatsApp chat: " + ", ".join(people[:4]))
    digest = hashlib.sha256(open(a.export, "rb").read()).hexdigest() if os.path.isfile(a.export) else hashlib.sha256(raw).hexdigest()
    text_digest = hashlib.sha256(raw).hexdigest()
    counts = {}
    for m in sel:
        if m["sender"]:
            counts[m["sender"]] = counts.get(m["sender"], 0) + 1
    meta = [f"{len(sel)} messages, {sel[0]['ts']:%d %b %Y} to {sel[-1]['ts']:%d %b %Y}",
            "Participants: " + ", ".join(f"{p} ({n})" for p, n in sorted(counts.items(), key=lambda x: -x[1])),
            f"Source: {os.path.basename(a.export)} · SHA-256 {digest[:16]}… · {info['format']} export"]
    os.makedirs(a.out, exist_ok=True)
    fm = set(x.strip() for x in a.formats.split(","))
    saved = missing = 0
    pdfinfo = None
    if "html" in fm:
        saved, missing = write_html(sel, a.out, title, a.me, media, a.embed, meta)
    if "pdf" in fm:
        pdfinfo = write_pdf(sel, a.out, title, a.me, a.font, meta, media)
    base = os.path.join(a.out, safe(title))
    if "csv" in fm:
        write_csv(sel, base)
    if "md" in fm:
        write_md(sel, base, title, meta)
    if "json" in fm:
        write_json(sel, base, {"title": title, "source_sha256": digest})
    media_n = sum(len(m["files"]) for m in sel)
    found = sum(1 for m in sel for f in m["files"] if media(f) is not None)
    rep = [f"# Export report: {title}", "", *[f"- {x}" for x in meta],
           f"- Full SHA-256 of {os.path.basename(a.export) if os.path.isfile(a.export) else 'the chat text'}: `{digest}`",
           *([f"- SHA-256 of the chat text inside it: `{text_digest}`"] if text_digest != digest else []), f"- Date order read as {info['date_order'].upper()}"
           + (" (a guess: no day above 12 in the file, so picked by message order and 12/24-hour clock; rerun with "
              f"--date-order {'dmy' if info['date_order'] == 'mdy' else 'mdy'} if dates look wrong)" if info["guessed"] else ""),
           f"- Attachments mentioned: {media_n}; found in the export: {found}; missing: {media_n - found}; "
           f"left out by WhatsApp ('without media'): {sum(1 for m in sel if m['omitted'])}",
           f"- Deleted messages: {sum(1 for m in sel if m['deleted'])}; edited: {sum(1 for m in sel if m['edited'])}"]
    if pdfinfo:
        rep.append(f"- PDF: {pdfinfo['pages']} pages, font {pdfinfo['font']}"
                   + (f"; {pdfinfo['replaced']} characters the font lacks were replaced (the HTML shows them all)" if pdfinfo["replaced"] else ""))
    rep += [f"- {p}" for p in info["problems"]]
    rep += ["", "A WhatsApp export is a copy made on a phone, not a certified record. Keep the original export file "
            "unchanged; the SHA-256 above shows it hasn't been altered since this report."]
    open(os.path.join(a.out, "export-report.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    print(f"{len(sel)} messages from {len(counts)} people ({info['format']} export, dates {info['date_order'].upper()}"
          f"{', guessed' if info['guessed'] else ''}) -> {a.out}/")
    if media_n - found:
        print(f"{media_n - found} attachments are named in the chat but weren't in the export")
    if pdfinfo and pdfinfo["replaced"]:
        print(f"PDF: {pdfinfo['replaced']} characters replaced (no font for them); the HTML shows everything")
    return 0


if __name__ == "__main__":
    sys.exit(main())
