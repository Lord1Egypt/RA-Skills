"""Split unstructured postal addresses into ISO 20022 PostalAddress fields, country by country.

parse_address(lines, country_hint=None) -> {"fields": {StrtNm, BldgNb, BldgNm, Flr, PstBx, Room, PstCd, TwnNm,
CtrySubDvsn, Ctry}, "left": [unparsed text], "confidence": "high"|"medium"|"low", "notes": [...]}
Standard library only. Rules cover the countries with entries in POSTCODE and NUMBER_FIRST
(and the region rules in address_regions); others get a generic pass (medium at best)."""
import re
import unicodedata

from address_regions import hong_kong, refine_town

COUNTRY_NAMES = {
    "UNITED KINGDOM": "GB", "UK": "GB", "GREAT BRITAIN": "GB", "ENGLAND": "GB", "SCOTLAND": "GB", "WALES": "GB",
    "NORTHERN IRELAND": "GB", "UNITED STATES": "US", "UNITED STATES OF AMERICA": "US", "USA": "US", "U.S.A.": "US",
    "GERMANY": "DE", "DEUTSCHLAND": "DE", "FRANCE": "FR", "SPAIN": "ES", "ESPANA": "ES", "ITALY": "IT", "ITALIA": "IT",
    "NETHERLANDS": "NL", "THE NETHERLANDS": "NL", "NEDERLAND": "NL", "HOLLAND": "NL", "BELGIUM": "BE", "BELGIQUE": "BE",
    "BELGIE": "BE", "SWITZERLAND": "CH", "SCHWEIZ": "CH", "SUISSE": "CH", "SVIZZERA": "CH", "AUSTRIA": "AT",
    "OSTERREICH": "AT", "IRELAND": "IE", "EIRE": "IE", "CANADA": "CA", "AUSTRALIA": "AU", "NEW ZEALAND": "NZ",
    "JAPAN": "JP", "SINGAPORE": "SG", "HONG KONG": "HK", "CHINA": "CN", "INDIA": "IN", "UNITED ARAB EMIRATES": "AE",
    "UAE": "AE", "POLAND": "PL", "POLSKA": "PL", "PORTUGAL": "PT", "SWEDEN": "SE", "SVERIGE": "SE", "NORWAY": "NO",
    "NORGE": "NO", "DENMARK": "DK", "DANMARK": "DK", "FINLAND": "FI", "SUOMI": "FI", "LUXEMBOURG": "LU", "MEXICO": "MX",
    "BRAZIL": "BR", "BRASIL": "BR", "SOUTH AFRICA": "ZA", "CZECH REPUBLIC": "CZ", "CZECHIA": "CZ", "GREECE": "GR",
    "TURKEY": "TR", "TURKIYE": "TR", "ISRAEL": "IL", "SOUTH KOREA": "KR", "KOREA": "KR"}
ISO2 = set(COUNTRY_NAMES.values()) | {"AR", "CL", "CO", "PE", "RO", "HU", "BG", "HR", "SI", "SK", "LT", "LV", "EE", "IS", "MT", "CY",
                                       "SA", "QA", "KW", "BH", "OM", "EG", "MA", "NG", "KE", "TH", "MY", "ID", "PH", "VN", "TW"}
US_STATES = set("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK "
                "OR PA RI SC SD TN TX UT VT VA WA WV WI WY PR".split())
