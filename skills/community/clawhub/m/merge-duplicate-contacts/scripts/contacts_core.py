#!/usr/bin/env python3
"""Shared helpers for merge-duplicate-contacts: the contact record, vCard (2.1, 3.0, 4.0) reading, vCard 3.0
writing, and normalising phone numbers, emails and names so duplicates can be found. Standard library only.

A contact is a dict: id, src, given, family, middle, prefix, suffix, fn, nickname, org, dept, title,
emails [[type, value]], phones [[type, value]], adrs [{type, po, ext, street, city, region, code, country}],
urls [[type, value]], bday, anniv, note, cats [..], photo [params, value] or None, extra [raw vCard lines].
"""
import difflib, quopri, re, unicodedata, uuid

FIELDS = ("given", "family", "middle", "prefix", "suffix", "fn", "nickname", "org", "dept", "title", "bday", "anniv", "note")
ADR_KEYS = ("po", "ext", "street", "city", "region", "code", "country")


def new_contact(cid, src):
    c = {k: "" for k in FIELDS}
    c.update(id=cid, src=src, emails=[], phones=[], adrs=[], urls=[], cats=[], photo=None, extra=[])
    return c


def decode_bytes(raw):
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass


# ---------- normalising ----------
# country: (calling code, drop a leading 0 when adding the code)
COUNTRIES = {
    "US": ("1", False), "CA": ("1", False), "GB": ("44", True), "UK": ("44", True), "IE": ("353", True),
    "AU": ("61", True), "NZ": ("64", True), "DE": ("49", True), "FR": ("33", True), "ES": ("34", False),
    "IT": ("39", False), "NL": ("31", True), "BE": ("32", True), "CH": ("41", True), "AT": ("43", True),
    "SE": ("46", True), "NO": ("47", False), "DK": ("45", False), "FI": ("358", True), "PL": ("48", False),
    "PT": ("351", False), "GR": ("30", False), "IN": ("91", True), "PK": ("92", True), "BD": ("880", True),
    "ZA": ("27", True), "NG": ("234", True), "KE": ("254", True), "AE": ("971", True), "SA": ("966", True),
    "IL": ("972", True), "TR": ("90", True), "SG": ("65", False), "HK": ("852", False), "MY": ("60", True),
    "PH": ("63", True), "JP": ("81", True), "KR": ("82", True), "CN": ("86", True), "MX": ("52", False),
    "BR": ("55", True), "AR": ("54", True), "CO": ("57", False),
}
EXT = re.compile(r"(?i)\s*(?:ext\.?|extension|x|#)\s*\d{1,6}\s*$")


def phone_key(value, country="US"):
    """'+44 7700 900123', '07700 900123' (GB), '(555) 010-0199' (US) -> '+447700900123'. None if too short."""
    v = str(value or "").strip()
    v = re.sub(r"^tel:", "", v, flags=re.I)
    v = EXT.sub("", v)
    plus = v.startswith("+")
    d = re.sub(r"\D", "", v)
    if len(d) < 7:
        return None
    if plus:
        return "+" + d
    if d.startswith("00"):
        return "+" + d[2:]
    cc, trunk = COUNTRIES.get(str(country).upper(), ("1", False))
    if cc == "1":
        if len(d) == 11 and d.startswith("1"):
            return "+" + d
        if len(d) == 10:
            return "+1" + d
        return d  # local number without area code: compare as written
    if trunk and d.startswith("0"):
        return "+" + cc + d[1:]
    if d.startswith(cc) and len(d) > len(cc) + 7:  # code written without the +
        return "+" + d
    return "+" + cc + d


def email_key(value):
    v = re.sub(r"^mailto:", "", str(value or "").strip(), flags=re.I).strip().lower()
    return v if "@" in v else None


GENERIC_MAILBOXES = {"info", "office", "admin", "hello", "contact", "sales", "support", "enquiries", "inquiries",
                     "team", "accounts", "billing", "orders", "office.manager", "marketing", "careers", "jobs", "events", "reception", "help", "mail", "noreply", "no-reply", "bookings"}


def is_generic_email(key):
    return bool(key) and key.split("@")[0] in GENERIC_MAILBOXES


