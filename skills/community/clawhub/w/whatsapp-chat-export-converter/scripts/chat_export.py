#!/usr/bin/env python3
"""Convert a WhatsApp chat export (the .zip, the folder, or the .txt) into a readable HTML page with photos, a PDF,
a CSV for Excel, Markdown and JSON, plus a report with message counts and the export file's SHA-256 fingerprint.

    python chat_export.py "WhatsApp Chat - Ana.zip" --out ana/ --me "Sam"
    python chat_export.py _chat.txt --out out/ --from 2025-01-01 --to 2025-06-30 --sender Ana --sender Sam
    python chat_export.py chat.zip --out out/ --formats pdf,csv --date-order mdy

Options: --formats html,pdf,csv,md,json (default all), --embed (photos inside the HTML, one file),
--font PATH (TrueType font for the PDF), --title TEXT. Standard library only; nothing is uploaded.
"""
import argparse
import base64
import csv
import hashlib
import html
import json
import os
import re
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chat_parse import media_kind, parse, read_export  # noqa: E402
from pdf_text import PdfDoc  # noqa: E402

COLORS = ["#0b7a75", "#b45309", "#6d28d9", "#be123c", "#1d4ed8", "#15803d", "#a16207", "#334155"]
MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".gif": "image/gif", ".webp": "image/webp",
        ".mp4": "video/mp4", ".mov": "video/quicktime", ".opus": "audio/ogg", ".ogg": "audio/ogg", ".m4a": "audio/mp4",
        ".mp3": "audio/mpeg", ".pdf": "application/pdf"}


def label(m):
    if m["deleted"]:
        return "(deleted message)"
    bits = [f"[{media_kind(f)}: {f}]" for f in m["files"]]
    if m["omitted"]:
        bits.append("[media not included in the export]")
    if m["text"]:
        bits.append(m["text"])
    return "\n".join(bits) + (" (edited)" if m["edited"] else "")


def colour_map(msgs, me):
    people = []
    for m in msgs:
        if m["sender"] and m["sender"] not in people:
            people.append(m["sender"])
    return {p: ("#075e54" if p == me else COLORS[i % len(COLORS)]) for i, p in enumerate(people)}


def write_html(msgs, out, title, me, media, embed, meta):
    os.makedirs(out, exist_ok=True)
    cols = colour_map(msgs, me)
    mdir = os.path.join(out, "media")
    saved, missing = 0, 0
    css = """body{font-family:-apple-system,'Segoe UI',Roboto,Arial,sans-serif;background:#efeae2;margin:0}
main{max-width:820px;margin:0 auto;padding:16px}header{background:#fff;border-radius:10px;padding:14px 18px;margin-bottom:14px}
h1{font-size:20px;margin:0 0 4px}header p{margin:2px 0;color:#555;font-size:13px}
.day{text-align:center;margin:14px 0 8px}.day span{background:#e1f2fb;color:#333;font-size:12px;padding:4px 10px;border-radius:8px}
.m{display:flex;margin:3px 0}.m.me{justify-content:flex-end}.b{background:#fff;border-radius:8px;padding:6px 9px 4px;max-width:78%;
box-shadow:0 1px 1px rgba(0,0,0,.08);white-space:pre-wrap;word-wrap:break-word;font-size:14px}.me .b{background:#d9fdd3}
.who{font-weight:600;font-size:12.5px;margin-bottom:2px}.t{font-size:11px;color:#777;text-align:right;margin-top:2px}
.sys{text-align:center;color:#555;font-size:12px;margin:8px 0}.sys span{background:#fff5c4;padding:3px 8px;border-radius:6px}
img,video{max-width:100%;border-radius:6px;display:block;margin:3px 0}audio{width:260px}.note{color:#888;font-style:italic}
@media print{body{background:#fff}.b{box-shadow:none;border:1px solid #ddd}.m{break-inside:avoid}}"""
    rows, day = [], None
    for m in msgs:
        d = m["ts"].date()
        if d != day:
            day = d
            rows.append(f'<div class="day"><span>{d.strftime("%A %d %B %Y")}</span></div>')
        if not m["sender"]:
            rows.append(f'<div class="sys"><span>{html.escape(m["text"])} · {m["ts"]:%H:%M}</span></div>')
            continue
        parts = []
        for f in m["files"]:
            data = media(f)
            ext = os.path.splitext(f)[1].lower()
            kind = media_kind(f)
            if data is None:
                missing += 1
                parts.append(f'<div class="note">[{kind}: {html.escape(f)} (not in the export)]</div>')
                continue
            if embed and kind == "photo" and ext in MIME:
                src = f"data:{MIME[ext]};base64,{base64.b64encode(data).decode()}"
            else:
                os.makedirs(mdir, exist_ok=True)
                open(os.path.join(mdir, os.path.basename(f)), "wb").write(data)
                src = "media/" + html.escape(os.path.basename(f))
            saved += 1
            if kind == "photo" and ext != ".heic":
                parts.append(f'<img src="{src}" alt="{html.escape(f)}" loading="lazy">')
            elif kind == "video":
                parts.append(f'<video src="{src}" controls preload="none"></video>')
            elif kind == "audio":
                parts.append(f'<audio src="{src}" controls preload="none"></audio>')
            else:
                parts.append(f'<a href="{src}">{html.escape(f)}</a>')
        if m["omitted"]:
            parts.append('<div class="note">[media not included in the export]</div>')
        if m["deleted"]:
            parts.append('<div class="note">(deleted message)</div>')
        elif m["text"]:
            parts.append(html.escape(m["text"]))
        mine = m["sender"] == me
        who = "" if mine else f'<div class="who" style="color:{cols[m["sender"]]}">{html.escape(m["sender"])}</div>'
        t = f'{m["ts"]:%H:%M}' + (" · edited" if m["edited"] else "")
        rows.append(f'<div class="m{" me" if mine else ""}"><div class="b">{who}{"".join(parts)}<div class="t">{t}</div></div></div>')
    head = "".join(f"<p>{html.escape(x)}</p>" for x in meta)
    doc = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
           f"<title>{html.escape(title)}</title><style>{css}</style></head><body><main><header><h1>{html.escape(title)}</h1>"
           f"{head}</header>{''.join(rows)}</main></body></html>")
    open(os.path.join(out, safe(title) + ".html"), "w", encoding="utf-8").write(doc)
    return saved, missing


def hexrgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


def write_pdf(msgs, out, title, me, font, meta, media=None):
    cols = colour_map(msgs, me)
    d = PdfDoc(font_path=font, title=title, footer=title[:60])
    d.text(title, size=16, bold=True)
    for x in meta:
        d.text(x, size=8.5, color=(0.35, 0.35, 0.35), gap=0)
    d.rule()
    day = None
    for m in msgs:
        if m["ts"].date() != day:
            day = m["ts"].date()
            d.space(4)
            d.need(40)
            d.text(day.strftime("%A %d %B %Y"), size=9.5, bold=True, color=(0.2, 0.3, 0.45))
        if not m["sender"]:
            d.text(f"{m['ts']:%H:%M}  {m['text']}", size=8.5, indent=10, color=(0.45, 0.45, 0.45))
            continue
        d.need(28)
        d.text(f"{m['ts']:%H:%M}  {m['sender']}", size=9, bold=True, color=hexrgb(cols[m["sender"]]), gap=0)
        shown = set()
        for f in m["files"]:
            data = media(f) if media and os.path.splitext(f)[1].lower() in (".jpg", ".jpeg") else None
            if data and d.image(data, indent=34):
                shown.add(f)
        rest = dict(m, files=[f for f in m["files"] if f not in shown])
        if label(rest):
            d.text(label(rest), size=10, indent=34, gap=3)
    return d.save(os.path.join(out, safe(title) + ".pdf"))


def safe(s):
    return re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", s).strip().rstrip(".")[:90] or "chat"


def kind_of(m):
    return "system" if not m["sender"] else "deleted" if m["deleted"] else "media" if m["files"] or m["omitted"] else "text"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export", help="WhatsApp export: .zip, folder or .txt")
    ap.add_argument("--out", default="whatsapp-export")
    ap.add_argument("--me", help="your name as it appears in the chat (your messages go on the right)")
    ap.add_argument("--from", dest="start")
    ap.add_argument("--to", dest="end")
    ap.add_argument("--sender", action="append", default=[])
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
        want = {s.lower() for s in a.sender}
        sel = [m for m in sel if m["sender"] and (m["sender"].lower() in want or any(w in m["sender"].lower() for w in want))]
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
        with open(base + ".csv", "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["date", "time", "datetime", "sender", "message", "attachments", "type", "edited"])
            for m in sel:
                w.writerow([m["ts"].date().isoformat(), m["ts"].strftime("%H:%M:%S"), m["ts"].isoformat(), m["sender"] or "",
                            "" if m["deleted"] else m["text"], "; ".join(m["files"]), kind_of(m), "yes" if m["edited"] else ""])
    if "md" in fm:
        lines, day = [f"# {title}", ""] + [f"*{x}*  " for x in meta] + [""], None
        for m in sel:
            if m["ts"].date() != day:
                day = m["ts"].date()
                lines += ["", f"## {day:%A %d %B %Y}", ""]
            who = f"**{m['sender']}**" if m["sender"] else "_system_"
            lines.append(f"- {m['ts']:%H:%M} {who}: " + label(m).replace("\n", "  \n  "))
        open(base + ".md", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    if "json" in fm:
        json.dump({"title": title, "source_sha256": digest, "messages": [dict(m, ts=m["ts"].isoformat()) for m in sel]},
                  open(base + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    media_n = sum(len(m["files"]) for m in sel)
    found = sum(1 for m in sel for f in m["files"] if media(f) is not None)
    rep = [f"# Export report: {title}", "", *[f"- {x}" for x in meta],
           f"- Full SHA-256 of {os.path.basename(a.export) if os.path.isfile(a.export) else 'the chat text'}: `{digest}`",
           *([f"- SHA-256 of the chat text inside it: `{text_digest}`"] if text_digest != digest else []), f"- Date order read as {info['date_order'].upper()}"
           + (" (a guess: no day above 12 in the file; rerun with --date-order mdy if dates look wrong)" if info["guessed"] else ""),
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
