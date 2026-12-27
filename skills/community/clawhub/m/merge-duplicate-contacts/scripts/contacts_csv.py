#!/usr/bin/env python3
"""Contact CSV files: read Google Contacts, Outlook and any other spreadsheet of contacts; write Google and
Outlook import CSVs. Columns that don't map to a contact field are kept in the note as 'Column: value', so
nothing is dropped. Standard library only."""
import csv, io, re
from contacts_core import ADR_KEYS, decode_bytes, new_contact

SEP = " ::: "  # Google puts several values in one cell with this


def flavour(headers):
    h = set(headers)
    if {"E-mail 1 - Value", "Phone 1 - Value"} & h or "Given Name" in h:
        return "google"
    known = {"First Name", "Middle Name", "Last Name", "Title", "Suffix", "Nickname", "Company", "Department",
             "Job Title", "E-mail Address", "E-mail 2 Address", "E-mail 3 Address", "Notes", "Categories", "Birthday",
             "Web Page", "Anniversary"} | {k for k, _ in OUT_PHONES} | {f"{p} {v}" for p in OUT_ADRS for v in
             ("Street", "City", "State", "Postal Code", "Country/Region", "PO Box", "Street 2", "Street 3")}
    if {"E-mail Address", "Mobile Phone", "Business Phone", "Home Phone"} & h and len(h & known) >= 0.6 * len(h):
        return "outlook"  # an Outlook export, not just a sheet with a 'Mobile Phone' column
    return "generic"


def _label(s):
    s = str(s or "").strip().lstrip("*").strip().lower()
    return {"mobile": "cell", "personal": "home", "business": "work", "work fax": "work,fax", "home fax": "home,fax"}.get(s, s)


def _date(v):
    v = str(v or "").strip()
    if v in ("", "0/0/00", "0/0/0000", "00/00/0000"):
        return ""
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", v)  # Outlook exports US month/day/year
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else v


def _google(row, c):
    g = row.get
    c["given"] = g("First Name") or g("Given Name") or ""
    c["middle"] = g("Middle Name") or g("Additional Name") or ""
    c["family"] = g("Last Name") or g("Family Name") or ""
    c["prefix"], c["suffix"], c["nickname"] = g("Name Prefix") or "", g("Name Suffix") or "", g("Nickname") or ""
    c["fn"] = g("Name") or g("File As") or ""
    c["org"] = g("Organization Name") or g("Organization 1 - Name") or ""
    c["title"] = g("Organization Title") or g("Organization 1 - Title") or ""
    c["dept"] = g("Organization Department") or g("Organization 1 - Department") or ""
    c["bday"], c["note"] = g("Birthday") or "", g("Notes") or ""
    labels = g("Labels") or g("Group Membership") or ""
    c["cats"] = [x.strip() for x in labels.split(SEP) if x.strip() and not x.strip().startswith("*")]
    if (g("Photo") or "").startswith("http"):
        c["photo"] = [{}, "", g("Photo")]
    used = {"First Name", "Given Name", "Middle Name", "Additional Name", "Last Name", "Family Name", "Name Prefix",
            "Name Suffix", "Nickname", "Name", "File As", "Organization Name", "Organization 1 - Name", "Organization Title",
            "Organization 1 - Title", "Organization Department", "Organization 1 - Department", "Birthday", "Notes",
            "Labels", "Group Membership", "Photo"}
    for h in row:
        m = re.match(r"(E-mail|Phone|Website|Address|Relation|Event|Custom Field|IM) (\d+) - (\w[\w ]*)$", h or "")
        if not m:
            continue
        used.add(h)
        kind, n, part = m.groups()
        lab = _label(g(f"{kind} {n} - Label") or g(f"{kind} {n} - Type"))
        if part != "Value" and kind != "Address":
            continue
        if kind in ("E-mail", "Phone", "Website"):
            key = {"E-mail": "emails", "Phone": "phones", "Website": "urls"}[kind]
            c[key] += [[lab, v.strip()] for v in (g(h) or "").split(SEP) if v.strip()]
        elif kind == "Address" and part == "Street":
            parts = {"street": "Street", "city": "City", "po": "PO Box", "region": "Region", "code": "Postal Code",
                     "country": "Country", "ext": "Extended Address"}
            a = {k: (g(f"Address {n} - {v}") or "").strip() for k, v in parts.items()}
            if not any(a.values()):
                a["street"] = (g(f"Address {n} - Formatted") or "").strip()
            if any(a.values()):
                c["adrs"].append(dict(a, type=lab))
        elif kind != "Address" and (g(h) or "").strip():
            c["extra"].append(f"X-GOOGLE-{kind.upper().replace(' ', '-')};TYPE={lab or 'other'}:{g(h).strip()}")
    return used | {h for h in row if re.match(r"(E-mail|Phone|Website|Address|Relation|Event|Custom Field|IM) \d+ - ", h or "")}