NICK = {}
for canon, names in {
    "robert": "bob bobby rob robbie bert", "william": "bill billy will willy liam", "elizabeth": "liz lizzie beth betty eliza libby",
    "katherine": "kate katie kathy kat catherine kathryn", "james": "jim jimmy jamie", "michael": "mike mikey mick",
    "david": "dave davey", "thomas": "tom tommy", "christopher": "chris kit", "alexander": "alex xander sandy",
    "alexandra": "alex sasha lexi", "samuel": "sam sammy", "samantha": "sam", "daniel": "dan danny",
    "benjamin": "ben benny", "joseph": "joe joey", "jennifer": "jen jenny", "matthew": "matt", "nicholas": "nick nicky",
    "anthony": "tony", "andrew": "andy drew", "stephen": "steve steven", "richard": "rick ricky dick rich",
    "patrick": "pat paddy", "edward": "ed eddie ted", "margaret": "maggie meg peggy", "jonathan": "jon jonny",
    "rebecca": "becky becca", "susan": "sue susie", "deborah": "deb debbie", "victoria": "vicky tori",
    "charles": "charlie chuck", "timothy": "tim", "gregory": "greg", "jacqueline": "jackie", "francis": "frank",
    "frances": "fran", "abigail": "abby", "zachary": "zach zack", "nathaniel": "nate nat", "jessica": "jess jessie",
}.items():
    for n in names.split():
        NICK.setdefault(n, canon)
TITLES = {"mr", "mrs", "ms", "miss", "mx", "dr", "prof", "sir", "dame", "rev", "jr", "sr", "ii", "iii", "iv", "phd", "md", "esq"}


def fold_text(s):
    s = unicodedata.normalize("NFKD", str(s or ""))
    return "".join(ch for ch in s if not unicodedata.combining(ch)).lower()


def display_name(c):
    parts = [c["given"], c["middle"], c["family"]]
    n = " ".join(p for p in parts if p.strip())
    if n.strip():
        return n.strip()
    fn = c["fn"].strip()
    if "," in fn and fn.count(",") == 1:  # 'Smith, John'
        last, first = [x.strip() for x in fn.split(",")]
        return f"{first} {last}".strip()
    return fn


def name_tokens(c, canon=True):
    toks = [t for t in re.split(r"[^a-z0-9]+", fold_text(display_name(c))) if t and t not in TITLES]
    return [NICK.get(t, t) for t in toks] if canon else toks


def names_compatible(a, b):
    """True when two contacts' names could be the same person (one blank, one contained in the other,
    nickname or initial of the same first name with the same surname, or a near-identical spelling)."""
    ta, tb = name_tokens(a), name_tokens(b)
    if not ta or not tb:
        return True
    sa, sb = set(ta), set(tb)
    if sa <= sb or sb <= sa:
        return True
    sim = lambda x, y: difflib.SequenceMatcher(None, x, y).ratio()
    (fa, la), (fb, lb) = (ta[0], ta[-1]), (tb[0], tb[-1])
    if la == lb:  # same surname: initial, or a near-identical first name (Jonathan / Jonathon, not Jordan / Morgan)
        short, long_ = sorted((fa, fb), key=len)
        return ((fa[0] == fb[0] and len(short) == 1) or (len(short) >= 3 and long_.startswith(short))  # J / Dani(ela)
                or (fa[0] == fb[0] and sim(fa, fb) >= 0.8))
    return fa == fb and len(la) > 3 and sim(la, lb) >= 0.8  # same first name, surname misspelt (Smith / Smyth)


def same_full_name(a, b):
    ta, tb = name_tokens(a), name_tokens(b)
    return len(ta) >= 2 and sorted(ta) == sorted(tb)


# ---------- vCard reading ----------
def _unescape(s):
    return re.sub(r"\\(.)", lambda m: "\n" if m.group(1) in "nN" else m.group(1), s)


def _split(s, sep=";"):
    out, cur, i = [], "", 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            cur += s[i:i + 2]
            i += 2
            continue
        if s[i] == sep:
            out.append(cur)
            cur = ""
        else:
            cur += s[i]
        i += 1
    out.append(cur)
    return [_unescape(x) for x in out]


