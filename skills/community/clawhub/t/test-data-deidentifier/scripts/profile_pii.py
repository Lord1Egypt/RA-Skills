#!/usr/bin/env python3
"""Profile related CSV tables for personal data and join keys, and write a de-identification plan to review.

    python profile_pii.py customers.csv accounts.csv tickets.csv [--out plan.json] [--sample 2000]

For each column it reports a detected type, the evidence, and a suggested action; it also finds columns that
share values across tables (join keys) and groups them into "domains" so they are pseudonymised the same way.
Review plan.json (change any "type", "action" or "quasi" value), then run deidentify.py. Standard library only.

Types: email, phone, us_ssn, uk_nino, card_number, iban, uk_sort_code, account_number, ip_address, date_of_birth,
date, first_name, last_name, full_name, street_address, postcode, city, gender, free_text, identifier,
national_id (a mix of SSNs and NI numbers), vehicle_id (number plates, VINs), sensitive (likely special-category: health,
ethnicity, religion…), occupation, other.
"""
import argparse, csv, io, json, os, re, sys, unicodedata
from collections import Counter

FIRST = set("""james john robert michael william david richard joseph thomas charles christopher daniel matthew anthony mark donald
steven paul andrew joshua kenneth kevin brian george timothy ronald jason edward jeffrey ryan jacob gary nicholas eric jonathan
stephen larry justin scott brandon benjamin samuel gregory alexander patrick frank raymond jack dennis jerry tyler aaron jose adam
nathan henry zachary douglas peter kyle noah ethan jeremy walter christian keith roger terry austin sean gerald carl harold dylan
arthur lawrence jordan jesse bryan billy bruce gabriel joe logan alan juan albert willie elijah wayne randy vincent mason roy ralph
bobby russell bradley philip eugene mary patricia jennifer linda elizabeth barbara susan jessica sarah karen lisa nancy betty
sandra margaret ashley kimberly emily donna michelle carol amanda melissa deborah stephanie dorothy rebecca sharon laura cynthia
amy kathleen angela shirley brenda emma anna pamela nicole samantha katherine christine helen debra rachel carolyn janet maria
catherine heather diane olivia julie joyce victoria ruth virginia lauren kelly christina joan evelyn judith andrea hannah megan
cheryl jacqueline martha madison teresa gloria sara janice ann kathryn abigail sophia frances jean alice judy isabella julia grace
amber denise danielle marilyn beverly charlotte natalie theresa diana brittany doris kayla alexis lori marie priya raj wei li
mohammed fatima aisha omar yusuf ahmed ali hassan chen ming jin sofia lucia carlos luis ana jorge miguel diego elena ivan olga
oliver harry george amelia isla ava mia freya poppy liam lucy chloe ella sienna ruby""".split())
LAST = set("""smith johnson williams brown jones garcia miller davis rodriguez martinez hernandez lopez gonzalez wilson anderson thomas
taylor moore jackson martin lee perez thompson white harris sanchez clark ramirez lewis robinson walker young allen king wright scott
torres nguyen hill flores green adams nelson baker hall rivera campbell mitchell carter roberts gomez phillips evans turner diaz
parker cruz edwards collins reyes stewart morris morales murphy cook rogers gutierrez ortiz morgan cooper peterson bailey reed kelly
howard ramos kim cox ward richardson watson brooks chavez wood james bennett gray mendoza ruiz hughes price alvarez castillo sanders
patel myers long ross foster jimenez powell jenkins perry russell sullivan bell coleman butler henderson barnes gonzales fisher
vasquez simmons romero jordan patterson alexander hamilton graham reynolds griffin wallace moreno west cole hayes bryant herrera
gibson ellis tran medina aguilar stevens murray ford castro marshall owens harrison fernandez mcdonald woods washington kennedy
wells vargas henry chen freeman webb tucker guzman burns crawford olson simpson porter hunter gordon mendez silva shaw snyder mason
dixon munoz hunt hicks holmes palmer wagner black robertson boyd rose stone salazar fox warren mills meyer rice schmidt garza daniels
ferguson nichols stephens soto weaver ryan gardner payne grant dunn kelley spencer hawkins arnold pierce hansen peters santos hart
bradley knight elliott cunningham duncan armstrong hudson carroll lane riley andrews alvarado ray delgado berry perkins hoffman
singh khan ali ahmed shah wang li zhang liu yang huang zhao wu zhou xu sun ma zhu hu guo lin he gao luo okafor adeyemi""".split())
RX = {
    "email": re.compile(r"\b[\w.+'-]+@[\w-]+(?:\.[\w-]+)+\b"),
    "us_ssn": re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b"),
    "uk_nino": re.compile(r"\b(?!BG|GB|NK|KN|TN|NT|ZZ)[A-CEGHJ-PR-TW-Z][A-CEGHJ-NPR-TW-Z] ?\d{2} ?\d{2} ?\d{2} ?[A-D]\b", re.I),
    "card_number": re.compile(r"\b(?:\d[ -]?){12,18}\d\b"),
    "iban": re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?\b"),
    "phone": re.compile(r"(?:(?<!\w)(?<!\d\.)(?:\+?\d{1,3}[ .-]?)?(?:\(\d{2,5}\)[ .-]?)?\d{2,5}[ .-]?\d{3,6}(?:[ .-]?\d{3,4})?(?!\w|\.\d)|(?<![\w.])(?:\+\d{1,3}[ .]?(?:\(0\)[ .]?)?|0)\d{1,4}(?:[ .]\d{2,4}){2,5}(?![\w.]|\.\d))"),
    "ip_address": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    "uk_sort_code": re.compile(r"^\d{2}-\d{2}-\d{2}$"),
    "bank_details": re.compile(r"^\d{2}-\d{2}-\d{2}[ /]+\d{8}$"),
    "vehicle_id": re.compile(r"^(?:[A-Z]{2}\d{2} ?[A-Z]{3}|[A-HJ-NPR-Z0-9]{17})$"),
    "postcode": re.compile(r"^(?:[A-Z]{1,2}\d[A-Z\d]? ?\d[A-Z]{2}|\d{5}(?:-\d{4})?)$", re.I),
    "street_address": re.compile(r"\b\d{1,5}[A-Za-z]? [A-Za-z0-9 .'-]{2,40} (?:st|street|rd|road|ave|avenue|ln|lane|dr|drive|ct|court|blvd|way|pl|place|close|crescent|terrace|gardens|sq|square)\b\.?", re.I),
    "date": re.compile(r"^(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4})(?:[ T]\d{1,2}:\d{2}(?::\d{2})?)?$"),
}
NAMEHINT = [
    ("email", r"e-?mail|courriel|correo"), ("phone", r"phone|mobile|\btel\b|cell|contact_?no|telefon|telefono|handy|movil|portable|cellulare|mobiel"), ("us_ssn", r"\bssn\b|social_?sec|\btin\b"), ("national_id", r"steuer_?id|steuernummer|sozialvers|\bnir\b|securite_?sociale|\bdni\b|\bnif\b|\bnie\b|codice_?fiscale|\bbsn\b|national_?id|passport|reisepass|pasaporte"),
    ("uk_nino", r"\bnin?o?\b|ni_?(?:no|num)|national_?ins"), ("card_number", r"card_?(?:no|num|number)?\b|\bpan\b|cc_?num"),
    ("iban", r"iban"), ("uk_sort_code", r"sort_?code"), ("account_number", r"acc(?:oun)?t_?(?:no|num|number)\b|\bacct\b"),
    ("ip_address", r"\bip\b|ip_?addr"), ("date_of_birth", r"\bdob\b|birth|born|geburt|naissance|nacimiento|nascita|geboorte"), ("first_name", r"first_?n(?:a)?me|name_first|given|forename|fname|vorname|prenom|voornaam|^nombre$|^nome$"),
    ("last_name", r"last_?n(?:a)?me|name_last|surname|family_?name|lname|nachname|familienname|^nom$|nom_de_famille|apellidos?|cognome|achternaam"), ("full_name", r"(?:^|_)(?:full_?)?n(?:a)?me$|holder|claimant|customer_?n(?:a)?me|cardholder|beneficiary|insured|party|driver|payee|employee_?n|patient_?n|member_?n(?:a)?me|nombre_completo|nom_complet|nome_completo|kunde|titulaire|display_?name"),
    ("vehicle_id", r"\bvrm\b|\bvin\b|reg(?:istration)?_?(?:no|num|mark)?$|number_?plate|\bplate\b"),
    ("street_address", r"addr|street|line_?1|line_?2|adresse|anschrift|strasse|direccion|indirizzo|\brue\b|calle"), ("postcode", r"post_?code|zip|postal|\bplz\b|postleitzahl|code_?postal|\bcap\b|\bcp\b"), ("city", r"\bcity\b|town|\bort\b|wohnort|stadt|ville|ciudad|citta|localidad"),
    ("gender", r"gender|\bsex\b|geschlecht|sexe|sexo|genere"),
    ("sensitive", r"smok|health|medical|diagnos|injur|illness|disab|condition|religio|ethnic|\brace\b|union|criminal|convict|sexual|biometric"),
    ("occupation", r"occupation|\bjob\b|job_?title|profession|employer"), ("free_text", r"note|comment|memo|description|message|remark|narrative|text|summary|body|notiz|bemerkung|kommentar|nachricht|remarque|commentaire|nota|observaciones|mensaje|opmerking"),
]
ACTIONS = {"sensitive": "redact", "occupation": "generalise_rare", "vehicle_id": "fake_digits", "national_id": "fake_id_auto", "email": "fake_email", "phone": "fake_phone", "us_ssn": "fake_ssn", "uk_nino": "fake_nino", "card_number": "fake_card",
           "iban": "fake_iban", "uk_sort_code": "fake_digits", "account_number": "fake_digits", "ip_address": "fake_ip",
           "date_of_birth": "shift_date", "date": "keep", "first_name": "fake_first_name", "last_name": "fake_last_name",
           "full_name": "fake_full_name", "street_address": "fake_address", "postcode": "generalise_postcode", "city": "keep",
           "gender": "keep", "free_text": "scrub_text", "identifier": "pseudonymise", "other": "keep"}
