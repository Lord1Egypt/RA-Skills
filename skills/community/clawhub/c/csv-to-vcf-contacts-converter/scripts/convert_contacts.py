#!/usr/bin/env python3
"""Convert contacts between CSV, Excel and vCard (.vcf), both ways, without losing a field.

    python3 convert_contacts.py contacts.csv --to vcf --out contacts.vcf        # CSV or Excel -> vCard 3.0
    python3 convert_contacts.py phone.vcf --to xlsx --out contacts.xlsx         # vCard -> Excel
    python3 convert_contacts.py list.xlsx --inspect                             # show how the columns are read
    python3 convert_contacts.py a.vcf b.csv --to google --out google.csv --country GB --phones international

Reads Google, Outlook and iCloud exports, any spreadsheet of contacts (CSV, TSV, .xlsx, also without a header
row) and vCard 2.1/3.0/4.0. Writes vCard 3.0 (iPhone, Android, Google, Outlook), 4.0, 2.1 (older phones),
Google CSV, Outlook CSV or .xlsx. Writes a report next to the output and checks that every name, email and
phone number in the input is in the output. Exit code: 0 done, 1 something didn't carry over, 3 bad input.
Standard library only.
"""
import argparse, csv, io, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from contacts_core import COUNTRIES, decode_bytes, display_name, email_key, fallback_name, phone_key, read_vcf, write_vcard
from contacts_csv import read_csv, write_google, write_outlook
import contacts_xlsx
import vcard_versions
from contact_names import PREFIXES, split_name
from columns import PLAIN, aliased, field_of
from convert_report import inspect_text, report_text

FORMATS = {"vcf": ".vcf", "vcf3": ".vcf", "vcf4": ".vcf", "vcf21": ".vcf", "google": ".csv", "csv": ".csv",
           "outlook": ".csv", "xlsx": ".xlsx"}
FIELD_HEADERS = {"name": "Name", "first": "First Name", "last": "Last Name", "middle": "Middle Name", "nickname": "Nickname",
                 "email": "Email", "phone": "Phone", "mobile": "Mobile", "home phone": "Home Tel",
                 "work phone": "Work Tel", "company": "Company", "title": "Job Title", "department": "Department",
                 "street": "Street", "city": "City", "region": "State", "postcode": "Postcode", "country": "Country",
                 "note": "Notes", "birthday": "Birthday", "website": "Website", "tags": "Tags"}
HINT = re.compile(r"name|mail|phone|mobile|cell|tel|company|organi|title|address|street|city|zip|post|country|note|"
                  r"birth|web|url|tag|group|label|first|last|surname|contact", re.I)
PHONEISH = re.compile(r"[+(]?\d[\d\s().\-/]{5,}\d(\s*(?:ext\.?|x)\s*\d+)?|\d(\.\d+)?E\+?\d+", re.I)
ANGLE = re.compile(r"^\s*\"?([^\"<]*?)\"?\s*<([^<>@\s]+@[^<>\s]+)>\s*$")
SCI = re.compile(r"^\d(\.\d+)?E\+?\d+$", re.I)


# ---------------------------------------------------------------- reading
def _rows_from_text(raw):
    text = decode_bytes(raw) or ""
    first = text.splitlines()[0] if text.strip() else ""
    delim = max((",", ";", "\t"), key=first.count) if first else ","
    rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    while rows and not any(x.strip() for x in rows[0]):  # blank lines before the header
        rows.pop(0)
    return rows


def _split_angle(rows):
    """'Jane Doe <jane@example.com>' cells become a name column and an email column."""
    width = max(len(r) for r in rows)
    for i in reversed(range(width)):
        vals = [r[i] for r in rows if i < len(r) and r[i].strip()]
        if vals and sum(bool(ANGLE.match(v)) for v in vals) > len(vals) / 2:
            for r in rows:
                m = ANGLE.match(r[i]) if i < len(r) else None
                if i < len(r):
                    r[i:i + 1] = [m.group(1).strip(), m.group(2)] if m else ["", r[i]]
    return rows