def _logical_lines(text):
    lines, raw = [], text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    i = 0
    while i < len(raw):
        ln = raw[i]
        if ln[:1] in (" ", "\t") and lines:
            lines[-1] += ln[1:]
        elif ln.strip():
            lines.append(ln)
        while (lines and lines[-1].endswith("=") and i + 1 < len(raw)
               and "QUOTED-PRINTABLE" in lines[-1].split(":", 1)[0].upper()):  # quoted-printable soft line break
            i += 1
            lines[-1] = lines[-1][:-1] + raw[i].lstrip()
        i += 1
    return lines


APPLE = {"_$!<mobile>!$_": "cell", "_$!<home>!$_": "home", "_$!<work>!$_": "work", "_$!<main>!$_": "main",
         "_$!<other>!$_": "other", "_$!<homepage>!$_": "home", "_$!<homefax>!$_": "home,fax", "_$!<workfax>!$_": "work,fax"}
SKIP_TYPES = {"internet", "pref", "voice", "x400", "uri", "text"}


def _parse_line(line):
    head, _, value = line.partition(":")
    group = ""
    parts = head.split(";")
    name = parts[0]
    if "." in name:
        group, name = name.split(".", 1)
    params, types = {}, []
    for p in parts[1:]:
        k, eq, v = p.partition("=")
        if not eq:
            types.append(k.lower())
            if k.upper() in ("QUOTED-PRINTABLE", "BASE64", "B"):
                params["ENCODING"] = k.upper()
            continue
        k = k.upper()
        v = v.strip('"')
        if k == "TYPE":
            types += [t.lower() for t in v.split(",")]
        else:
            params[k] = v
    if params.get("ENCODING", "").upper() == "QUOTED-PRINTABLE":
        value = quopri.decodestring(value.encode("latin-1", "replace")).decode(params.get("CHARSET", "utf-8"), "replace")
        value = value.replace("\r\n", "\n")  # =0D=0A line breaks in 2.1 notes
    t = ",".join(x for x in types if x not in SKIP_TYPES and x not in ("quoted-printable", "base64", "b") and not x.startswith("charset"))
    return group.lower(), name.upper(), params, t, value


def read_vcf(text, src):
    out, cur, labels, n = [], None, {}, 0
    for line in _logical_lines(text):
        group, name, params, t, value = _parse_line(line)
        if name == "BEGIN" and value.strip().upper() == "VCARD":
            n += 1
            cur, labels = new_contact(f"{src}#{n}", src), {}
            pending = []
            continue
        if cur is None:
            continue
        if name == "END":
            for kind, idx, g in pending:  # Apple custom labels belong to the property in the same group
                if g in labels:
                    cur[kind][idx][0] = APPLE.get(labels[g].lower(), labels[g].lower()) or cur[kind][idx][0]
            out.append(cur)
            cur = None
            continue
        if name == "X-ABLABEL":
            labels[group] = value
        elif name == "FN":
            cur["fn"] = _unescape(value)
        elif name == "N":
            p = _split(value) + [""] * 5
            cur["family"], cur["given"], cur["middle"], cur["prefix"], cur["suffix"] = [x.strip() for x in p[:5]]
        elif name in ("NICKNAME", "TITLE", "NOTE"):
            cur[{"NICKNAME": "nickname", "TITLE": "title", "NOTE": "note"}[name]] = _unescape(value).strip()
        elif name == "ORG":
            p = _split(value)
            cur["org"], cur["dept"] = p[0].strip(), "; ".join(x.strip() for x in p[1:] if x.strip())
        elif name in ("EMAIL", "TEL", "URL"):
            kind = {"EMAIL": "emails", "TEL": "phones", "URL": "urls"}[name]
            v = _unescape(value).strip()
            v = re.sub(r"^tel:", "", v, flags=re.I) if name == "TEL" else v
            if v:
                cur[kind].append([t, v])
                if group:
                    pending.append((kind, len(cur[kind]) - 1, group))
        elif name == "ADR":
            p = [x.strip() for x in _split(value)] + [""] * 7
            a = dict(zip(ADR_KEYS, p[:7]), type=t)
            if any(a[k] for k in ADR_KEYS):
                cur["adrs"].append(a)
                if group:
                    pending.append(("adrs", len(cur["adrs"]) - 1, group))
        elif name == "BDAY":
            cur["bday"] = value.strip()
        elif name in ("ANNIVERSARY", "X-ANNIVERSARY", "X-MS-ANNIVERSARY"):
            cur["anniv"] = value.strip()
        elif name == "CATEGORIES":
            cur["cats"] += [x.strip() for x in _split(value, ",") if x.strip()]
        elif name == "PHOTO":
            cur["photo"] = [params, t, value.replace(" ", "")]
        elif name in ("VERSION", "PRODID", "REV", "UID", "KIND", "SOURCE", "X-ABUID", "CLIENTPIDMAP"):
            continue
        else:
            clean = ";".join([name] + [f"{k}={v}" for k, v in params.items() if k not in ("ENCODING", "CHARSET")]
                             + ([f"TYPE={t}"] if t else []))
            cur["extra"].append(f"{clean}:{value}")
    for c in out:
        for kind in ("emails", "phones", "urls"):
            for item in c[kind]:
                if item[0].startswith("_$!<"):
                    item[0] = APPLE.get(item[0].lower(), "other")
    return out