NULLISH = {"null", "none", "n/a", "na", "nan", "nil", "-", "--", "#n/a", "(null)", "undefined"}
fold = lambda x: "".join(c for c in unicodedata.normalize("NFKD", str(x)) if not unicodedata.combining(c)).lower().replace("ß", "ss")
QUASI = {"date_of_birth", "postcode", "gender", "city", "occupation"}



def sniff(path):
    """Encoding, BOM, delimiter, quoting and line ending of a delimited text file, so output can match it."""
    raw = open(path, "rb").read()
    encs = ["utf-16"] if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig", "cp1252", "latin-1"]
    for enc in encs:
        try:
            text = raw.decode(enc); break
        except UnicodeDecodeError:
            pass
    lines = text.splitlines()[:50]
    best = (0, ",")
    for d in (",", ";", "\t", "|"):
        counts = [len(r) for r in csv.reader(lines, delimiter=d)]
        if counts and counts[0] > 1:
            score = counts[0] * sum(c == counts[0] for c in counts) / len(counts)
            best = max(best, (score, d))
    d = best[1]; head = lines[0] if lines else ""
    fmt = {"encoding": "utf-8" if enc == "utf-8-sig" else enc, "bom": raw[:3] == b"\xef\xbb\xbf", "delimiter": d,
           "newline": "\r\n" if "\r\n" in text[:5000] else "\n", "quote_all": bool(head) and all(x.startswith('"') for x in head.split(d))}
    rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=d))
    return rows, fmt


