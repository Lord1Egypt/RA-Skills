#!/usr/bin/env python3
"""Pull the text and tables out of schedule files so the events can be read off them.

    python read_sources.py rota.xlsx fixtures.pdf booking.eml agenda.html [--out sources.txt] [--attachments att/]

Reads CSV/TSV, Excel (.xlsx, every sheet, dates shown as YYYY-MM-DD and times as HH:MM), Word (.docx, with
tables), web pages (.html, with tables), emails (.eml: headers, body, and any attached calendar), plain text and
Markdown, PDFs with a text layer (with pypdf, if installed), and existing calendars (.ics, printed as
events.json-style JSON so they can be merged or corrected). Tables come out one row per line, cells separated by
" | ", with row numbers, so every event can be traced back to its source row.
Photos, screenshots and scanned PDFs have no text layer: look at them directly. Standard library only (pypdf
is used for PDFs when it is installed; without it, read PDFs directly).
"""
import argparse, csv, email, html, io, json, os, re, sys, zipfile
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from email import policy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from calendar_core import CalendarError, iana, WINDOWS_ZONES, ics_value_to_dt, parse_ics, parse_rrule, prop, props, unescape, DAYS

M = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
DATE_IDS = set(range(14, 23)) | {27, 30, 36, 45, 46, 47, 50, 57}


def decode(raw):
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass


def table(rows, start=1):
    return "\n".join(f"[row {i}] " + " | ".join(str(c).strip() for c in r) for i, r in enumerate(rows, start) if any(str(c).strip() for c in r))


def read_csv(path):
    text = decode(open(path, "rb").read())
    first = text.splitlines()[0] if text else ""
    d = max((",", ";", "\t", "|"), key=first.count)
    return table(list(csv.reader(io.StringIO(text), delimiter=d)))


def excel_value(v, fmt_is_date):
    try:
        n = float(v)
    except ValueError:
        return v
    if not fmt_is_date:
        return v[:-2] if v.endswith(".0") else v
    base = datetime(1899, 12, 30) + timedelta(days=n)
    base = base.replace(microsecond=0) + timedelta(seconds=round(base.microsecond / 1e6))
    if n < 1:
        return base.strftime("%H:%M")
    if abs(n - int(n)) < 1e-9:
        return base.strftime("%Y-%m-%d (%a)")
    return base.strftime("%Y-%m-%d %H:%M (%a)")


def read_xlsx(path):
    z = zipfile.ZipFile(path)
    names = z.namelist()
    shared = []
    if "xl/sharedStrings.xml" in names:
        shared = ["".join(t.text or "" for t in si.iter(M + "t")) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(M + "si")]
    date_styles = set()
    if "xl/styles.xml" in names:
        st = ET.fromstring(z.read("xl/styles.xml"))
        custom = {}
        nf = st.find(M + "numFmts")
        if nf is not None:
            for f in nf.findall(M + "numFmt"):
                code = re.sub(r'"[^"]*"|\[[^\]]*\]', "", f.get("formatCode", "")).lower()
                custom[int(f.get("numFmtId"))] = bool(re.search(r"[dyh]|m{1,4}(?!s)", code)) and "0.0" not in code
        xfs = st.find(M + "cellXfs")
        if xfs is not None:
            for i, xf in enumerate(xfs.findall(M + "xf")):
                fid = int(xf.get("numFmtId", 0))
                if fid in DATE_IDS or custom.get(fid):
                    date_styles.add(i)
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = {r.get("Id"): r.get("Target") for r in rels}
    rid = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    out = []
    for sh in wb.iter(M + "sheet"):
        t = target[sh.get(rid)].lstrip("/")
        t = t if t.startswith("xl/") else "xl/" + t
        rows = []
        for r in ET.fromstring(z.read(t)).iter(M + "row"):
            row = {}
            for c in r.findall(M + "c"):
                col = 0
                for ch in re.match(r"[A-Z]+", c.get("r")).group():
                    col = col * 26 + ord(ch) - 64
                typ, v = c.get("t"), c.find(M + "v")
                if typ == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter(M + "t"))
                elif v is None:
                    val = ""
                elif typ == "s":
                    val = shared[int(v.text)]
                elif typ in ("str", "b", "e"):
                    val = v.text or ""
                else:
                    val = excel_value(v.text or "", int(c.get("s", 0)) in date_styles)
                row[col] = val
            rows.append((int(r.get("r")), [row.get(k, "") for k in range(1, max(row, default=0) + 1)]))
        if any(any(str(x).strip() for x in r) for _, r in rows):
            out.append(f"## Sheet: {sh.get('name')}\n" + "\n".join(f"[row {n}] " + " | ".join(str(c).strip() for c in r) for n, r in rows if any(str(c).strip() for c in r)))
    return "\n\n".join(out)