OUT_PHONES = [("Home Phone", "home"), ("Home Phone 2", "home"), ("Business Phone", "work"), ("Business Phone 2", "work"),
              ("Mobile Phone", "cell"), ("Car Phone", "car"), ("Other Phone", "other"), ("Primary Phone", "main"),
              ("Pager", "pager"), ("Business Fax", "work,fax"), ("Home Fax", "home,fax"), ("Other Fax", "fax"),
              ("Company Main Phone", "work,main"), ("Assistant's Phone", "assistant"), ("Callback", "other"),
              ("Radio Phone", "other"), ("TTY/TDD Phone", "other"), ("ISDN", "other"), ("Telex", "other")]
OUT_ADRS = {"Business": "work", "Home": "home", "Other": "other"}


def _outlook(row, c):
    g = lambda k: (row.get(k) or "").strip()
    c["given"], c["middle"], c["family"] = g("First Name"), g("Middle Name"), g("Last Name")
    c["prefix"], c["suffix"], c["nickname"] = g("Title"), g("Suffix"), g("Nickname")
    c["org"], c["dept"], c["title"] = g("Company"), g("Department"), g("Job Title")
    c["bday"], c["anniv"], c["note"] = _date(g("Birthday")), _date(g("Anniversary")), g("Notes")
    c["cats"] = [x.strip() for x in re.split(r"[;,]", g("Categories")) if x.strip()]
    used = {"First Name", "Middle Name", "Last Name", "Title", "Suffix", "Nickname", "Company", "Department", "Job Title",
            "Birthday", "Anniversary", "Notes", "Categories", "Priority", "Private", "Sensitivity", "Gender", "Initials",
            "E-mail Type", "E-mail 2 Type", "E-mail 3 Type", "E-mail Display Name", "E-mail 2 Display Name", "E-mail 3 Display Name"}
    for k in ("E-mail Address", "E-mail 2 Address", "E-mail 3 Address"):
        used.add(k)
        if g(k):
            c["emails"].append(["", g(k)])
    for k, t in OUT_PHONES:
        used.add(k)
        if g(k):
            c["phones"].append([t, g(k)])
    for pre, t in OUT_ADRS.items():
        cols = {"street": "Street", "city": "City", "region": "State", "code": "Postal Code", "country": "Country/Region", "po": "PO Box"}
        a = {k: g(f"{pre} {v}") for k, v in cols.items()}
        used |= {f"{pre} {v}" for v in cols.values()} | {f"{pre} Street 2", f"{pre} Street 3"}
        a["street"] = ", ".join(x for x in (a["street"], g(f"{pre} Street 2"), g(f"{pre} Street 3")) if x)
        if any(a.values()):
            c["adrs"].append(dict(a, ext="", type=t))
    for k in ("Web Page", "Personal Web Page"):
        used.add(k)
        if g(k):
            c["urls"].append(["home" if k.startswith("Personal") else "work", g(k)])
    return used


GENERIC = [  # (pattern on the lower-cased header, field)
    (r"^(full |display )?name$|^contact( name)?$", "fn"), (r"first|given|forename", "given"), (r"last|surname|family", "family"),
    (r"middle", "middle"), (r"e-?mail|^mail", "emails"), (r"phone|mobile|cell|tel|number|whatsapp", "phones"),
    (r"company|organi[sz]ation|employer|business name", "org"), (r"job|title|position|role", "title"),
    (r"department", "dept"), (r"street|address", "street"), (r"city|town", "city"), (r"state|county|province|region", "region"),
    (r"zip|post ?code|postal", "code"), (r"country", "country"), (r"note|comment", "note"), (r"birth|dob", "bday"),
    (r"web|url|site", "urls"), (r"nick", "nickname"), (r"tag|group|label|categor", "cats"),
]