def luhn(d):
    s, alt = 0, False
    for ch in reversed(d):
        n = int(ch)
        if alt:
            n = n * 2 - 9 if n > 4 else n * 2
        s += n; alt = not alt
    return s % 10 == 0


def iban_ok(v):
    v = v.replace(" ", "").upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", v):
        return False
    n = "".join(str(int(c, 36)) for c in v[4:] + v[:4])
    return int(n) % 97 == 1


def value_type(v):
    v = v.strip()
    if not v:
        return None
    if RX["email"].fullmatch(v):
        return "email"
    if RX["us_ssn"].fullmatch(v):
        return "us_ssn"
    if RX["uk_nino"].fullmatch(v):
        return "uk_nino"
    if iban_ok(v):
        return "iban"
    digits = re.sub(r"[ -]", "", v)
    if RX["card_number"].fullmatch(v) and 13 <= len(digits) <= 19 and luhn(digits):
        return "card_number"
    if RX["bank_details"].match(v):
        return "account_number"
    if RX["uk_sort_code"].match(v):
        return "uk_sort_code"
    if RX["vehicle_id"].match(v):
        return "vehicle_id"
    if RX["ip_address"].fullmatch(v) and all(int(x) < 256 for x in v.split(".")):
        return "ip_address"
    if RX["date"].match(v):
        return "date"
    if RX["phone"].fullmatch(v) and 9 <= len(re.sub(r"\D", "", v)) <= 15 and re.search(r"[ ()+.-]", v):
        return "phone"
    if RX["postcode"].match(v):
        return "postcode"
    if RX["street_address"].search(v) and len(v) < 120:
        return "street_address"
    w = re.findall(r"[A-Za-z'-]+", v)
    if 1 <= len(w) <= 4 and all(x[:1].isupper() for x in w) and len(v) < 60:
        lw = [x.lower() for x in w]
        if len(lw) >= 2 and lw[0] in FIRST and (lw[-1] in LAST or len(lw[-1]) > 1):
            return "full_name"
        if len(lw) == 1 and lw[0] in FIRST:
            return "first_name"
        if len(lw) == 1 and lw[0] in LAST:
            return "last_name"
    return None


