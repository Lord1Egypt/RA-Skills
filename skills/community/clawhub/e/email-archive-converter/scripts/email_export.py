#!/usr/bin/env python3
"""Convert an email archive (Gmail Takeout MBOX, Thunderbird or Apple Mail mbox, .eml files or folders, or a zip)
into a CSV index for Excel, one HTML file to read and search, a PDF (one for everything or one per email), the
attachments, and a report. Duplicates (same Message-ID) are kept once.

    python email_export.py "All mail Including Spam and Trash.mbox" --out mail/ --from-addr landlord@example.com
    python email_export.py inbox.mbox --out mail/ --since 2024-01-01 --until 2024-12-31 --label Inbox --threads
    python email_export.py emails/ --out mail/ --pdf-per-message --search "deposit"

Options: --formats csv,html,pdf,attachments (default all), --to-addr, --subject, --exclude-label Spam --exclude-label
Trash (default), --max N, --font PATH. Standard library only; nothing is uploaded.
"""
import argparse
import csv
import html
import os
import re
import sys
from collections import Counter
from datetime import date, datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mail_read import iter_raw, parse_message  # noqa: E402
from pdf_text import PdfDoc  # noqa: E402

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def safe(s, n=60):
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", s).strip().rstrip(".")
    return re.sub(r"\s+", " ", s)[:n].strip() or "email"


def thread_key(m, by_id):
    """Root message-id of the conversation (References/In-Reply-To), else the subject without Re:/Fwd:."""
    for r in m["refs"]:
        if r in by_id:
            return by_id[r]
    if m["refs"]:
        return m["refs"][0]
    return "subj:" + m["thread_subject"] if m["thread_subject"] else m["message_id"]


def when(m):
    return m["date"].astimezone().strftime("%Y-%m-%d %H:%M") if m["date"] else (m["date_raw"] or "no date")


def keep(m, a):
    if a.since and (not m["date"] or m["date"].date() < date.fromisoformat(a.since)):
        return False
    if a.until and (not m["date"] or m["date"].date() > date.fromisoformat(a.until)):
        return False
    if a.from_addr and not any(x.lower() in m["from"].lower() for x in a.from_addr):
        return False
    if a.to_addr and not any(x.lower() in (m["to"] + " " + m["cc"]).lower() for x in a.to_addr):
        return False
    if a.subject and a.subject.lower() not in m["subject"].lower():
        return False
    labs = {l.lower() for l in m["labels"]}
    if a.label and not labs & {l.lower() for l in a.label}:
        return False
    if labs & {l.lower() for l in a.exclude_label}:
        return False
    if a.search and a.search.lower() not in (m["subject"] + "\n" + m["body"] + "\n" + m["from"]).lower():
        return False
    return True


def save_attachments(msgs, out):
    folder = os.path.join(out, "attachments")
    seen, n, total = {}, 0, 0
    for m in msgs:
        for at in m["attachments"]:
            if at["sha256"] in seen:
                at["saved_as"] = seen[at["sha256"]]
                continue
            os.makedirs(folder, exist_ok=True)
            stem = (m["date"].strftime("%Y-%m-%d") if m["date"] else "undated") + " " + safe(m["subject"], 40)
            name = f"{stem} - {at['name']}"[:150]
            base, ext = os.path.splitext(name)
            k = 2
            while os.path.exists(os.path.join(folder, name)):
                name, k = f"{base} ({k}){ext}", k + 1
            open(os.path.join(folder, name), "wb").write(at["data"])
            seen[at["sha256"]] = "attachments/" + name
            at["saved_as"] = seen[at["sha256"]]
            n += 1
            total += at["size"]
    return n, total


