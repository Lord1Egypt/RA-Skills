#!/usr/bin/env python3
"""Convert unstructured postal addresses to ISO 20022 structured or hybrid addresses (CBPR+ and other ISO 20022
payment schemes), check them against the address rules, and rewrite payment XML.

    python iso_address.py beneficiaries.csv --out out/                # a party list
    python iso_address.py pacs008.xml pain001.xml --out out/          # rewrite every <PstlAdr> in the messages
    python iso_address.py mt103.txt --out out/                        # parse MT103 fields 50K/50F and 59/59F
    python iso_address.py parties.csv --mode hybrid --country-hint GB --out out/

--mode auto (default): structured when every part of the address fits a field, hybrid (town and country
structured, at most two 70-character address lines) when some text doesn't, and 'review' when town or country is
missing. Writes addresses.csv, <file>-structured.xml for XML inputs, and address-report.md. Standard library only.
"""
import argparse
import csv
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from address_parse import LIMITS, parse_address, plain  # noqa: E402

ORDER = ["AdrTp", "Dept", "SubDept", "StrtNm", "BldgNb", "BldgNm", "Flr", "PstBx", "Room", "PstCd", "TwnNm", "TwnLctnNm",
         "DstrctNm", "CtrySubDvsn", "Ctry", "AdrLine"]
FIELDS = ["StrtNm", "BldgNb", "BldgNm", "Flr", "PstBx", "Room", "PstCd", "TwnNm", "TwnLctnNm", "DstrctNm", "CtrySubDvsn", "Ctry"]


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
    lines, cur = [], ""
    for piece in left:
        cand = (cur + ", " + piece) if cur else piece
        if len(cand) <= 70:
            cur = cand
        else:
            lines.append(cur)
            cur = piece[:70]
    if cur:
        lines.append(cur)
    if len(lines) > 2:
        return "review", f, lines
    return "hybrid", f, lines


def local(tag):
    return tag.split("}")[-1]


def xml_namespaces(path):
    for ev, (prefix, uri) in ET.iterparse(path, events=("start-ns",)):
        ET.register_namespace(prefix, uri)


def party_name(parent):
    for el in parent:
        if local(el.tag) == "Nm":
            return (el.text or "").strip()
    return ""


def rewrite_xml(path, out_dir, mode, hint, results):
    xml_namespaces(path)
    tree = ET.parse(path)
    root = tree.getroot()
    parents = {c: p for p in root.iter() for c in p}
    n = 0
    for adr in [e for e in root.iter() if local(e.tag) == "PstlAdr"]:
        ns = adr.tag[:-len("PstlAdr")]
        lines = [(k.text or "").strip() for k in adr if local(k.tag) == "AdrLine"]
        have = {local(k.tag): (k.text or "").strip() for k in adr if local(k.tag) in FIELDS}
        parent = parents.get(adr)
        where = "/".join(local(x.tag) for x in (parents.get(parent), parent) if x is not None)
        name = party_name(parent) if parent is not None else ""
        before = validate(have, lines)
        n += 1
        if not lines:
            results.append(dict(source=os.path.basename(path), ref=f"{n}:{where}", name=name, original="", kind="already structured",
                                confidence="", fields=have, adrlines=[], issues=before))
            continue
        res = parse_address(lines, have.get("Ctry") or hint)
        for k, v in have.items():  # structured data already in the message wins
            res["fields"][k] = v
        kind, f, al = decide(res, mode)
        if kind != "review":
            keep = [k for k in adr if local(k.tag) in ("AdrTp", "Dept", "SubDept")]
            for k in list(adr):
                adr.remove(k)
            for k in keep:
                adr.append(k)
            for tag in ORDER[3:-1]:
                if f.get(tag):
                    el = ET.SubElement(adr, ns + tag)
                    el.text = f[tag]
            for l in al:
                el = ET.SubElement(adr, ns + "AdrLine")
                el.text = l
        results.append(dict(source=os.path.basename(path), ref=f"{n}:{where}", name=name, original=" | ".join(lines), kind=kind,
                            confidence=res["confidence"], fields=f, adrlines=al, issues=validate(f, al) if kind != "review" else
                            (before + res["notes"])))
    out = os.path.join(out_dir, os.path.splitext(os.path.basename(path))[0] + "-structured.xml")
    tree.write(out, encoding="utf-8", xml_declaration=True)
    return out


def from_csv(path, mode, hint, results):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    if not rows:
        return
    keys = {k.strip().lower(): k for k in rows[0].keys() if k}

    def pick(*names):
        return next((keys[n] for n in names if n in keys), None)
    name_c = pick("name", "beneficiary", "creditor", "debtor", "party", "beneficiary name", "account name")
    id_c = pick("id", "ref", "reference", "party id", "customer id")
    ctry_c = pick("country", "ctry", "country code", "country_code")
    bic_c = pick("bic", "swift", "bic code", "swift code")
    addr_cs = [keys[k] for k in keys if re.fullmatch(r"(address|addr|adrline|address line|street address)[ _]?\d?|address\d", k)]
    struct_c = {t: pick(*n) for t, n in (("StrtNm", ("street", "street name", "strtnm")), ("BldgNb", ("building number", "house number", "bldgnb")),
                                         ("PstCd", ("postcode", "post code", "postal code", "zip", "zip code", "pstcd")),
                                         ("TwnNm", ("town", "city", "twnnm")), ("CtrySubDvsn", ("state", "province", "region", "county")))}
    for i, r in enumerate(rows, 2):
        ref = r.get(id_c, "") if id_c else f"row {i}"
        name = r.get(name_c, "") if name_c else ""
        h = (r.get(ctry_c) or "").strip() if ctry_c else ""
        if not h and bic_c and len((r.get(bic_c) or "").strip()) >= 6:
            h = r[bic_c].strip()[4:6].upper()
        h = h or hint
        lines = [r[c].strip() for c in addr_cs if (r.get(c) or "").strip()]
        given = {t: r[c].strip() for t, c in struct_c.items() if c and (r.get(c) or "").strip()}
        if given and not lines:
            f = dict(given)
            if h and len(h) == 2:
                f["Ctry"] = h.upper()
            kind = "structured" if f.get("TwnNm") and f.get("Ctry") else "review"
            results.append(dict(source=os.path.basename(path), ref=ref, name=name, original="(already in columns)", kind=kind,
                                confidence="", fields=f, adrlines=[], issues=validate(f, [])))
            continue
        res = parse_address(lines + [given[k] for k in ("PstCd", "TwnNm") if k in given], h if h and len(h) == 2 else None)
        if h and len(h) > 2:
            res = parse_address(lines + [h])
        kind, f, al = decide(res, mode)
        results.append(dict(source=os.path.basename(path), ref=ref, name=name, original=" | ".join(lines), kind=kind,
                            confidence=res["confidence"], fields=f, adrlines=al,
                            issues=(validate(f, al) if kind != "review" else res["notes"] + validate(f, al))))