def embedded(v):
    """PII patterns inside longer text."""
    out = set()
    for t in ("email", "us_ssn", "uk_nino"):
        if RX[t].search(v):
            out.add(t)
    for m in RX["card_number"].finditer(v):
        if luhn(re.sub(r"\D", "", m.group(0))):
            out.add("card_number")
    for m in RX["phone"].finditer(v):
        if 9 <= len(re.sub(r"\D", "", m.group(0))) <= 15 and re.search(r"[ ()+.-]", m.group(0)):
            out.add("phone")
    if RX["street_address"].search(v):
        out.add("street_address")
    words = re.findall(r"\b[A-Z][a-z]+\b", v)
    if any(w.lower() in FIRST for w in words) and any(w.lower() in LAST for w in words):
        out.add("name")
    return out


def read(path, sample):
    rows, fmt = sniff(path)
    return rows[0], rows[1:sample + 1], fmt


def profile(paths, sample=2000):
    tables, values = {}, {}
    for p in paths:
        t = os.path.splitext(os.path.basename(p))[0]
        head, rows, fmt = read(p, sample)
        cols = []
        for i, c in enumerate(head):
            vals = [r[i].strip() for r in rows if i < len(r) and r[i].strip() and r[i].strip().lower() not in NULLISH]
            n = len(vals) or 1
            vt = Counter(value_type(v) for v in vals[:500])
            top, cnt = (vt.most_common(1)[0] if vt else (None, 0))
            share = cnt / min(n, 500)
            hn = re.sub(r"[\s.\-/]+", "_", fold(c)).strip("_")  # "Full Name", "profile.name.first" -> full_name, profile_name_first
            hint = next((ty for ty, rx in NAMEHINT if re.search(rx, hn) or re.search(rx, hn.replace("_", " "))), None)
            avg = sum(map(len, vals)) / n if vals else 0
            emb = Counter(x for v in vals[:500] if len(v) > 25 for x in embedded(v))
            uniq = len(set(vals)) / n if vals else 0
            evidence = []
            typ = None
            ids = vt.get("us_ssn", 0) + vt.get("uk_nino", 0)
            if vt.get("us_ssn") and vt.get("uk_nino") and ids / min(n, 500) >= 0.6:
                top, share = "national_id", ids / min(n, 500)
            if top and top not in ("date",) and share >= 0.6:
                typ = top; evidence.append(f"{share:.0%} of sampled values look like {top}")
            if hint and (typ is None or (typ == "date" and hint == "date_of_birth") or (typ in ("first_name", "last_name", "full_name") and hint in ("first_name", "last_name", "full_name"))):
                if True:  # short free text can still hold names
                    typ = hint if typ is None or typ != hint else typ; evidence.append(f"column name suggests {hint}")
            if typ == "postcode" and hint != "postcode" and all(v.isdigit() for v in vals[:500]):
                typ = None; evidence = ["5-digit numbers: ZIP codes only if the column name says so"]  # amounts, counts
            if top == "date" and share >= 0.6 and typ is None:
                typ = "date"; evidence.append("date values")
            if (typ in (None, "free_text")) and avg >= 25 and emb:
                typ = "free_text"; evidence.append("text containing " + ", ".join(f"{k} ({v})" for k, v in emb.most_common()))
            if typ is None and uniq > 0.9 and n > 5 and re.search(r"(?:^|_)(?:id|ref|key|no|num|number|code)$|id$", c.lower()):
                typ = "identifier"; evidence.append(f"{uniq:.0%} unique values; name looks like an id")
            typ = typ or "other"
            cols.append({"column": c, "type": typ, "action": ACTIONS[typ], "quasi": typ in QUASI, "evidence": evidence,
                         "non_empty": len(vals), "unique_share": round(uniq, 3), "examples_masked": [mask(v) for v in vals[:2]]})
            values[(t, c)] = set(vals)
        tables[t] = {"file": os.path.basename(p), "rows_sampled": len(rows), "format": fmt, "columns": cols}
    # join keys: columns sharing many values across tables
    joins, keys = [], list(values)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if a[0] == b[0] or not values[a] or not values[b]:
                continue
            inter = values[a] & values[b]
            small = min(len(values[a]), len(values[b]))
            sample = list(inter)[:50]
            if any(all(rx(v) for v in sample) for rx in (lambda v: re.fullmatch(r"-?\d{1,6}(?:\.\d+)?", v), lambda v: RX["date"].match(v))):
                continue  # small numbers and dates overlap by chance; they aren't keys
            if small >= 5 and len(inter) / small >= 0.5:
                joins.append({"left": f"{a[0]}.{a[1]}", "right": f"{b[0]}.{b[1]}", "overlap": round(len(inter) / small, 3)})
    # domains: connected components of join columns
    parent = {}
    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for j in joins:
        parent[find(j["left"])] = find(j["right"])
    for t, info in tables.items():
        for c in info["columns"]:
            k = f"{t}.{c['column']}"
            c["domain"] = find(k) if k in parent else k  # joined columns share one domain, so they map the same way
            if k in parent and c["type"] in ("other", "identifier"):
                c["type"], c["action"] = "identifier", "pseudonymise"
                c["evidence"].append("join key shared with another table")
    return {"tables": tables, "joins": joins}