def write_html(groups, out, title):
    css = """body{font-family:-apple-system,'Segoe UI',Roboto,Arial,sans-serif;max-width:900px;margin:0 auto;padding:20px;color:#222}
h1{font-size:22px}nav li{margin:2px 0;font-size:13px}.th{border-top:3px solid #334155;margin-top:28px;padding-top:6px}
.th>h2{font-size:17px;margin:4px 0 10px}.mail{border:1px solid #ddd;border-radius:8px;padding:12px 14px;margin:10px 0}
.hd{font-size:13px;color:#444;margin-bottom:8px;line-height:1.5}.hd b{color:#111}.body{white-space:pre-wrap;font-size:14px;
line-height:1.45}.att{font-size:13px;margin-top:8px}.lab{display:inline-block;background:#eef;border-radius:4px;padding:0 5px;
margin-right:3px;font-size:11px}@media print{nav{display:none}.mail{break-inside:avoid-page}}"""
    toc, parts = [], []
    for i, (subj, msgs) in enumerate(groups, 1):
        toc.append(f'<li><a href="#t{i}">{html.escape(subj)}</a> ({len(msgs)}, {when(msgs[0])[:10]})</li>')
        body = [f'<section class="th" id="t{i}"><h2>{html.escape(subj)}</h2>']
        for m in msgs:
            labs = "".join(f'<span class="lab">{html.escape(l)}</span>' for l in m["labels"])
            hd = (f"<b>From:</b> {html.escape(m['from'])}<br><b>To:</b> {html.escape(m['to'])}"
                  + (f"<br><b>Cc:</b> {html.escape(m['cc'])}" if m["cc"] else "")
                  + f"<br><b>Date:</b> {html.escape(when(m))}<br><b>Subject:</b> {html.escape(m['subject'])} {labs}")
            atts = "".join(f'<div>📎 <a href="{html.escape(a.get("saved_as", ""))}">{html.escape(a["name"])}</a> '
                           f'({a["size"] // 1024 + 1} KB)</div>' if a.get("saved_as") else
                           f'<div>📎 {html.escape(a["name"])} ({a["size"] // 1024 + 1} KB)</div>' for a in m["attachments"])
            body.append(f'<article class="mail"><div class="hd">{hd}</div><div class="body">{html.escape(m["body"])}</div>'
                        + (f'<div class="att">{atts}</div>' if atts else "") + "</article>")
        parts.append("".join(body) + "</section>")
    doc = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}</title><style>{css}</style>'
           f"</head><body><h1>{html.escape(title)}</h1><nav><ol>{''.join(toc)}</ol></nav>{''.join(parts)}</body></html>")
    open(os.path.join(out, "emails.html"), "w", encoding="utf-8").write(doc)


