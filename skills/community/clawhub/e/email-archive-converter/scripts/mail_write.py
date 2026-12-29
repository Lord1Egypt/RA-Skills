"""Writers for email_export.py: one time zone for every date, attachments, CSV, HTML and PDF. Standard library only."""
import csv
import html
import os
import re
from datetime import timedelta, timezone

ZONE = [timezone.utc, "UTC"]  # (tzinfo, label) used for every date shown, filtered on or put in a file name


def set_zone(spec):
    """--tz: UTC, an offset (+09:00, -0500), 'local' (this computer) or an IANA name (Asia/Tokyo). Returns an error or ''."""
    s = (spec or "UTC").strip()
    m = re.fullmatch(r"(?:UTC|GMT)?([+-])(\d{1,2}):?(\d\d)?", s, re.I)
    if s.upper() in ("UTC", "GMT", "Z"):
        ZONE[:] = [timezone.utc, "UTC"]
    elif m:
        off = timedelta(hours=int(m.group(2)), minutes=int(m.group(3) or 0)) * (1 if m.group(1) == "+" else -1)
        ZONE[:] = [timezone(off), "UTC" + m.group(1) + f"{m.group(2).zfill(2)}:{m.group(3) or '00'}"]
    elif s.lower() == "local":
        ZONE[:] = [None, "this computer's time zone"]
    else:
        try:
            from zoneinfo import ZoneInfo
            ZONE[:] = [ZoneInfo(s), s]
        except Exception:  # unknown name, or no time zone database (Windows without the tzdata package)
            return f"unknown time zone '{s}': use UTC, an offset like UTC+09:00 or UTC-05:00, or a name like Europe/London"
    return ""


def local(dt):
    return dt.astimezone(ZONE[0]) if dt else None


def when(m, zone=True):
    if not m["date"]:
        return m["date_raw"] or "no date"
    return local(m["date"]).strftime("%Y-%m-%d %H:%M") + (" " + local(m["date"]).strftime("%Z") if zone else "")


def safe(s, n=60):
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", s).strip().rstrip(".")
    return re.sub(r"\s+", " ", s)[:n].strip() or "email"


def all_atts(m):
    """(email, attachment) for the email's attachments and those of emails forwarded inside it."""
    for a in m["attachments"]:
        yield m, a
    for f in m.get("forwarded", []):
        yield from all_atts(f)


def save_attachments(msgs, out):
    folder = os.path.join(out, "attachments")
    seen, n, total = {}, 0, 0
    for top in msgs:
        for m, at in all_atts(top):
            if at["sha256"] in seen:
                at["saved_as"] = seen[at["sha256"]]
                continue
            os.makedirs(folder, exist_ok=True)
            stem = (local(top["date"]).strftime("%Y-%m-%d") if top["date"] else "undated") + " " + safe(m["subject"], 40)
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


def fwd_text(m):
    return " || ".join(f"From: {f['from']}; Date: {when(f)}; Subject: {f['subject']}; " + re.sub(r"\s+", " ", f["body"])[:300]
                       + (" || " + fwd_text(f) if f["forwarded"] else "") for f in m["forwarded"])


def write_csv(msgs, path):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "time_zone", "from", "to", "cc", "subject", "labels", "attachments", "attachment_files", "body_preview",
                    "forwarded", "date_original", "message_id", "source"])
        for m in msgs:
            atts = [a for _, a in all_atts(m)]
            w.writerow([when(m, False), local(m["date"]).strftime("%Z") if m["date"] else "", m["from"], m["to"], m["cc"], m["subject"],
                        "; ".join(m["labels"]), len(atts), "; ".join(x.get("saved_as", x["name"]) for x in atts),
                        re.sub(r"\s+", " ", m["body"])[:300], fwd_text(m), m["date_raw"], m["message_id"], m["source"]])