CA_PROV = set("AB BC MB NB NL NS NT NU ON PE QC SK YT".split())
AU_STATES = set("NSW VIC QLD WA SA TAS ACT NT".split())
NUMBER_FIRST = {"US", "GB", "CA", "AU", "NZ", "IE", "FR", "LU", "SG", "HK", "IN", "ZA", "JP", "IL", "AE", "CN"}
EAST_ASIA = {"JP", "CN", "HK", "TW", "KR", "MO"}  # '12F' is a floor; locality lines are split at commas
# postcode regex and whether the town comes after (True) or before (False) the postcode on its line
POSTCODE = {
    "GB": (r"[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}", False), "IE": (r"(?:[AC-FHKNPRTV-Y]\d{2}|D6W)\s?[0-9AC-FHKNPRTV-Y]{4}", False),
    "DE": (r"\d{5}", True), "FR": (r"\d{5}", True), "ES": (r"\d{5}", True), "IT": (r"\d{5}", True), "FI": (r"\d{5}", True),
    "AT": (r"\d{4}", True), "CH": (r"\d{4}", True), "BE": (r"\d{4}", True), "DK": (r"\d{4}", True), "NO": (r"\d{4}", True),
    "LU": (r"(?:L-)?\d{4}", True), "NL": (r"\d{4}\s?[A-Z]{2}", True), "SE": (r"\d{3}\s?\d{2}", True), "PL": (r"\d{2}-\d{3}", True),
    "PT": (r"\d{4}-\d{3}", True), "CZ": (r"\d{3}\s?\d{2}", True), "GR": (r"\d{3}\s?\d{2}", True), "MX": (r"\d{5}", True),
    "BR": (r"\d{5}-?\d{3}", False), "SG": (r"\d{6}", False), "IN": (r"\d{6}", False), "JP": (r"〒?\d{3}-\d{4}", True),
    "ZA": (r"\d{4}", False), "NZ": (r"\d{4}", False), "AU": (r"\d{4}", False), "CA": (r"[A-Z]\d[A-Z]\s?\d[A-Z]\d", False),
    "US": (r"\d{5}(?:-\d{4})?", False), "TR": (r"\d{5}", True), "IL": (r"\d{7}", False), "CN": (r"\d{6}", False)}
NO_POSTCODE = {"HK", "AE", "QA", "IE"}  # IE: Eircodes are common but not universal
STREET_WORDS = r"(STREET|ST|ROAD|RD|AVENUE|AVE|LANE|LN|DRIVE|DR|BOULEVARD|BLVD|WAY|PLACE|PL|SQUARE|SQ|COURT|CT|CRESCENT|CLOSE|TERRACE|" \
               r"HIGHWAY|HWY|PARKWAY|PKWY|GARDENS|GROVE|HILL|ROW|WALK|PARADE|QUAY|WHARF|STRASSE|STR|GASSE|WEG|PLATZ|ALLEE|RING|" \
               r"DAMM|UFER|RUE|AVENUE|BOULEVARD|CHEMIN|ALLEE|QUAI|PLACE|CALLE|AVENIDA|PASEO|PLAZA|VIA|VIALE|PIAZZA|CORSO|" \
               r"LARGO|STRAAT|LAAN|PLEIN|GRACHT|KADE|DIJK|ULICA|UL|RUA|GATAN|GATA|VEJ|VEIEN|KATU|TIE)"
UNIT = re.compile(r"^(?:FLAT|APT|APARTMENT|UNIT|SUITE|STE|ROOM|RM|OFFICE)\.?\s*([\w/-]+)$|^#\s*(\w+)$")
UNIT_AT_END = re.compile(r"^(.*?[A-Za-z].*?)[,\s]+(?:SUITE|STE|APT|APARTMENT|UNIT|RM|ROOM|FLAT|#)\.?\s*#?\s*([A-Z]?\d[\w/-]*|[A-Z])$", re.I)
FLOOR = re.compile(r"^(?:(\d+)(?:ST|ND|RD|TH)?\s+(?:FLOOR|FL)|(?:FLOOR|LEVEL|FL)\.?\s+(\w+)|(\w+)\.?\s*(?:ETAGE|STOCK|OG|PISO|PIANO|VERDIEPING)|"
                   r"(?:ETAGE|PISO|PIANO)\s*(\w+)|(\d+)\s?/\s?F)$")
FLOOR_F = re.compile(r"^(\d+)\s?/?\s?F(?:L)?\.?$")  # '12F', '12/F' (East Asia)
POBOX = re.compile(r"^(?:P\.?\s?O\.?\s?BOX|POST OFFICE BOX|POSTFACH|BOITE POSTALE|CASE POSTALE|B\.?\s?P\.?|APARTADO(?: DE CORREOS)?|"
                   r"APDO\.?|CASILLA(?: DE CORREOS?)?|CASELLA POSTALE|POSTBUS|POSTBOKS|BOX)\s*(?:NO\.?\s*)?:?\s*([A-Z]?-?\d[\d /-]*[A-Z]?)$")
BUILDING = re.compile(r"\b(HOUSE|BUILDING|BLDG|TOWER|CENTRE|CENTER|COURT|PLAZA|CHAMBERS|MANSIONS|HALL|PARK|ESTATE|COMPLEX|"
                      r"GEBAUDE|HAUS|IMMEUBLE|RESIDENCE|EDIFICIO|PALAZZO|TORRE)\b")
