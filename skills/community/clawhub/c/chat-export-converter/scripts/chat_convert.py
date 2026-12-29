#!/usr/bin/env python3
"""Convert chat exports from Telegram, Slack, Discord, Facebook Messenger and Instagram DMs into readable
HTML pages with photos, PDFs, CSV for Excel, Markdown and JSON: one folder per conversation, plus an index.

    python chat_convert.py "Telegram Desktop/ChatExport_2026-12-01" --out chats/
    python chat_convert.py "My Workspace Slack export.zip" --out slack/ --tz America/New_York --chat general
    python chat_convert.py discord-package.zip --out discord/ --list
    python chat_convert.py facebook-part1.zip facebook-part2.zip --out fb/ --me "Sam Lee" --formats html,pdf

Options: --source auto|telegram|slack|discord|messenger, --chat TEXT (repeat; keeps chats whose name
contains it), --list (show chats and stop), --from/--to YYYY-MM-DD, --sender NAME, --formats html,pdf,csv,md,json,
--tz ZONE (times for Slack, Discord and Meta; Telegram keeps the exporting computer's clock),
--font PATH (PDF font), --embed (photos inside the HTML). Standard library only; nothing is uploaded.
"""
import argparse
import hashlib
import html
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chat_sources import read_all  # noqa: E402
from chat_writers import safe, write_csv, write_html, write_json, write_md, write_pdf  # noqa: E402


def zone(name):
    if not name:
        return None
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:
        sys.exit(f"Unknown time zone {name!r} (on Windows: pip install tzdata)")


def pick(chats, a):
    if a.chat:
        want = [c.lower() for c in a.chat]
        chats = [c for c in chats if any(w in c["title"].lower() for w in want)]
    for c in chats:
        sel = c["msgs"]
        if a.start:
            sel = [m for m in sel if m["ts"].date() >= date.fromisoformat(a.start)]
        if a.end:
            sel = [m for m in sel if m["ts"].date() <= date.fromisoformat(a.end)]
        if a.sender:
            w = {s.strip().lower() for s in a.sender}
            sel = [m for m in sel if m["sender"] and m["sender"].lower() in w]
        c["sel"] = sel
    return [c for c in chats if c["sel"]]


def href(path):
    """Percent-encode a relative link: '#' and '?' in chat names would otherwise cut the link."""
    return "".join(c if c.isalnum() or c in "/-_.~" else "%" + "%".join(f"{b:02X}" for b in c.encode("utf-8"))
                   for c in path)


def people(msgs):
    counts = {}
    for m in msgs:
        if m["sender"]:
            counts[m["sender"]] = counts.get(m["sender"], 0) + 1
    return counts