def _html_mail(m, fwd=False):
    labs = "".join(f'<span class="lab">{html.escape(l)}</span>' for l in m["labels"])
    hd = (f"<b>From:</b> {html.escape(m['from'])}<br><b>To:</b> {html.escape(m['to'])}"
          + (f"<br><b>Cc:</b> {html.escape(m['cc'])}" if m["cc"] else "")
          + f"<br><b>Date:</b> {html.escape(when(m))}<br><b>Subject:</b> {html.escape(m['subject'])} {labs}")
    atts = "".join(f'<div>📎 <a href="{html.escape(a.get("saved_as", ""))}">{html.escape(a["name"])}</a> '
                   f'({a["size"] // 1024 + 1} KB)</div>' if a.get("saved_as") else
                   f'<div>📎 {html.escape(a["name"])} ({a["size"] // 1024 + 1} KB)</div>' for a in m["attachments"])
    inner = "".join(_html_mail(f, True) for f in m["forwarded"])
    return (('<div class="fwd"><div class="fh">Forwarded email</div>' if fwd else '<article class="mail">')
            + f'<div class="hd">{hd}</div><div class="body">{html.escape(m["body"])}</div>'
            + (f'<div class="att">{atts}</div>' if atts else "") + inner + ("</div>" if fwd else "</article>"))


def write_html(groups, out, title):
    css = """body{font-family:-apple-system,'Segoe UI',Roboto,Arial,sans-serif;max-width:900px;margin:0 auto;padding:20px;color:#222}
h1{font-size:22px}nav li{margin:2px 0;font-size:13px}.th{border-top:3px solid #334155;margin-top:28px;padding-top:6px}
.th>h2{font-size:17px;margin:4px 0 10px}.mail{border:1px solid #ddd;border-radius:8px;padding:12px 14px;margin:10px 0}
.hd{font-size:13px;color:#444;margin-bottom:8px;line-height:1.5}.hd b{color:#111}.body{white-space:pre-wrap;font-size:14px;
line-height:1.45}.att{font-size:13px;margin-top:8px}.lab{display:inline-block;background:#eef;border-radius:4px;padding:0 5px;
margin-right:3px;font-size:11px}.fwd{border-left:3px solid #94a3b8;margin:10px 0 0 4px;padding-left:10px}.fh{font-size:12px;
color:#475569;font-weight:600;margin-bottom:4px}@media print{nav{display:none}.mail{break-inside:avoid-page}}"""
    toc, parts = [], []
    for i, (subj, msgs) in enumerate(groups, 1):
        toc.append(f'<li><a href="#t{i}">{html.escape(subj)}</a> ({len(msgs)}, {when(msgs[0])[:10]})</li>')
        parts.append(f'<section class="th" id="t{i}"><h2>{html.escape(subj)}</h2>' + "".join(_html_mail(m) for m in msgs) + "</section>")
    doc = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}</title><style>{css}</style>'
           f"</head><body><h1>{html.escape(title)}</h1><p>Times are in {html.escape(ZONE[1])}.</p><nav><ol>{''.join(toc)}</ol></nav>"
           f"{''.join(parts)}</body></html>")
    open(os.path.join(out, "emails.html"), "w", encoding="utf-8").write(doc)


def pdf_message(d, m, ind=0):
    grey = (0.35, 0.35, 0.35)
    if ind:
        d.text("Forwarded email", size=9, bold=True, color=(0.2, 0.3, 0.45), indent=ind, gap=0)
    else:
        d.need(70)
        d.text(m["subject"], size=12, bold=True, gap=1)
    for k, v in (("From", m["from"]), ("To", m["to"]), ("Cc", m["cc"]), ("Date", when(m)), ("Subject", ind and m["subject"])):
        if v:
            d.text(f"{k}: {v}", size=8.5, color=grey, gap=0, indent=ind)
    if m["labels"]:
        d.text("Labels: " + ", ".join(m["labels"]), size=8.5, color=grey, gap=0, indent=ind)
    d.space(4)
    d.text(m["body"] or "(no text)", size=10, indent=ind)
    for a in m["attachments"]:
        if a["type"] == "image/jpeg" and a["size"] < 8_000_000 and d.image(a["data"], max_w=300, max_h=300, indent=ind):
            continue
        d.text(f"Attachment: {a['name']} ({a['size'] // 1024 + 1} KB)", size=8.5, color=(0.2, 0.3, 0.5), gap=0, indent=ind)
    for f in m["forwarded"]:
        d.space(4)
        pdf_message(d, f, ind + 14)
    if not ind:
        d.rule()