# ---------- vCard writing (3.0: the version Google, Apple, Outlook and Android all import) ----------
def esc(s):
    return str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r\n", "\n").replace("\n", "\\n")


def fold(line):
    b = line.encode("utf-8")
    if len(b) <= 75:
        return line
    parts, cur, limit = [], b"", 75
    for ch in line:
        e = ch.encode("utf-8")
        if len(cur) + len(e) > limit:
            parts.append(cur)
            cur, limit = b"", 74
        cur += e
    parts.append(cur)
    return "\r\n ".join(p.decode("utf-8") for p in parts)


def _type(t, extra=""):
    ts = [x.upper() for x in ([extra] if extra else []) + [x for x in t.split(",") if x]]
    return (";TYPE=" + ",".join(dict.fromkeys(ts))) if ts else ""


def fallback_name(c):
    return display_name(c) or c["org"] or (c["emails"][0][1] if c["emails"] else "") or (c["phones"][0][1] if c["phones"] else "") or "(no name)"


def write_vcard(c):
    L = ["BEGIN:VCARD", "VERSION:3.0", "PRODID:-//merge-duplicate-contacts//EN",
         "N:" + ";".join(esc(c[k]) for k in ("family", "given", "middle", "prefix", "suffix")),
         "FN:" + esc(c["fn"] or fallback_name(c))]
    if c["nickname"]:
        L.append("NICKNAME:" + esc(c["nickname"]))
    if c["org"] or c["dept"]:
        L.append("ORG:" + esc(c["org"]) + (";" + esc(c["dept"]) if c["dept"] else ""))
    if c["title"]:
        L.append("TITLE:" + esc(c["title"]))
    L += [f"EMAIL{_type(t, 'INTERNET')}:{v}" for t, v in c["emails"]]
    L += [f"TEL{_type(t)}:{v}" for t, v in c["phones"]]
    for a in c["adrs"]:
        L.append(f"ADR{_type(a.get('type', ''))}:" + ";".join(esc(a.get(k, "")) for k in ADR_KEYS))
    L += [f"URL{_type(t)}:{v}" for t, v in c["urls"]]
    if c["bday"]:
        L.append("BDAY:" + c["bday"])
    if c["anniv"]:
        L.append("X-ANNIVERSARY:" + c["anniv"])
    if c["note"]:
        L.append("NOTE:" + esc(c["note"]))
    if c["cats"]:
        L.append("CATEGORIES:" + ",".join(esc(x) for x in c["cats"]))
    if c["photo"]:
        params, t, v = c["photo"]
        m = re.match(r"data:image/(\w+);base64,(.*)", v, re.S)
        if m:
            L.append(f"PHOTO;ENCODING=b;TYPE={m.group(1).upper()}:{m.group(2)}")
        elif v.lower().startswith(("http:", "https:")):
            L.append(f"PHOTO;VALUE=uri:{v}")
        else:
            kind = params.get("TYPE") or (t.split(",")[0] if t else "JPEG")
            L.append(f"PHOTO;ENCODING=b;TYPE={kind.upper()}:{v}")
    L += c["extra"]
    L += ["UID:" + c.get("uid", str(uuid.uuid4())), "END:VCARD"]
    return "\r\n".join(fold(x) for x in L) + "\r\n"