def _generic(row, c):
    used, adr = set(), {k: "" for k in ADR_KEYS}
    for h, v in row.items():
        v = (v or "").strip()
        hl = (h or "").strip().lower()
        field = next((f for p, f in GENERIC if re.search(p, hl)), None)
        if not field:
            continue
        used.add(h)
        if not v:
            continue
        t = "cell" if re.search(r"mobile|cell", hl) else "home" if "home" in hl else "work" if re.search(r"work|office|business", hl) else ""
        if field in ("emails", "phones", "urls"):
            c[field] += [[t, x.strip()] for x in re.split(r"[;\n]| ::: ", v) if x.strip()]
        elif field in ADR_KEYS:
            adr[field] = (adr[field] + ", " + v).strip(", ")
        elif field == "cats":
            c["cats"] += [x.strip() for x in re.split(r"[;,]", v) if x.strip()]
        elif field == "fn" and "," in v and not c["fn"]:
            c["fn"] = v
        else:
            c[field] = (c[field] + " " + v).strip() if field == "note" and c[field] else v
    if any(adr.values()):
        c["adrs"].append(dict(adr, type=""))
    return used


def read_csv(raw, src):
    text = decode_bytes(raw)
    first = text.splitlines()[0] if text else ""
    delim = max((",", ";", "\t"), key=first.count)
    rows = list(csv.DictReader(io.StringIO(text), delimiter=delim))
    kind = flavour(rows[0].keys() if rows else [])
    out = []
    for i, row in enumerate(rows, 2):  # row 1 is the header
        c = new_contact(f"{src}#{i}", src)
        used = {"google": _google, "outlook": _outlook, "generic": _generic}[kind](row, c)
        leftover = [f"{h}: {v.strip()}" for h, v in row.items() if h and h not in used and isinstance(v, str) and v.strip()]
        if leftover:
            c["note"] = "\n".join(x for x in [c["note"]] + leftover if x)
        if any(c[k] for k in ("given", "family", "fn", "org", "emails", "phones", "note")):
            out.append(c)
    return kind, out


# ---------- writing ----------
def _cell(s):
    return str(s or "")


def write_google(contacts):
    ne = max([len(c["emails"]) for c in contacts] + [1])
    np_ = max([len(c["phones"]) for c in contacts] + [1])
    na = max([len(c["adrs"]) for c in contacts] + [1])
    nw = max([len(c["urls"]) for c in contacts] + [1])
    head = ["First Name", "Middle Name", "Last Name", "Name Prefix", "Name Suffix", "Nickname", "Organization Name",
            "Organization Title", "Organization Department", "Birthday", "Notes", "Labels"]
    for i in range(1, ne + 1):
        head += [f"E-mail {i} - Label", f"E-mail {i} - Value"]
    for i in range(1, np_ + 1):
        head += [f"Phone {i} - Label", f"Phone {i} - Value"]
    for i in range(1, na + 1):
        head += [f"Address {i} - {p}" for p in ("Label", "Street", "City", "PO Box", "Region", "Postal Code", "Country", "Extended Address")]
    for i in range(1, nw + 1):
        head += [f"Website {i} - Label", f"Website {i} - Value"]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(head)
    lab = lambda t: ("Work Fax" if t == "work,fax" else "Home Fax" if t == "home,fax"
                     else t.split(",")[0].replace("cell", "Mobile").title() if t else "")
    for c in contacts:
        given = c["given"] or ("" if c["family"] else c["fn"])
        r = [given, c["middle"], c["family"], c["prefix"], c["suffix"], c["nickname"], c["org"], c["title"], c["dept"],
             c["bday"], c["note"], SEP.join(["* myContacts"] + c["cats"])]
        for i in range(ne):
            r += [lab(c["emails"][i][0]), c["emails"][i][1]] if i < len(c["emails"]) else ["", ""]
        for i in range(np_):
            r += [lab(c["phones"][i][0]), c["phones"][i][1]] if i < len(c["phones"]) else ["", ""]
        for i in range(na):
            a = c["adrs"][i] if i < len(c["adrs"]) else {}
            r += [lab(a.get("type", "")), a.get("street", ""), a.get("city", ""), a.get("po", ""), a.get("region", ""),
                  a.get("code", ""), a.get("country", ""), a.get("ext", "")]
        for i in range(nw):
            r += [lab(c["urls"][i][0]), c["urls"][i][1]] if i < len(c["urls"]) else ["", ""]
        w.writerow([_cell(x) for x in r])
    return buf.getvalue(), []