def from_mt(path, mode, hint, results):
    text = open(path, encoding="utf-8", errors="replace").read().replace("\r\n", "\n")
    for m in re.finditer(r"(?m)^:(50K|50F|59|59F):(.*?)(?=^:\d{2}[A-Z]?:|^-}|\Z)", text, re.S):
        tag, body = m.group(1), [l.strip() for l in m.group(2).strip().split("\n") if l.strip()]
        if body and body[0].startswith("/"):
            body = body[1:]
        if tag.endswith("F"):
            name = " ".join(l[2:] for l in body if l.startswith("1/"))
            street = [l[2:] for l in body if l.startswith("2/")]
            town = [l[2:] for l in body if l.startswith("3/")]
            f = {}
            if town:
                cc, _, rest = town[0].partition("/")
                f["Ctry"] = cc.strip().upper()
                res = parse_address(street + [rest], f["Ctry"])
            else:
                res = parse_address(street, hint)
            kind, fields, al = decide(res, mode)
        else:
            name, addr = (body[0] if body else ""), body[1:]
            res = parse_address(addr, hint)
            kind, fields, al = decide(res, mode)
        results.append(dict(source=os.path.basename(path), ref=f":{tag}:", name=name, original=" | ".join(body[1:] if not tag.endswith("F") else body),
                            kind=kind, confidence=res["confidence"], fields=fields, adrlines=al,
                            issues=validate(fields, al) if kind != "review" else res["notes"]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", default="structured-addresses")
    ap.add_argument("--mode", choices=["auto", "structured", "hybrid"], default="auto")
    ap.add_argument("--country-hint", help="country (ISO code) for addresses that don't name one")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    results, written = [], []
    for p in a.inputs:
        if not os.path.exists(p):
            sys.exit(f"not found: {p}")
        head = open(p, "rb").read(3000).decode("utf-8", "replace").lstrip("\ufeff \r\n")
        try:
            if head.startswith("<"):
                written.append(rewrite_xml(p, a.out, a.mode, a.country_hint, results))
            elif re.search(r"(?m)^:(20|50[AFK]|59[AF]?):", head) or "{4:" in head:
                from_mt(p, a.mode, a.country_hint, results)
            else:
                from_csv(p, a.mode, a.country_hint, results)
        except ET.ParseError as e:
            sys.exit(f"{p}: not well-formed XML ({e})")
    if not results:
        print("No addresses found.")
        return 1
    with open(os.path.join(a.out, "addresses.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source", "ref", "name", "original", "result", "confidence"] + FIELDS + ["AdrLine1", "AdrLine2", "issues"])
        for r in results:
            w.writerow([r["source"], r["ref"], r["name"], r["original"], r["kind"], r["confidence"]] +
                       [r["fields"].get(k, "") for k in FIELDS] + (r["adrlines"] + ["", ""])[:2] + ["; ".join(r["issues"])])
    counts = {}
    for r in results:
        counts[r["kind"]] = counts.get(r["kind"], 0) + 1
    rep = ["# Structured address report", "",
           "| Result | Addresses |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(counts.items())]
    review = [r for r in results if r["kind"] == "review" or r["issues"]]
    if review:
        rep += ["", "## Needs a person", "", "| Source | Ref | Name | Original | Why |", "|---|---|---|---|---|"]
        rep += [f"| {r['source']} | {r['ref']} | {r['name'][:30]} | {r['original'][:70]} | {'; '.join(r['issues'])[:160]} |" for r in review[:300]]
    rep += ["", "## Rules applied", "",
            "- Every postal address needs at least the town (TwnNm) and country (Ctry) in their own elements.",
            "- Structured: no AdrLine at all. Hybrid: town and country structured plus at most two AdrLine of 70 characters, "
            "without repeating the structured data.",
            "- Swift planned to stop accepting fully unstructured addresses in CBPR+ from 14 November 2026; on 27 August 2026 "
            "it postponed that step, and the new date was due by December 2026. Market infrastructures set their own dates, "
            "so check with your bank or scheme.",
            "", "Check high-volume or unusual countries with a sample before sending payments. This converts data; it doesn't "
            "verify that an address exists."]
    if written:
        rep += ["", "Rewritten messages: " + ", ".join(f"`{os.path.basename(x)}`" for x in written)]
    open(os.path.join(a.out, "address-report.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    print(f"{len(results)} addresses: " + ", ".join(f"{v} {k}" for k, v in sorted(counts.items())) + f" -> {a.out}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