def pdf_message(d, m):
    d.need(70)
    d.text(m["subject"], size=12, bold=True, gap=1)
    for k, v in (("From", m["from"]), ("To", m["to"]), ("Cc", m["cc"]), ("Date", when(m))):
        if v:
            d.text(f"{k}: {v}", size=8.5, color=(0.35, 0.35, 0.35), gap=0)
    if m["labels"]:
        d.text("Labels: " + ", ".join(m["labels"]), size=8.5, color=(0.35, 0.35, 0.35), gap=0)
    d.space(4)
    d.text(m["body"] or "(no text)", size=10)
    for a in m["attachments"]:
        if a["type"] == "image/jpeg" and a["size"] < 8_000_000 and d.image(a["data"], max_w=300, max_h=300):
            continue
        d.text(f"Attachment: {a['name']} ({a['size'] // 1024 + 1} KB)", size=8.5, color=(0.2, 0.3, 0.5), gap=0)
    d.rule()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", default="email-export")
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--from-addr", action="append", default=[])
    ap.add_argument("--to-addr", action="append", default=[])
    ap.add_argument("--subject")
    ap.add_argument("--search")
    ap.add_argument("--label", action="append", default=[])
    ap.add_argument("--exclude-label", action="append", default=None)
    ap.add_argument("--threads", action="store_true", help="group the HTML and PDF by conversation")
    ap.add_argument("--pdf-per-message", action="store_true")
    ap.add_argument("--formats", default="csv,html,pdf,attachments")
    ap.add_argument("--max", type=int)
    ap.add_argument("--font")
    ap.add_argument("--title", default="Email archive")
    a = ap.parse_args(argv)
    if a.exclude_label is None:
        a.exclude_label = ["Spam", "Trash"]
    fm = {x.strip() for x in a.formats.split(",")}
    for p in a.inputs:
        if not os.path.exists(p):
            sys.exit(f"not found: {p}")
    msgs, problems, dupes, scanned, seen = [], [], 0, 0, set()
    for raw, src in iter_raw(a.inputs):
        if raw is None:
            problems.append(src)
            continue
        scanned += 1
        try:
            m = parse_message(raw, src)
        except Exception as e:  # one broken message shouldn't stop an archive
            problems.append(f"{src}: couldn't read ({e.__class__.__name__})")
            continue
        if m["message_id"]:
            if m["message_id"] in seen:
                dupes += 1
                continue
            seen.add(m["message_id"])
        if keep(m, a):
            msgs.append(m)
    if not msgs:
        print(f"No emails matched ({scanned} read)." + (f" {problems[0]}" if problems else ""))
        return 1
    msgs.sort(key=lambda m: m["date"] or EPOCH)
    if a.max and len(msgs) > a.max:
        msgs = msgs[-a.max:]
        problems.append(f"--max {a.max}: kept the newest {a.max} matching emails")
    os.makedirs(a.out, exist_ok=True)
    n_att, att_bytes = save_attachments(msgs, a.out) if "attachments" in fm else (0, 0)
    if a.threads:
        by_id, groups = {}, {}
        for m in msgs:
            k = thread_key(m, by_id)
            if m["message_id"]:
                by_id[m["message_id"]] = k
            groups.setdefault(k, []).append(m)
        grouped = sorted(((g[0]["subject"], g) for g in groups.values()), key=lambda x: x[1][0]["date"] or EPOCH)
    else:
        grouped = [(m["subject"], [m]) for m in msgs]
    if "csv" in fm:
        with open(os.path.join(a.out, "emails.csv"), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["date", "from", "to", "cc", "subject", "labels", "attachments", "attachment_files", "body_preview",
                        "date_original", "message_id", "source"])
            for m in msgs:
                w.writerow([when(m), m["from"], m["to"], m["cc"], m["subject"], "; ".join(m["labels"]), len(m["attachments"]),
                            "; ".join(x.get("saved_as", x["name"]) for x in m["attachments"]),
                            re.sub(r"\s+", " ", m["body"])[:300], m["date_raw"], m["message_id"], m["source"]])
    if "html" in fm:
        write_html(grouped, a.out, a.title)
    pdfinfo = None
    if "pdf" in fm:
        if a.pdf_per_message:
            pdir = os.path.join(a.out, "pdf")
            os.makedirs(pdir, exist_ok=True)
            used = set()
            for m in msgs:
                d = PdfDoc(font_path=a.font, title=m["subject"], footer=m["subject"][:60])
                pdf_message(d, m)
                name = (m["date"].strftime("%Y-%m-%d %H%M") if m["date"] else "undated") + " " + safe(m["subject"])
                k, base = 2, name
                while name.lower() in used:
                    name, k = f"{base} ({k})", k + 1
                used.add(name.lower())
                info = d.save(os.path.join(pdir, name + ".pdf"))
                pdfinfo = {"pages": (pdfinfo or {"pages": 0})["pages"] + info["pages"], "font": info["font"],
                           "replaced": (pdfinfo or {"replaced": 0})["replaced"] + info["replaced"], "files": len(used)}
        else:
            d = PdfDoc(font_path=a.font, title=a.title, footer=a.title)
            d.text(a.title, size=16, bold=True)
            d.text(f"{len(msgs)} emails, {when(msgs[0])[:10]} to {when(msgs[-1])[:10]}", size=9, color=(0.4, 0.4, 0.4))
            d.rule()
            for subj, g in grouped:
                if a.threads and len(g) > 1:
                    d.text(f"Conversation: {subj} ({len(g)} emails)", size=10, bold=True, color=(0.2, 0.3, 0.45))
                for m in g:
                    pdf_message(d, m)
            pdfinfo = dict(d.save(os.path.join(a.out, "emails.pdf")), files=1)
    senders = Counter(m["from"] for m in msgs)
    labels = Counter(l for m in msgs for l in m["labels"])
    rep = [f"# {a.title}: export report", "",
           f"- {scanned} emails read, {dupes} duplicates skipped (same Message-ID), {len(msgs)} exported"
           f" ({len(grouped)} {'conversations' if a.threads else 'emails'}).",
           f"- Dates: {when(msgs[0])} to {when(msgs[-1])}; {sum(1 for m in msgs if not m['date'])} without a readable date.",
           f"- Attachments: {sum(len(m['attachments']) for m in msgs)} in the emails, " + (
               f"{n_att} files saved ({att_bytes / 1e6:.1f} MB, identical files saved once)." if "attachments" in fm
               else "not saved (add attachments to --formats).")]
    if pdfinfo:
        rep.append(f"- PDF: {pdfinfo['files']} file(s), {pdfinfo['pages']} pages, font {pdfinfo['font']}"
                   + (f"; {pdfinfo['replaced']} characters the font lacks were replaced (see the HTML)" if pdfinfo["replaced"] else ""))
    filt = [f"{k} {v}" for k, v in (("since", a.since), ("until", a.until), ("from", ", ".join(a.from_addr)),
                                    ("to", ", ".join(a.to_addr)), ("subject", a.subject), ("search", a.search),
                                    ("label", ", ".join(a.label)), ("excluding labels", ", ".join(a.exclude_label))) if v]
    if filt:
        rep.append("- Filters: " + "; ".join(filt))
    rep += ["", "## Top senders", "", "| From | Emails |", "|---|---|"] + [f"| {s.replace('|', '/')} | {n} |" for s, n in senders.most_common(10)]
    if labels:
        rep += ["", "## Gmail labels", "", "| Label | Emails |", "|---|---|"] + [f"| {l} | {n} |" for l, n in labels.most_common(15)]
    if problems:
        rep += ["", "## Problems", ""] + [f"- {p}" for p in problems[:100]]
    open(os.path.join(a.out, "export-report.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    print(f"{len(msgs)} emails exported ({scanned} read, {dupes} duplicates) -> {a.out}/; {n_att} attachments saved")
    if problems:
        print(f"{len(problems)} problem(s); see export-report.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