def read_docx(path):
    z = zipfile.ZipFile(path)
    body = ET.fromstring(z.read("word/document.xml")).find(W + "body")
    out = []
    for el in body:
        if el.tag == W + "p":
            t = "".join(x.text or "" for x in el.iter(W + "t"))
            if t.strip():
                out.append(t)
        elif el.tag == W + "tbl":
            rows = [["".join(x.text or "" for x in tc.iter(W + "t")) for tc in tr.findall(W + "tc")] for tr in el.findall(W + "tr")]
            out.append(table(rows))
    return "\n".join(out)


def html_text(src):
    src = re.sub(r"(?is)<(script|style|head)[^>]*>.*?</\1>", "", src)
    def tbl(m):
        rows = []
        for tr in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", m.group(0)):
            cells = re.findall(r"(?is)<t[dh][^>]*>(.*?)</t[dh]>", tr)
            rows.append([" ".join(html.unescape(re.sub(r"(?s)<[^>]+>", " ", c)).split()) for c in cells])
        return "\n" + table(rows) + "\n"
    src = re.sub(r"(?is)<table[^>]*>.*?</table>", tbl, src)
    src = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h[1-6])>", "\n", src)
    text = html.unescape(re.sub(r"(?s)<[^>]+>", " ", src))
    return "\n".join(" ".join(l.split()) for l in text.splitlines() if l.strip())


def read_pdf(path):
    try:
        from pypdf import PdfReader
    except ImportError:
        return "(no PDF text reader installed: read the PDF pages directly, or run `pip install pypdf` and try again)"
    pages = []
    for p in PdfReader(path).pages:
        try:  # keep columns on one line, so each table row stays together
            pages.append(p.extract_text(extraction_mode="layout") or "")
        except TypeError:  # older pypdf
            pages.append(p.extract_text() or "")
    if len(re.sub(r"\s", "", "".join(pages))) < 20:
        return "(no text layer: this looks like a scan. Read the pages directly as images)"
    return "\n".join(f"## Page {i}\n{p.rstrip()}" for i, p in enumerate(pages, 1) if p.strip())


def ics_to_events(text):
    cal = parse_ics(text)
    tzname = cal["calendar"].get("X-WR-TIMEZONE")
    out = {"calendar": {"name": unescape(cal["calendar"].get("X-WR-CALNAME", "")) or None, "timezone": tzname}, "events": []}
    for ev in cal["events"]:
        ps, vs = prop(ev, "DTSTART")
        if not vs:
            continue
        try:
            s, zs = ics_value_to_dt(ps, vs)
        except CalendarError:
            continue
        e = {"title": unescape(prop(ev, "SUMMARY")[1] or "")}
        pe, ve = prop(ev, "DTEND")
        en = ics_value_to_dt(pe, ve)[0] if ve else None
        if isinstance(s, datetime):
            e["start"] = s.strftime("%Y-%m-%dT%H:%M")
            if en:
                e["end"] = en.strftime("%Y-%m-%dT%H:%M")
            if zs and zs in WINDOWS_ZONES and zs != "UTC":
                e["source"] = f"time zone was the Windows name '{zs}'"
                zs = iana(zs)
            if zs and zs != tzname:
                e["timezone"] = zs
        else:
            e["start"], e["all_day"] = s.isoformat(), True
            if en and en - s > timedelta(days=1):
                e["end"] = (en - timedelta(days=1)).isoformat()
        for k, f in (("LOCATION", "location"), ("DESCRIPTION", "description"), ("UID", "uid")):
            v = prop(ev, k)[1]
            if v:
                e[f] = unescape(v)
        st = prop(ev, "STATUS")[1]
        if st and st.upper() != "CONFIRMED":
            e["status"] = st.lower()
        rr = prop(ev, "RRULE")[1]
        if rr:
            r = parse_rrule(rr)
            rep = {"freq": r.get("FREQ", "").lower()}
            if r.get("INTERVAL"):
                rep["interval"] = int(r["INTERVAL"])
            if r.get("BYDAY"):
                days = r["BYDAY"].split(",")
                n = re.match(r"[+-]?\d+", days[0])
                if n:
                    rep["nth"] = int(n.group())
                rep["days"] = [re.sub(r"[+-]?\d+", "", d) for d in days]
            if r.get("COUNT"):
                rep["count"] = int(r["COUNT"])
            if r.get("UNTIL"):
                u = r["UNTIL"]
                rep["until"] = f"{u[:4]}-{u[4:6]}-{u[6:8]}"
            exs = []
            for pex, vex in props(ev, "EXDATE"):
                for v in vex.split(","):
                    try:
                        exs.append(str(ics_value_to_dt(pex, v)[0])[:10])
                    except CalendarError:
                        pass
            if exs:
                rep["except"] = exs
            other = set(r) - {"FREQ", "INTERVAL", "BYDAY", "COUNT", "UNTIL", "WKST"}
            if other:
                rep["_note"] = "rule parts not carried over: " + ", ".join(sorted(other)) + f" (original: {rr})"
            e["repeat"] = rep
        out["events"].append(e)
    if not tzname:  # use the zone most events are in, so the rebuilt file doesn't fall back to UTC
        zones = [e.get("timezone") for e in out["events"] if e.get("timezone") and e["timezone"] != "UTC"]
        if zones:  # most common zone; a tie goes to the one that appears first
            top = max(zones, key=lambda z: (zones.count(z), -zones.index(z)))
            out["calendar"]["timezone"] = top
            for e in out["events"]:
                if e.get("timezone") == top:
                    del e["timezone"]
    return json.dumps(out, indent=1, ensure_ascii=False)


