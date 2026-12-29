#!/usr/bin/env python3
"""Convert an email archive (Gmail Takeout MBOX, Thunderbird or Apple Mail mbox, .eml files or folders, or a zip)
into a CSV index for Excel, one HTML file to read and search, a PDF (one for everything or one per email), the
attachments, and a report. Duplicates (same Message-ID, or same date, sender, subject and text) are kept once.

    python email_export.py mail.mbox --out mail/ --list-senders          # who wrote, by address: do this first
    python email_export.py "All mail Including Spam and Trash.mbox" --out mail/ --from-addr landlord@example.com
    python email_export.py inbox.mbox --out mail/ --since 2024-01-01 --until 2024-12-31 --label Inbox --threads --tz Europe/London
    python email_export.py emails/ --out mail/ --pdf-per-message --search "deposit"

--from-addr/--to-addr take whole addresses (any case) or a domain (@example.com, which includes its subdomains).
Times, date filters and file names use --tz (default UTC). Spam and Trash are left out unless --include-spam-trash
(or --exclude-label to choose the labels). Other options: --formats csv,html,pdf,attachments, --subject, --max N,
--font PATH (a .ttf, or a .ttc with PATH:N to pick a face). Standard library only; nothing is uploaded.
"""
import argparse
import csv
import email.utils
import hashlib
import os
import sys
from collections import Counter
from datetime import date, datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mail_read import iter_raw, parse_message  # noqa: E402
from mail_write import ZONE, all_atts, fwd_text, local, pdf_message, safe, save_attachments, set_zone, when, write_csv, write_html  # noqa: E402
from pdf_text import PdfDoc  # noqa: E402

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def thread_key(m, by_id):
    """Root message-id of the conversation (References/In-Reply-To), else the subject without Re:/Fwd:."""
    for r in m["refs"]:
        if r in by_id:
            return by_id[r]
    if m["refs"]:
        return m["refs"][0]
    return "subj:" + m["thread_subject"] if m["thread_subject"] else m["message_id"]


def addr_match(pats, addrs):
    """Whole address (case-insensitive), or a domain given as @example.com or example.com (subdomains included)."""
    for p in pats:
        p = (email.utils.parseaddr(p)[1] or p).strip().lower()
        for a in addrs:
            dom = a.rsplit("@", 1)[-1]
            if a == p or ("@" not in p[1:]) and (dom == p.lstrip("@") or dom.endswith("." + p.lstrip("@"))):
                return True
    return False


def matches(m, a):
    """Every filter except the excluded labels."""
    d = local(m["date"]).date() if m["date"] else None
    if a.since and (not d or d < a.since):
        return False
    if a.until and (not d or d > a.until):
        return False
    if a.from_addr and not addr_match(a.from_addr, m["from_addrs"]):
        return False
    if a.to_addr and not addr_match(a.to_addr, m["to_addrs"]):
        return False
    if a.subject and a.subject.lower() not in m["subject"].lower():
        return False
    if a.label and not {l.lower() for l in m["labels"]} & {l.lower() for l in a.label}:
        return False
    return not a.search or a.search.lower() in "\n".join((m["subject"], m["body"], m["from"], fwd_text(m))).lower()


def dedupe_key(m):
    if m["message_id"]:
        return m["message_id"]
    raw = "\0".join((m["date_raw"], m["from"], m["subject"], m["body"]))
    return "sha256:" + hashlib.sha256(raw.encode("utf-8", "replace")).hexdigest()


