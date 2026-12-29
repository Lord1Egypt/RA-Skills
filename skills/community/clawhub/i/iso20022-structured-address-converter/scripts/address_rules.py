"""Address rules for iso_address.py: the structured/hybrid decision, rule checks, the reasons shown for each result,
and which PostalAddress type a message version uses (PostalAddress6 in older versions). Standard library only."""
import re

from address_parse import LIMITS, plain

# Message versions whose PostalAddress is PostalAddress6 (no BldgNm, Flr, PstBx, Room, TwnLctnNm, DstrctNm):
# up to and including these version numbers. Later versions use PostalAddress24 or later. See references/address-rules.md.
PA6_UPTO = {"pain.001": 8, "pain.008": 7, "pacs.008": 7, "pacs.009": 7, "pacs.004": 7}
PA6_MISSING = ["BldgNm", "Flr", "PstBx", "Room", "TwnLctnNm", "DstrctNm"]
LABEL = {"Flr": "Floor {}", "PstBx": "PO Box {}", "Room": "Room {}"}


def validate(f, lines):
    """CBPR+ address rules (removal of unstructured addresses): returns a list of problems."""
    out = []
    if not f.get("TwnNm"):
        out.append("TwnNm (town) is required")
    if not f.get("Ctry"):
        out.append("Ctry (country) is required")
    elif not re.fullmatch(r"[A-Z]{2}", f["Ctry"]):
        out.append(f"Ctry {f['Ctry']!r} isn't a two-letter ISO country code")
    if len(lines) > 2:
        out.append(f"{len(lines)} AdrLine elements; a hybrid address allows 2")
    for i, l in enumerate(lines, 1):
        if len(l) > 70:
            out.append(f"AdrLine {i} is {len(l)} characters (limit 70)")
        u = plain(l)
        for k in ("TwnNm", "PstCd"):
            if f.get(k) and len(f[k]) > 2 and re.search(r"\b" + re.escape(plain(f[k])) + r"\b", u):
                out.append(f"AdrLine {i} repeats {k} ({f[k]}); don't duplicate structured data in address lines")
    for k, n in LIMITS.items():
        if k in f and f[k] and len(f[k]) > n:
            out.append(f"{k} is {len(f[k])} characters (limit {n})")
    text = " ".join(list(f.values()) + lines)
    odd = sorted({c for c in text if ord(c) > 0x24F})
    if odd:
        out.append("characters outside the Latin alphabet (" + "".join(odd[:10]) + "): check your bank's allowed character set")
    return out


def pack(pieces):
    """Join pieces into lines of at most 70 characters."""
    lines, cur = [], ""
    for piece in pieces:
        cand = (cur + ", " + piece) if cur else piece
        if len(cand) <= 70:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = piece[:70]
    if cur:
        lines.append(cur)
    return lines


def decide(res, mode):
    """-> (kind, fields, adrlines). kind: structured | hybrid | review."""
    f, left = dict(res["fields"]), list(res["left"])
    if not (f.get("TwnNm") and f.get("Ctry")):
        return "review", f, left
    if mode == "structured" or (mode == "auto" and not left):
        if left:
            return "review", f, left  # structured asked for but some text has nowhere to go
        return "structured", f, []
    # hybrid: unplaced text (and, if asked for hybrid outright, the street) goes to at most two lines of 70
    if mode == "hybrid" and not left:
        street = " ".join(x for x in (f.pop("StrtNm", ""), f.pop("BldgNb", "")) if x)
        left = [street] if street else []
    lines = pack(left)
    if len(lines) > 2:
        return "review", f, lines
    return "hybrid", f, lines


def to_pa6(kind, f, al, mode, raw=None):
    """PostalAddress6 has no BldgNm, Flr, PstBx, Room, TwnLctnNm or DstrctNm: move them into an AdrLine.
    -> (kind, fields, adrlines, why) where why says what moved or why it went to review."""
    f = dict(f)
    moved = [k for k in PA6_MISSING if f.get(k)]
    if kind == "review" or not moved:
        return kind, f, al, []
    text = []
    for k in moved:
        v = f.pop(k)
        if (raw or {}).get(k):
            text.append(raw[k])  # as written: 'Postfach 10 11 22', 'Ste 3300'
        else:
            plain_value = k not in LABEL or v.startswith("#") or not re.search(r"\d", v)
            text.append(v if plain_value else LABEL[k].format(v))
    if mode == "structured":
        return "review", f, al + text, [f"PostalAddress6 (this message version) has no element for {', '.join(moved)}; "
                                        "structured mode can't place them"]
    lines = pack(text + al)
    why = [f"PostalAddress6 (this message version) has no {', '.join(moved)}: written to AdrLine"]
    if len(lines) > 2:
        return "review", f, lines, why + [f"needs {len(lines)} address lines; a hybrid address allows 2"]
    return "hybrid", f, lines, why


def explain(res, kind, f, al, mode, extra=()):
    """Issues for a result, computed from the result (not the original), with the real cause first."""
    why = list(extra)
    if kind == "review":
        if not f.get("TwnNm"):
            why.append("no town found: TwnNm is required")
        if not f.get("Ctry"):
            why.append("no country found: Ctry is required (add a country column, a BIC or --country-hint)")
        if f.get("TwnNm") and f.get("Ctry") and not any("hybrid address allows" in w or "can't place" in w for w in why):
            if mode == "structured" and res["left"]:
                why.append("structured mode, but this text fits no field: " + "; ".join(res["left"]))
            elif len(al) > 2:
                why.append(f"needs {len(al)} address lines; a hybrid address allows 2")
    skip = ("no country found", "no town found", "some text didn't fit")
    notes = [n for n in res.get("notes", []) if not n.startswith(skip) and (kind == "review" or "shortened" in n)]
    rest = [x for x in validate(f, al) if not x.startswith(("TwnNm (town) is required", "Ctry (country) is required"))
            and not (kind == "review" and "AdrLine elements" in x)]
    out = []
    for x in why + notes + rest:
        if x not in out:
            out.append(x)
    return out


def schema_for(ns, override="auto"):
    """-> (6 or 24, message id, note). PostalAddress6 for the older versions in PA6_UPTO."""
    m = re.search(r"([a-z]{4}\.\d{3})\.(\d{3})\.(\d{2})$", ns or "")
    msg = f"{m.group(1)}.{m.group(2)}.{m.group(3)}" if m else (ns or "no namespace")
    if override in ("6", "24"):
        return int(override), msg, f"PostalAddress{override} (set with --postal-address)"
    if not m:
        return 24, msg, "not an ISO 20022 message namespace; assumed PostalAddress24 or later"
    if m.group(1) in PA6_UPTO:
        if int(m.group(3)) <= PA6_UPTO[m.group(1)]:
            return 6, msg, ("PostalAddress6: building name, floor, PO box, room and district have no element in this "
                            "version, so they go in an AdrLine")
        return 24, msg, "PostalAddress24 or later"
    return 24, msg, ("not in the skill's version table; assumed PostalAddress24 or later (use --postal-address 6 if "
                     "this version's schema uses PostalAddress6)")