def mask(v):
    return re.sub(r"[A-Za-z]", "x", re.sub(r"\d", "9", v))[:40]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tables", nargs="+"); ap.add_argument("--out", default="plan.json"); ap.add_argument("--sample", type=int, default=2000)
    a = ap.parse_args()
    plan = profile(a.tables, a.sample)
    plan["sources"] = [os.path.abspath(p) for p in a.tables]
    json.dump(plan, open(a.out, "w", encoding="utf-8"), indent=1)
    for t, info in plan["tables"].items():
        f = info["format"]
        print(f"## {t} ({info['rows_sampled']} rows sampled; {f['encoding']}{' BOM' if f['bom'] else ''}, delimiter {f['delimiter']!r})")
        for c in info["columns"]:
            if c["type"] != "other" or c["evidence"]:
                print(f"  {c['column']:<24} {c['type']:<15} -> {c['action']:<20} {'quasi ' if c['quasi'] else ''}domain={c['domain']}  ({'; '.join(c['evidence'])})")
            else:
                print(f"  {c['column']:<24} other           -> keep")
    for j in plan["joins"]:
        print(f"join: {j['left']} = {j['right']} ({j['overlap']:.0%} overlap)")
    print(f"Written {a.out}: review every column's type, action and quasi flag before running deidentify.py")


if __name__ == "__main__":
    main()