def write_chat(c, out, a, me, used):
    sel, title = c["sel"], c["title"]
    name, k = safe(title.replace(":", " -")), 1
    while name.lower() in used:  # two chats with the same name get their own folders
        k += 1
        name = f"{safe(title.replace(':', ' -'))[:84]} ({k})"
    used.add(name.lower())
    folder = os.path.join(out, name)
    os.makedirs(folder, exist_ok=True)
    counts = people(sel)
    meta = [f"{len(sel)} messages, {sel[0]['ts']:%d %b %Y} to {sel[-1]['ts']:%d %b %Y}",
            "Participants: " + ", ".join(f"{p} ({n})" for p, n in sorted(counts.items(), key=lambda x: -x[1])),
            f"Source: {c['source']} export"]
    fm = {x.strip() for x in a.formats.split(",")}
    res = {"title": title, "label": title + (f" ({k})" if k > 1 else ""), "folder": name, "messages": len(sel), "people": len(counts),
           "first": sel[0]["ts"].isoformat(), "last": sel[-1]["ts"].isoformat(), "notes": list(c["notes"])}
    if "html" in fm:
        saved, missing = write_html(sel, folder, title, me, c["media"], a.embed, meta)
        res["media_saved"], res["media_missing"] = saved, 0 if c["source"] == "Slack" else missing
    links = sum(1 for m in sel for f in m["files"] if f.startswith(("http://", "https://")))
    if links and c["source"] != "Slack":
        res["notes"].append(f"{links} attachment(s) are links to files online, not files in the export.")
    if "pdf" in fm:
        info = write_pdf(sel, folder, title, me, a.font, meta, c["media"])
        if info.get("replaced"):
            res["notes"].append(f"PDF: {info['replaced']} characters the font lacks were replaced; the HTML shows them.")
    base = os.path.join(folder, safe(title))
    if "csv" in fm:
        write_csv(sel, base)
    if "md" in fm:
        write_md(sel, base, title, meta)
    if "json" in fm:
        write_json(sel, base, {"title": title, "source": c["source"]})
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="export zip(s), folder(s) or files")
    ap.add_argument("--out", default="chat-export")
    ap.add_argument("--source", default="auto", choices=["auto", "telegram", "slack", "discord", "messenger"])
    ap.add_argument("--chat", action="append", default=[])
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--me", default="", help="your name as shown in the chats (your messages go on the right)")
    ap.add_argument("--from", dest="start")
    ap.add_argument("--to", dest="end")
    ap.add_argument("--sender", action="append", default=[])
    ap.add_argument("--formats", default="html,pdf,csv,md,json")
    ap.add_argument("--tz", default="")
    ap.add_argument("--font")
    ap.add_argument("--embed", action="store_true")
    a = ap.parse_args(argv)
    tz = zone(a.tz)
    for p in a.inputs:
        if not os.path.exists(p):
            sys.exit(f"Not found: {p}")
    ex, chats = read_all(a.inputs, tz, a.me or "Me", a.source)
    if not chats:
        print("No chats found. Supported: Telegram Desktop JSON (result.json), Slack workspace export, Discord data "
              "package or DiscordChatExporter JSON, Facebook or Instagram download (JSON). For WhatsApp exports use "
              "the WhatsApp Chat Export skill. See references/exporting.md.")
        return 1
    if a.list:
        for c in chats:
            print(f"{len(c['msgs']):>7}  {c['title']}")
        return 0
    chats = pick(chats, a)
    if not chats:
        print("No messages match those filters (try --list to see chat names).")
        return 1
    me = a.me
    if me:
        senders = {m["sender"] for c in chats for m in c["sel"] if m["sender"]}
        if me not in senders:
            close = sorted(s for s in senders if me.lower() in s.lower())
            me = close[0] if len(close) == 1 else me
    os.makedirs(a.out, exist_ok=True)
    used = set()
    results = [write_chat(c, a.out, a, me, used) for c in chats]
    rows = "".join(f"<tr><td><a href='{href(r['folder'] + '/' + safe(r['title']) + '.html')}'>{html.escape(r['label'])}</a></td>"
                   f"<td>{r['messages']}</td><td>{r['people']}</td><td>{r['first'][:10]} to {r['last'][:10]}</td></tr>" for r in results)
    with open(os.path.join(a.out, "index.html"), "w", encoding="utf-8") as f:
        f.write("<!doctype html><html><head><meta charset='utf-8'><title>Chats</title><style>body{font:15px system-ui,sans-serif;"
                "max-width:900px;margin:24px auto}td,th{padding:5px 9px;border-bottom:1px solid #ddd;text-align:left}</style></head>"
                f"<body><h1>Chats ({len(results)})</h1><table><tr><th>Chat</th><th>Messages</th><th>People</th><th>Dates</th></tr>"
                f"{rows}</table></body></html>")
    digest = ", ".join(f"{os.path.basename(p)} SHA-256 {hashlib.sha256(open(p, 'rb').read()).hexdigest()}"
                       for p in a.inputs if os.path.isfile(p))
    main_files = sorted({c["file"] for c in chats if c.get("file") in ex.files and ex.files[c["file"]][0] == "fs"
                         and ex.files[c["file"]][1] not in a.inputs})
    rep = ["# Chat export report", "", f"Inputs: {', '.join(os.path.basename(p.rstrip('/')) for p in a.inputs)}"]
    if digest:
        rep.append(f"Fingerprints: {digest}")
    if main_files:
        rep += ["", "Folder input: fingerprints of the main export file(s) the chats were read from (media files and "
                "Slack day files aren't included; zip the folder and keep the zip for one fingerprint of everything):", ""]
        rep += [f"- {n}: SHA-256 {hashlib.sha256(ex.read(n)).hexdigest()}" for n in main_files]
    rep += ["", "| Chat | Messages | People | First | Last |", "|---|---|---|---|---|"]
    rep += [f"| {r['label']} | {r['messages']} | {r['people']} | {r['first'][:16]} | {r['last'][:16]} |" for r in results]
    notes = [f"- {r['label']}: {n}" for r in results for n in r["notes"]]
    notes += [f"- {r['label']}: {r['media_missing']} attachment(s) named but not in the export folder" for r in results if r.get("media_missing")]
    if notes:
        rep += ["", "## Notes", ""] + notes
    rep += ["", "An export is a copy, not a certified record. Keep the original files unchanged; the fingerprints above show "
            "later that they weren't altered."]
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(rep) + "\n")
    print(f"{len(results)} chats, {sum(r['messages'] for r in results)} messages -> {a.out}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