def read_eml(path, att_dir=None):
    msg = email.message_from_bytes(open(path, "rb").read(), policy=policy.default)
    lines = [f"Subject: {msg.get('subject', '')}", f"From: {msg.get('from', '')}", f"Date: {msg.get('date', '')}", ""]
    body = msg.get_body(preferencelist=("plain", "html"))
    if body is not None:
        content = body.get_content()
        lines.append(html_text(content) if body.get_content_type() == "text/html" else content.strip())
    if att_dir and not any(True for _ in msg.iter_attachments()):
        lines.append("\n(no attachments in this email)")
    for part in msg.iter_attachments():
        name = part.get_filename() or part.get_content_type()
        data = part.get_payload(decode=True) or b""
        lines.append(f"\n## Attachment: {name} ({part.get_content_type()}, {len(data)} bytes)")
        if part.get_content_type() == "text/calendar" or name.lower().endswith(".ics"):
            lines.append(ics_to_events(decode(data)))
        elif att_dir:
            os.makedirs(att_dir, exist_ok=True)
            p = os.path.join(att_dir, os.path.basename(name))
            open(p, "wb").write(data)
            lines.append(f"(saved to {p}: read it with this script or look at it directly)")
    for part in msg.walk():  # calendar invites sent inline rather than as attachments
        if part.get_content_type() == "text/calendar" and part.get_content_disposition() != "attachment":
            lines.append("\n## Calendar invite in the email\n" + ics_to_events(decode(part.get_payload(decode=True) or b"")))
    return "\n".join(lines)


def read_any(path, att_dir=None):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".csv", ".tsv"):
        return read_csv(path)
    if ext in (".xlsx", ".xlsm"):
        return read_xlsx(path)
    if ext == ".xls":
        return "(old .xls workbook: save it as .xlsx or CSV first)"
    if ext == ".docx":
        return read_docx(path)
    if ext in (".html", ".htm"):
        return html_text(decode(open(path, "rb").read()))
    if ext == ".eml":
        return read_eml(path, att_dir)
    if ext == ".pdf":
        return read_pdf(path)
    if ext in (".ics", ".ical", ".ifb"):
        return ics_to_events(decode(open(path, "rb").read()))
    if ext in (".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".bmp", ".tif", ".tiff"):
        return "(image: look at it directly to read the schedule)"
    return decode(open(path, "rb").read())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--out")
    ap.add_argument("--attachments", help="folder to save email attachments in")
    ap.add_argument("--events-json", help="for one .ics input: write it as a ready-to-edit events.json file at this path")
    a = ap.parse_args()
    if a.events_json:
        if len(a.files) != 1 or not a.files[0].lower().endswith((".ics", ".ical")):
            sys.exit("--events-json takes exactly one .ics file")
        data = json.loads(ics_to_events(decode(open(a.files[0], "rb").read())))
        if not data["calendar"].get("name"):
            data["calendar"]["name"] = os.path.splitext(os.path.basename(a.files[0]))[0]
        if not data["calendar"].get("timezone"):
            print("NOTE: no time zone in the file; set calendar.timezone before building, or times will be UTC")
        json.dump(data, open(a.events_json, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"Written {a.events_json}: {len(data['events'])} event(s)")
        return
    parts = []
    for p in a.files:
        try:
            parts.append(f"# {os.path.basename(p)}\n{read_any(p, a.attachments)}")
        except (zipfile.BadZipFile, KeyError, ET.ParseError) as x:
            parts.append(f"# {os.path.basename(p)}\n(couldn't read: {type(x).__name__}: {x})")
    text = "\n\n".join(parts) + "\n"
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
        print(f"Written {a.out} ({len(text)} characters)")
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