def _guess_header(rows):
    width = max(len(r) for r in rows)
    head, text_cols = [], 0
    for i in range(width):
        vals = [r[i].strip() for r in rows if i < len(r) and r[i].strip()]
        if vals and sum("@" in v for v in vals) > len(vals) / 2:
            head.append("Email")
        elif vals and sum(bool(PHONEISH.fullmatch(v)) for v in vals) > len(vals) / 2:
            head.append("Phone")
        else:
            head.append(["Name", "Company"][text_cols] if text_cols < 2 else "Notes")
            text_cols += 1
    return head


def _dedupe(head):
    seen, out = {}, []
    for h in head:
        h = (h or "").strip() or "Column"
        seen[h.lower()] = seen.get(h.lower(), 0) + 1
        out.append(h if seen[h.lower()] == 1 else f"{h} {seen[h.lower()]}")
    return out


def load_table(rows, src, mapping, info):
    """A table (first row = header, unless there is none) -> contacts, through the shared CSV reader."""
    if not rows:
        return []
    head = rows[0]
    headerless = not any(HINT.search(c or "") for c in head) and \
        any("@" in c or PHONEISH.fullmatch(c.strip()) for c in head if c)
    if headerless:
        body = _split_angle([list(r) for r in rows])
        head = _guess_header(body)
        info["notes"].append(f"{src}: no header row; columns read as {', '.join(head)}")
    else:
        body = rows[1:]
    orig = _dedupe(head)
    named = aliased(orig, body, mapping)
    keep = [i for i, h in enumerate(orig) if mapping.get(h.lower()) != "skip"]
    head = _dedupe([FIELD_HEADERS[mapping[orig[i].lower()]] if mapping.get(orig[i].lower()) else named[i] for i in keep])
    body = [[(r[i] if i < len(r) else "") for i in keep] for r in body]
    if info.get("xlsx"):
        for j, h in enumerate(head):
            if field_of(h) == "bday":
                for r in body:
                    r[j] = contacts_xlsx.excel_date(r[j])
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(head)
    w.writerows(body)
    kind, contacts = read_csv(buf.getvalue().encode("utf-8"), src)
    info["layouts"].append((src, {"google": "Google Contacts CSV", "outlook": "Outlook CSV"}.get(kind, "spreadsheet")))
    if kind == "generic":
        info["mapping"] += [(src, orig[i], h, PLAIN.get(field_of(h), "kept in Notes")) for i, h in zip(keep, head)]
    kept = {c["id"] for c in contacts}
    shift = 1 if headerless else 0  # file row numbers: the regenerated table always has a header in row 1
    info["skipped"] += [f"{src} row {k - shift}" for k in range(2, len(body) + 2) if f"{src}#{k}" not in kept]
    return contacts


def load(path, args, info):
    src = os.path.basename(path)
    low = path.lower()
    if low.endswith((".vcf", ".vcard")):
        info["layouts"].append((src, "vCard"))
        return read_vcf(decode_bytes(open(path, "rb").read()), src)
    if low.endswith((".xlsx", ".xlsm")):
        sheets = contacts_xlsx.sheets(path)
        if args.sheet:
            sheets = [s for s in sheets if s[0] == args.sheet] or sys.exit(f"{path}: no sheet named {args.sheet}")
        if not sheets:
            return []
        name, rows = sheets[0]
        if len(sheets) > 1 and not args.sheet:
            info["notes"].append(f"{src}: read sheet '{name}'; other sheets ({', '.join(s[0] for s in sheets[1:])}) "
                                 "were not read (use --sheet)")
        info["xlsx"] = True
        return load_table(rows, src, args.mapping, info)
    info["xlsx"] = False
    return load_table(_rows_from_text(open(path, "rb").read()), src, args.mapping, info)