LIMITS = {"StrtNm": 70, "BldgNb": 16, "BldgNm": 35, "Flr": 70, "PstBx": 16, "Room": 70, "PstCd": 16, "TwnNm": 35,
          "TwnLctnNm": 35, "DstrctNm": 35, "CtrySubDvsn": 35, "Ctry": 2, "AdrLine": 70}


def plain(s):
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", s.replace("ß", "SS")).strip().upper()


def clean(s):
    return re.sub(r"\s+", " ", s).strip(" ,;")


def find_country(parts, hint):
    """Country from the last part ('GERMANY', 'DE', 'Deutschland'), else the hint.
    Returns (code, parts_without_it, 'address' | 'hint' | None)."""
    if parts:
        last = plain(parts[-1]).strip(" .,")
        if last in COUNTRY_NAMES:
            return COUNTRY_NAMES[last], parts[:-1], "address"
        if last in ISO2 and len(parts) > 1:
            return last, parts[:-1], "address"
        for name, code in sorted(COUNTRY_NAMES.items(), key=lambda x: -len(x[0])):
            m = re.search(r"[,\s]" + re.escape(name) + r"$", " " + last)
            if m and len(name) > 3:
                rest = parts[-1][:len(parts[-1]) - len(name)].strip(" ,")
                return code, parts[:-1] + ([rest] if rest else []), "address"
    return (hint.upper() if hint else None), parts, ("hint" if hint else None)


def split_street(line, ctry):
    """'12 High Street' / 'Hauptstrasse 12a' / '12-14 Rue de la Paix' -> (street, number) or (None, None)."""
    s = clean(line)
    if ctry in NUMBER_FIRST or ctry is None:
        m = re.match(r"^(\d+[A-Z]?(?:\s?[-/]\s?\d+[A-Z]?)?)[,\s]+(.+)$", s, re.I)
        if m and not re.match(r"^\d", m.group(2)):
            return clean(m.group(2)), m.group(1).replace(" ", "")
    m = re.match(r"^(.+?)[,\s]+(\d+\s?[A-Z]?(?:\s?[-/]\s?\d+[A-Z]?)?)$", s, re.I)
    if m and re.search(r"[A-Za-z]", m.group(1)):
        return clean(m.group(1)), m.group(2).replace(" ", "")
    if ctry not in NUMBER_FIRST:
        m = re.match(r"^(\d+[A-Z]?)[,\s]+(.+)$", s, re.I)  # '12, Calle Mayor' style, less common
        if m:
            return clean(m.group(2)), m.group(1)
    return None, None


def postcode_line(parts, ctry):
    """Find the line with the postcode and split it into (index, postcode, town, subdivision)."""
    if ctry not in POSTCODE:
        return None
    pat, town_after = POSTCODE[ctry]
    for i in range(len(parts) - 1, -1, -1):
        p = plain(parts[i])
        if ctry == "US":
            m = re.search(r"^(.*?)[,\s]+([A-Z]{2})[,\s]+(" + pat + r")$", p)
            if m and m.group(2) in US_STATES:
                return i, m.group(3), clean(parts[i][:len(m.group(1))]), m.group(2)
        elif ctry == "CA":
            m = re.search(r"^(.*?)[,\s]+([A-Z]{2})[,\s]+(" + pat + r")$", p)
            if m and m.group(2) in CA_PROV:
                return i, m.group(3).replace(" ", " ") if " " in m.group(3) else m.group(3)[:3] + " " + m.group(3)[3:], clean(parts[i][:len(m.group(1))]), m.group(2)
        elif ctry == "AU":
            m = re.search(r"^(.*?)[,\s]+(" + "|".join(AU_STATES) + r")[,\s]+(\d{4})$", p)
            if m:
                return i, m.group(3), clean(parts[i][:len(m.group(1))]), m.group(2)
        m = re.search(r"^(" + pat + r")[,\s]+(.+)$", p) if town_after else None
        if m:
            pc = m.group(1)
            town = parts[i].strip()[len(m.group(1)):].strip(" ,")
            return i, pc.replace("〒", ""), clean(town), None
        # street and postcode on one line: 'Hauptstrasse 12a, 10115 Berlin' / '12 High Street, London EC1A 1BB'
        m = re.search(r"^(.+?),\s*(" + pat + r")[,\s]+([^\d,]+)$", p) if town_after else re.search(r"^(.+?),\s*([^\d,]+?)[,\s]+(" + pat + r")$", p)
        if m:
            orig = parts[i].strip()
            head = clean(orig[:len(m.group(1))])
            if town_after:
                pc, town = m.group(2), clean(orig[len(orig) - len(m.group(3)):])
            else:
                town, pc = clean(orig[len(m.group(1)) + 1:len(orig) - len(m.group(3))]), m.group(3)
            parts.insert(i, head)
            del parts[i + 1]
            return ("keep", i), pc, town, None
        m = re.search(r"^(.*?)[,\s]*(" + pat + r")$", p)
        if m:
            town = clean(parts[i][:len(m.group(1))]) if m.group(1) else ""
            return i, m.group(2), town, None
        m = re.fullmatch(pat, p)
        if m:
            return i, p, "", None
    return None