def list_senders(msgs, out):
    by = {}
    for m in msgs:
        for name, addr in m["from_pairs"] or [("", "(no sender)")]:
            s = by.setdefault(addr, {"n": 0, "names": Counter(), "dates": []})
            s["n"] += 1
            if name:
                s["names"][name] += 1
            if m["date"]:
                s["dates"].append(local(m["date"]).strftime("%Y-%m-%d"))
    rows = sorted(by.items(), key=lambda x: (-x[1]["n"], x[0]))
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "senders.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["address", "emails", "names", "first", "last"])
        for addr, s in rows:
            w.writerow([addr, s["n"], "; ".join(n for n, _ in s["names"].most_common()), min(s["dates"], default=""), max(s["dates"], default="")])
    print(f"{len(msgs)} emails from {len(rows)} addresses (dates in {ZONE[1]}):")
    for addr, s in rows[:40]:
        names = "; ".join(n for n, _ in s["names"].most_common(3))
        span = f"{min(s['dates'])} to {max(s['dates'])}" if s["dates"] else "no date"
        print(f"{s['n']:6}  {addr}" + (f"  ({names})" if names else "") + f"  {span}")
    if len(rows) > 40:
        print(f"... {len(rows) - 40} more")
    print(f"All senders: {os.path.join(out, 'senders.csv')}. Export one with --from-addr ADDRESS, or a domain with --from-addr @domain.")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", default="email-export")
    ap.add_argument("--since", help="YYYY-MM-DD, in --tz")
    ap.add_argument("--until", help="YYYY-MM-DD, in --tz")
    ap.add_argument("--tz", default="UTC", help="UTC (default), an offset like UTC+09:00 or UTC-05:00, local, or a name like Asia/Tokyo")
    ap.add_argument("--from-addr", action="append", default=[])
    ap.add_argument("--to-addr", action="append", default=[])
    ap.add_argument("--subject")
    ap.add_argument("--search")
    ap.add_argument("--label", action="append", default=[])
    ap.add_argument("--exclude-label", action="append", default=None)
    ap.add_argument("--include-spam-trash", action="store_true", help="keep emails labelled Spam or Trash")
    ap.add_argument("--list-senders", action="store_true", help="list senders by address with counts and names, then stop")
    ap.add_argument("--threads", action="store_true", help="group the HTML and PDF by conversation")
    ap.add_argument("--pdf-per-message", action="store_true")
    ap.add_argument("--formats", default="csv,html,pdf,attachments")
    ap.add_argument("--max", type=int)
    ap.add_argument("--font")
    ap.add_argument("--title", default="Email archive")
    a = ap.parse_args(argv)
    err = set_zone(a.tz)
    if err:
        sys.exit(err)
    try:
        a.since, a.until = [date.fromisoformat(x) if x else None for x in (a.since, a.until)]
    except ValueError:
        sys.exit("--since and --until take dates like 2024-03-31")
    if a.exclude_label is None:
        a.exclude_label = [] if a.include_spam_trash else ["Spam", "Trash"]
    excl = {l.lower() for l in a.exclude_label} - {l.lower() for l in a.label}  # --label Spam asks for spam
    fm = {x.strip() for x in a.formats.split(",")}
    for p in a.inputs:
        if not os.path.exists(p):
            sys.exit(f"not found: {p}")
    msgs, problems, dupes, scanned, seen, by_label = [], [], 0, 0, set(), Counter()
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
        k = dedupe_key(m)
        if k in seen:
            dupes += 1
            continue
        seen.add(k)
        if not matches(m, a):
            continue
        hit = [l for l in m["labels"] if l.lower() in excl]
        if hit:
            by_label[hit[0]] += 1
        else:
            msgs.append(m)
    if a.list_senders:
        return list_senders(msgs, a.out)
    skipped = (f"{sum(by_label.values())} matching emails left out because they're labelled "
               + ", ".join(f"{l} ({n})" for l, n in by_label.most_common()) + "; --include-spam-trash keeps them") if by_label else ""
    if not msgs:
        print(f"No emails matched ({scanned} read)." + (f" {skipped}." if skipped else "") + (f" {problems[0]}" if problems else ""))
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
        write_csv(msgs, os.path.join(a.out, "emails.csv"))
    if "html" in fm:
        write_html(grouped, a.out, a.title)
    pdfinfo = None
    if "pdf" in fm:
        if a.pdf_per_message:
            pdir = os.path.join(a.out, "pdf")
            os.makedirs(pdir, exist_ok=True)
            used, pdfinfo = set(), {"pages": 0, "replaced": 0, "files": 0, "hint": ""}
            for m in msgs:
                d = PdfDoc(font_path=a.font, title=m["subject"], footer=m["subject"][:60])
                pdf_message(d, m)
                name = (local(m["date"]).strftime("%Y-%m-%d %H%M") if m["date"] else "undated") + " " + safe(m["subject"])
                k, base = 2, name
                while name.lower() in used:
                    name, k = f"{base} ({k})", k + 1
                used.add(name.lower())
                info = d.save(os.path.join(pdir, name + ".pdf"))
                pdfinfo.update(pages=pdfinfo["pages"] + info["pages"], font=info["font"], files=len(used),
                               replaced=pdfinfo["replaced"] + info["replaced"], hint=pdfinfo["hint"] or info.get("hint", ""))
        else:
            d = PdfDoc(font_path=a.font, title=a.title, footer=a.title)
            d.text(a.title, size=16, bold=True)
            d.text(f"{len(msgs)} emails, {when(msgs[0])[:10]} to {when(msgs[-1])[:10]}; times in {ZONE[1]}", size=9, color=(0.4, 0.4, 0.4))
            d.rule()
            for subj, g in grouped:
                if a.threads and len(g) > 1:
                    d.text(f"Conversation: {subj} ({len(g)} emails)", size=10, bold=True, color=(0.2, 0.3, 0.45))
                for m in g:
                    pdf_message(d, m)
            pdfinfo = dict(d.save(os.path.join(a.out, "emails.pdf")), files=1)
    senders = Counter(m["from"] for m in msgs)
    labels = Counter(l for m in msgs for l in m["labels"])
    nfwd = sum(len(m["forwarded"]) for m in msgs)
    rep = [f"# {a.title}: export report", "",
           f"- {scanned} emails read, {dupes} duplicates skipped (same Message-ID, or same date, sender, subject and text), "
           f"{len(msgs)} exported ({len(grouped)} {'conversations' if a.threads else 'emails'}).",
           f"- Dates: {when(msgs[0])} to {when(msgs[-1])}; {sum(1 for m in msgs if not m['date'])} without a readable date.",
           f"- Times are in {ZONE[1]} (--tz), for the filters, CSV, HTML, PDF and file names; the CSV's date_original keeps each "
           "email's own Date header.",
           f"- Attachments: {sum(1 for m in msgs for _ in all_atts(m))} in the emails, " + (
               f"{n_att} files saved ({att_bytes / 1e6:.1f} MB, identical files saved once)." if "attachments" in fm
               else "not saved (add attachments to --formats).")]
    if nfwd:
        rep.append(f"- Forwarded emails attached whole: {nfwd}, shown inside the email that forwarded them.")
    if skipped:
        rep.append(f"- {skipped}.")
    if pdfinfo:
        rep.append(f"- PDF: {pdfinfo['files']} file(s), {pdfinfo['pages']} pages, font {pdfinfo['font']}"
                   + (f"; {pdfinfo['replaced']} characters no font has were replaced (see the HTML)" if pdfinfo["replaced"] else ""))
        if pdfinfo.get("hint"):
            rep.append(f"- {pdfinfo['hint']}")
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
    print(f"{len(msgs)} emails exported ({scanned} read, {dupes} duplicates) -> {a.out}/; {n_att} attachments saved; times in {ZONE[1]}")
    if skipped:
        print(skipped)
    if problems:
        print(f"{len(problems)} problem(s); see export-report.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