# ---------------------------------------------------------------- checks and changes
def tidy(contacts, args, info):
    for c in contacts:
        if c["title"].lower().strip(".") in PREFIXES and not c["prefix"]:  # a 'Title' column holding Mr/Ms
            c["prefix"], c["title"] = c["title"], ""
        info["split"] += split_name(c)
        who = fallback_name(c)
        for item in c["phones"]:
            v = item[1]
            if SCI.match(v.replace(" ", "")):
                info["warn"].append(f"{who}: phone '{v}' was turned into a number by Excel and its last digits may be "
                                    "lost; export the column as text and convert again")
            elif len(re.sub(r"\D", "", v)) < 7:
                info["warn"].append(f"{who}: phone '{v}' is too short to dial")
            elif re.fullmatch(r"[1-9]\d{8,9}", v) and COUNTRIES.get(args.country.upper(), ("", False))[1] and \
                    not v.startswith(COUNTRIES[args.country.upper()][0]):  # 7700900501: Excel ate the 0
                fix = phone_key(v, args.country) if args.phones == "international" else None
                if fix:
                    item[1] = fix
                    info["changed"] += 1
                info["warn"].append(f"{who}: '{v}' looks like a number Excel stored without its leading 0; "
                                    + (f"written as {fix}" if fix else "add the 0, or use --phones international"))
            elif re.fullmatch(r"\d{11,13}", v) and v.startswith(COUNTRIES.get(args.country.upper(), ("-",))[0]) \
                    and args.phones == "keep":  # 447700900500: the + went missing
                info["warn"].append(f"{who}: '{v}' looks like +{v} without its +; add it, or use --phones international")
            elif args.phones == "international":
                k = phone_key(v, args.country)
                if k and k.startswith("+") and k != v:
                    item[1] = k
                    info["changed"] += 1
                elif not (k or "").startswith("+"):
                    info["warn"].append(f"{who}: phone '{v}' has no area code, left as written")
            elif not v.lstrip().startswith(("+", "00")):
                info["local"] += 1
        for t, v in c["emails"]:
            if not email_key(v) or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v.strip()):
                info["warn"].append(f"{who}: '{v}' doesn't look like an email address")
        if not (display_name(c) or c["org"]):
            info["noname"] += 1
        if args.no_photos:
            c["photo"] = None


def signature(contacts, country):
    """What must survive conversion: names, email addresses and phone numbers (compared on their digits)."""
    names = sorted(re.sub(r"\s+", " ", fallback_name(c).strip().lower()) for c in contacts)
    emails = sorted(email_key(v) or v.lower() for c in contacts for _, v in c["emails"])
    phones = sorted((phone_key(v, country) or re.sub(r"\D", "", v)).lstrip("+")[-9:] for c in contacts for _, v in c["phones"])
    return names, emails, phones


# ---------------------------------------------------------------- writing
def render(contacts, fmt):
    if fmt in ("vcf", "vcf3", "vcf4", "vcf21"):
        text = "".join(write_vcard(c).replace("PRODID:-//merge-duplicate-contacts//EN", "PRODID:-//csv-to-vcf-contacts-converter//EN")
                       for c in contacts)
        if fmt == "vcf4":
            text = vcard_versions.to_40(text)
        elif fmt == "vcf21":
            text = "".join(vcard_versions.to_21(card + "END:VCARD\r\n") for card in text.split("END:VCARD\r\n") if card.strip())
        return text, []
    if fmt == "outlook":
        return write_outlook(contacts)
    return write_google(contacts)


def save(contacts, fmt, path):
    text, overflow = render(contacts, fmt)
    if fmt == "xlsx":
        rows = list(csv.reader(io.StringIO(text)))
        rows = [["Name"] + rows[0]] + [[fallback_name(c)] + r for c, r in zip(contacts, rows[1:])]
        lab = rows[0].index("Labels")
        for r in rows[1:]:
            r[lab] = " ::: ".join(x for x in r[lab].split(" ::: ") if x != "* myContacts")
        used = [i for i in range(len(rows[0])) if any(r[i] for r in rows[1:])]
        contacts_xlsx.write(path, [rows[0][i] for i in used], [[r[i] for i in used] for r in rows[1:]])
    else:
        with open(path, "w", encoding="utf-8-sig" if fmt in ("google", "csv", "outlook") else "utf-8", newline="") as f:
            f.write(text)
    return overflow