def write_outlook(contacts):
    """Outlook has fixed columns (3 emails, one phone per type, one address per type). Anything that doesn't
    fit goes into Notes, and is listed in the returned overflow so the person knows."""
    head = ["First Name", "Middle Name", "Last Name", "Title", "Suffix", "Nickname", "Company", "Department", "Job Title",
            "E-mail Address", "E-mail 2 Address", "E-mail 3 Address"] + [k for k, _ in OUT_PHONES]
    for pre in OUT_ADRS:
        head += [f"{pre} {p}" for p in ("Street", "City", "State", "Postal Code", "Country/Region", "PO Box")]
    head += ["Web Page", "Personal Web Page", "Birthday", "Anniversary", "Categories", "Notes"]
    buf, overflow = io.StringIO(), []
    w = csv.DictWriter(buf, fieldnames=head)
    w.writeheader()
    for c in contacts:
        r = {"First Name": c["given"] or ("" if c["family"] else c["fn"]), "Middle Name": c["middle"], "Last Name": c["family"],
             "Title": c["prefix"], "Suffix": c["suffix"], "Nickname": c["nickname"], "Company": c["org"],
             "Department": c["dept"], "Job Title": c["title"], "Birthday": c["bday"], "Anniversary": c["anniv"],
             "Categories": ";".join(c["cats"])}
        extra = []
        for i, (_, v) in enumerate(c["emails"]):
            if i < 3:
                r[["E-mail Address", "E-mail 2 Address", "E-mail 3 Address"][i]] = v
            else:
                extra.append(f"Email: {v}")
        for t, v in c["phones"]:
            ts = set(t.split(","))
            slot = next((k for k, kt in OUT_PHONES if not r.get(k) and set(kt.split(",")) <= ts), None)
            slot = slot or next((k for k in ("Other Phone", "Mobile Phone", "Home Phone 2", "Business Phone 2", "Callback") if not r.get(k)), None)
            if slot:
                r[slot] = v
            else:
                extra.append(f"Phone ({t or 'other'}): {v}")
        for a in c["adrs"]:
            t = a.get("type", "")
            pre = "Business" if "work" in t else "Home" if "home" in t else "Other"
            if r.get(f"{pre} Street") or r.get(f"{pre} City"):
                pre = next((p for p in OUT_ADRS if not (r.get(f"{p} Street") or r.get(f"{p} City"))), None)
            if pre:
                street = ", ".join(x for x in (a.get("ext", ""), a.get("street", "")) if x)
                r.update({f"{pre} Street": street, f"{pre} City": a.get("city", ""), f"{pre} State": a.get("region", ""),
                          f"{pre} Postal Code": a.get("code", ""), f"{pre} Country/Region": a.get("country", ""), f"{pre} PO Box": a.get("po", "")})
            else:
                extra.append("Address: " + ", ".join(a.get(k, "") for k in ADR_KEYS if a.get(k)))
        for i, (_, v) in enumerate(c["urls"]):
            if i < 2:
                r[["Web Page", "Personal Web Page"][i]] = v
            else:
                extra.append(f"Website: {v}")
        r["Notes"] = "\n".join(x for x in [c["note"]] + extra if x)
        if extra:
            overflow.append((c["fn"] or c["given"] + " " + c["family"], extra))
        w.writerow({k: _cell(v) for k, v in r.items()})
    return buf.getvalue(), overflow