def _floor(u, ctry):
    m = FLOOR.match(u) or (FLOOR_F.match(u) if ctry in EAST_ASIA else None)
    return next(g for g in m.groups() if g) if m else None


def parse_address(lines, country_hint=None):
    parts = []
    for l in lines:
        parts += [clean(x) for x in re.split(r"\s*[\n;]\s*", l or "") if clean(x)]
    if len(parts) == 1 and parts[0].count(",") >= 2:  # one line with commas: split it
        parts = [clean(x) for x in parts[0].split(",") if clean(x)]
    said_hk = any("HONG KONG" in plain(p) for p in parts)
    notes, f, raw = [], {}, {}  # raw: the text a Room, Flr or PstBx came from ('Ste 3300'), for PostalAddress6 AdrLines
    ctry, parts, ctry_from = find_country(parts, country_hint)
    if ctry:
        f["Ctry"] = ctry
    else:
        notes.append("no country found (add a country column or hint)")
    if ctry in EAST_ASIA:  # 'Chiyoda-ku, Tokyo 100-6390' / 'Chaoyang District, Beijing 100020': one locality per part
        parts = [clean(x) for p in parts for x in p.split(",") if clean(x)]
    pl = postcode_line(parts, ctry)
    if pl:
        i, pc, town, sub = pl
        f["PstCd"] = pc.upper()
        if town:
            f["TwnNm"] = town
        if sub:
            f["CtrySubDvsn"] = sub
        if not (isinstance(i, tuple) and i[0] == "keep"):  # the whole line was postcode + town
            parts = parts[:i] + parts[i + 1:]
    town_line = False  # town taken from a line of its own
    if "TwnNm" not in f and parts and not (ctry == "HK" and said_hk):
        cand = parts[-1]
        if not re.search(r"\d", cand) and len(cand) <= 35:
            f["TwnNm"], parts, town_line = cand, parts[:-1], True
    parts, more = refine_town(f, parts, ctry, said_hk, plain, STREET_WORDS, BUILDING)
    notes += more
    if ctry == "HK":
        parts = hong_kong(f, parts, said_hk, plain, STREET_WORDS, BUILDING)
    if (ctry == "GB" and town_line and "PstCd" in f and len(parts) > 1 and "DstrctNm" not in f and not re.search(r"\d", parts[-1])
            and not re.search(STREET_WORDS, plain(parts[-1])) and not BUILDING.search(plain(parts[-1]))):
        f["DstrctNm"] = parts[-1]  # 'Shoreditch | London EC2A 1AA' style: keep the locality
        parts = parts[:-1]
    # split the remaining lines at commas, then rejoin a lone house number with its street ('12, Calle Mayor')
    pieces = []
    for p in parts:
        for q in [clean(x) for x in p.split(",") if clean(x)]:
            lone = pieces and re.fullmatch(r"\d+[A-Za-z]?", pieces[-1]) and not _floor(plain(pieces[-1]), ctry)
            if lone and re.search(r"[A-Za-z]{3}", q):
                pieces[-1] = pieces[-1] + " " + q if (ctry in NUMBER_FIRST or ctry is None) else q + " " + pieces[-1]
            elif re.fullmatch(r"\d+[A-Za-z]?", q) and pieces and re.search(r"[A-Za-z]{3}", pieces[-1]) and not re.search(r"\d", pieces[-1]):
                pieces[-1] = pieces[-1] + " " + q
            else:
                pieces.append(q)
    left = []
    for p in pieces:
        m = re.match(r"^#\s*(\d+[\w-]*)\s+(.+)$", p)  # Singapore '#03-01 Keppel Bay Tower'
        if m and "Room" not in f:
            f["Room"] = raw["Room"] = "#" + m.group(1)
            p = m.group(2)
        u = plain(p)
        m = POBOX.match(u)
        if m and "PstBx" not in f:
            f["PstBx"], raw["PstBx"] = m.group(1).strip(), p
            continue
        m = UNIT.match(u)
        if m and "Room" not in f:
            f["Room"], raw["Room"] = (m.group(1) or m.group(2)), p
            continue
        fl = _floor(u, ctry)
        if fl and "Flr" not in f:
            f["Flr"], raw["Flr"] = fl, p
            continue
        if "Flr" not in f:  # '12/F Two IFC', 'Marunouchi Building 12F'
            pat = r"(\d+)\s?/?\s?F" if ctry in EAST_ASIA else r"(\d+)\s?/\s?F"
            m = re.match(r"^" + pat + r"[,\s]+(.+)$", p, re.I) or re.match(r"^(.+?)[,\s]+" + pat + r"$", p, re.I)
            if m:
                fl, rest = (m.group(1), m.group(2)) if m.group(1).isdigit() else (m.group(2), m.group(1))
                f["Flr"], raw["Flr"] = fl, clean(p.replace(rest, ""))
                p, u = rest, plain(rest)
        if "StrtNm" not in f:
            # 'Flat 3, 12 High Street' on one line
            m = re.match(r"^(FLAT|APT|APARTMENT|UNIT|SUITE|STE)\.?\s*([\w/-]+)[,\s]+(.+)$", u)
            if m and "Room" not in f:
                f["Room"] = m.group(2)
                p = p[len(p) - len(m.group(3)):] if len(p) >= len(m.group(3)) else m.group(3)
                raw["Room"] = m.group(1).title() + " " + m.group(2)
            m = UNIT_AT_END.match(p)  # '350 Fifth Ave Ste 3300', '12 Main St #4'
            if m and "Room" not in f and split_street(m.group(1), ctry)[0]:
                f["Room"], raw["Room"], p = m.group(2), clean(p[len(m.group(1)):]), m.group(1)
            st, no = split_street(p, ctry)
            if st:
                f["StrtNm"], f["BldgNb"] = st, no
                m = re.fullmatch(r"([A-Z]?\d+[A-Z]?)-(\d+[A-Z]?)" if ctry == "CA" else r"([A-Z]?\d+[A-Z]?)/(\d+[A-Z]?)", no, re.I)
                if m and ctry in ("CA", "AU", "NZ") and "Room" not in f:  # unit-civic: '200-123 Main St', '2/45 Smith St'
                    f["Room"], f["BldgNb"] = m.group(1), m.group(2)
                    raw["Room"] = "Unit " + m.group(1)
                continue
            if re.search(r"\b" + STREET_WORDS + r"\b", plain(p)) and not re.search(r"\d", p):
                f["StrtNm"] = clean(p)
                continue
        if "BldgNm" not in f and BUILDING.search(plain(p)) and not re.search(r"\d", p):
            f["BldgNm"] = clean(p)
            continue
        left.append(p)
    for k, n in LIMITS.items():
        if k in f and len(f[k]) > n:
            notes.append(f"{k} is {len(f[k])} characters (limit {n}); shortened")
            f[k] = f[k][:n].rstrip()
    needs_pc = ctry in POSTCODE and ctry not in NO_POSTCODE
    if "TwnNm" in f and "Ctry" in f and not left and ("StrtNm" in f or "PstBx" in f) and ("PstCd" in f or not needs_pc):
        conf = "high"
    elif "TwnNm" in f and "Ctry" in f:
        conf = "medium"
        if needs_pc and "PstCd" not in f:
            notes.append("no postcode found")
        if left:
            notes.append("some text didn't fit a field: " + "; ".join(left))
    else:
        conf = "low"
        if "TwnNm" not in f:
            notes.append("no town found")
    return {"fields": f, "left": left, "confidence": conf, "notes": notes, "ctry_from": ctry_from, "raw": raw}