def reread(path, fmt):
    if fmt.startswith("vcf"):
        return read_vcf(open(path, encoding="utf-8").read(), os.path.basename(path))
    if fmt == "xlsx":
        rows = contacts_xlsx.sheets(path)[0][1]
        buf = io.StringIO()
        csv.writer(buf).writerows(rows)
        return read_csv(buf.getvalue().encode("utf-8"), path)[1]
    return read_csv(open(path, "rb").read(), path)[1]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="contact files: .csv .tsv .txt .xlsx .vcf")
    ap.add_argument("--to", choices=sorted(FORMATS), default="vcf", help="vcf = vCard 3.0; csv = Google CSV")
    ap.add_argument("--out", help="output file (default: contacts.<ext> next to the first input)")
    ap.add_argument("--country", default="US", help="country for numbers without a country code (US, GB, FR...)")
    ap.add_argument("--phones", choices=["keep", "international"], default="keep",
                    help="international: write every number as +<country code>...")
    ap.add_argument("--split", type=int, default=0, help="at most this many contacts per output file")
    ap.add_argument("--sheet", help="Excel sheet to read (default: the first with data)")
    ap.add_argument("--map", action="append", default=[], metavar="COLUMN=FIELD",
                    help=f"read a column as a field ({', '.join(FIELD_HEADERS)}, skip)")
    ap.add_argument("--no-photos", action="store_true", help="leave photos out (smaller files)")
    ap.add_argument("--inspect", action="store_true", help="show how the input is read; write nothing")
    args = ap.parse_args(argv)
    args.mapping = {}
    for m in args.map:
        col, _, field = m.rpartition("=")
        if not col or field.strip().lower() not in list(FIELD_HEADERS) + ["skip"]:
            sys.exit(f"--map {m!r}: use COLUMN=FIELD with FIELD one of {', '.join(FIELD_HEADERS)}, skip")
        args.mapping[col.strip().lower()] = field.strip().lower()

    info = {"layouts": [], "mapping": [], "skipped": [], "notes": [], "warn": [], "changed": 0, "noname": 0, "split": 0, "local": 0}
    contacts = []
    for p in args.inputs:
        if not os.path.exists(p):
            sys.exit(f"{p}: file not found")
        try:
            contacts += load(p, args, info)
        except Exception as e:  # a damaged file shouldn't stop the others
            print(f"{p}: couldn't read it ({type(e).__name__}: {e})", file=sys.stderr)
            info["notes"].append(f"{os.path.basename(p)}: couldn't read it ({type(e).__name__})")
    tidy(contacts, args, info)  # deliberate changes only (names split, numbers reformatted), all reported
    before = signature(contacts, args.country)

    if args.inspect:
        print(inspect_text(contacts, info))
        return 0 if contacts else 3
    if not contacts:
        print("No contacts found in the input.", file=sys.stderr)
        return 3

    ext = FORMATS[args.to]
    out = args.out or os.path.join(os.path.dirname(os.path.abspath(args.inputs[0])), "contacts" + ext)
    base, oext = os.path.splitext(out)
    oext = oext or ext
    size = args.split if args.split > 0 else len(contacts)
    chunks = [contacts[i:i + size] for i in range(0, len(contacts), size)]
    paths = [f"{base}{oext}" if len(chunks) == 1 else f"{base}-{n:03d}{oext}" for n in range(1, len(chunks) + 1)]
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    overflow = []
    for chunk, path in zip(chunks, paths):
        overflow += save(chunk, args.to, path)
    after = []
    for path in paths:
        after += reread(path, args.to)
    lost = compare(before, signature(after, args.country), overflow, args)
    report = report_text(args, contacts, info, paths, overflow, lost)
    with open(base + "-report.md", "w", encoding="utf-8") as f:
        f.write(report)
    print(report)
    return 1 if lost else 0


def compare(before, after, overflow, args):
    lost = []
    for label, a, b in zip(("name", "email", "phone"), before, after):
        missing = list(a)
        for x in b:
            if x in missing:
                missing.remove(x)
        moved = [x for _, items in overflow for x in items]
        if label == "phone":
            missing = [m for m in missing if m not in {re.sub(r"\D", "", o)[-9:] for o in moved}]
        if label == "email":
            missing = [m for m in missing if m not in {o.split(": ", 1)[-1].lower() for o in moved}]
        lost += [f"{label} {m or '(blank)'}" for m in missing]
    return lost


if __name__ == "__main__":
    sys.exit(main())
