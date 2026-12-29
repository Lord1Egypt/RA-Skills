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
from address_parse import parse_address  # noqa: E402
from address_rules import decide, explain, schema_for, to_pa6, validate  # noqa: E402

ORDER = ["AdrTp", "Dept", "SubDept", "StrtNm", "BldgNb", "BldgNm", "Flr", "PstBx", "Room", "PstCd", "TwnNm", "TwnLctnNm",
         "DstrctNm", "CtrySubDvsn", "Ctry", "AdrLine"]
FIELDS = ["StrtNm", "BldgNb", "BldgNm", "Flr", "PstBx", "Room", "PstCd", "TwnNm", "TwnLctnNm", "DstrctNm", "CtrySubDvsn", "Ctry"]


# CSV column names (matched case-insensitively; '_' counts as a space). Listed in references/input-columns.md.
COLUMNS = {
    "name": ["name", "beneficiary", "beneficiary name", "creditor", "creditor name", "debtor", "debtor name", "party",
             "party name", "account name", "vendor name", "supplier name", "payee", "payee name", "company name", "customer name"],
    "id": ["id", "ref", "reference", "party id", "customer id", "vendor id", "supplier id", "vendor number", "supplier number"],
    "country": ["country code", "country/region code", "iso country", "iso country code", "ctry", "country", "country/region"],
    "bic": ["bic", "swift", "bic code", "swift code", "bic/swift", "swift/bic", "bicfi"],
    "StrtNm": ["street", "street name", "strtnm"],
    "BldgNb": ["building number", "house number", "bldgnb"],
    "PstCd": ["postcode", "post code", "postal code", "zip", "zip code", "zip/postal code", "postal/zip code", "pstcd"],
    "TwnNm": ["town", "city", "town/city", "twnnm"],
    "CtrySubDvsn": ["state", "province", "region", "county", "state/province", "ctrysubdvsn"],
}
ADDRESS_COLUMN = r"(address|addr|adrline|address line|street address) ?\d?|address\d"
AGENT_FOR = {"Dbtr": "DbtrAgt", "UltmtDbtr": "DbtrAgt", "Cdtr": "CdtrAgt", "UltmtCdtr": "CdtrAgt"}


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


def bic_country(el):
    for e in el.iter():
        t = (e.text or "").strip().upper()
        if local(e.tag) in ("BICFI", "BIC") and re.fullmatch(r"[A-Z0-9]{4}[A-Z]{2}[A-Z0-9]{2}(?:[A-Z0-9]{3})?", t):
            return t[4:6]
    return None


def agent_country(party, parents):
    """Country from the BIC of the party's agent (DbtrAgt for Dbtr/UltmtDbtr, CdtrAgt for Cdtr/UltmtCdtr), or from
    the institution's own BIC when the address belongs to a financial institution."""
    if party is None:
        return None
    if local(party.tag) == "FinInstnId":
        return bic_country(party)
    agent = AGENT_FOR.get(local(party.tag))
    node = parents.get(party)
    while agent and node is not None:
        for c in node:
            if local(c.tag) == agent:
                return bic_country(c)
        node = parents.get(node)
    return None


def finish(res, mode, pa=24, from_bic=None):
    """Decide, adapt to PostalAddress6, and explain. -> kind, fields, adrlines, issues, guesses, confidence."""
    conf, guesses = res["confidence"], [n for n in res["notes"] if " read as the " in n]
    if from_bic and res.get("ctry_from") == "hint":
        guesses.append(f"country {from_bic} taken from the BIC; check it is the party's country")
        conf = "medium" if conf == "high" else conf
    kind, f, al = decide(res, mode)
    why = []
    if pa == 6:
        kind, f, al, why = to_pa6(kind, f, al, mode, res.get("raw"))
        guesses += [w for w in why if w.endswith("AdrLine")]
    return kind, f, al, explain(res, kind, f, al, mode, [w for w in why if not w.endswith("AdrLine")]), guesses, conf


def rewrite_xml(path, out_dir, mode, hint, results, pa_opt="auto", schemas=None):
    xml_namespaces(path)
    tree = ET.parse(path)
    root = tree.getroot()
    parents = {c: p for p in root.iter() for c in p}
    n = 0
    for adr in [e for e in root.iter() if local(e.tag) == "PstlAdr"]:
        ns = adr.tag[:-len("PstlAdr")]
        pa, msg, note = schema_for(ns.strip("{}"), pa_opt)
        if schemas is not None:
            schemas[(os.path.basename(path), msg)] = note
        lines = [(k.text or "").strip() for k in adr if local(k.tag) == "AdrLine"]
        have = {local(k.tag): (k.text or "").strip() for k in adr if local(k.tag) in FIELDS}
        parent = parents.get(adr)
        where = "/".join(local(x.tag) for x in (parents.get(parent), parent) if x is not None)
        name = party_name(parent) if parent is not None else ""
        n += 1
        base = dict(source=os.path.basename(path), ref=f"{n}:{where}", name=name)
        if not lines:
            results.append(dict(base, original="", kind="already structured", confidence="", fields=have, adrlines=[],
                                issues=validate(have, lines), guesses=[]))
            continue
        bic = None if have.get("Ctry") else agent_country(parent, parents)
        res = parse_address(lines, have.get("Ctry") or bic or hint)
        for k, v in have.items():  # structured data already in the message wins
            res["fields"][k] = v
        kind, f, al, issues, guesses, conf = finish(res, mode, pa, bic)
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
        results.append(dict(base, original=" | ".join(lines), kind=kind, confidence=conf, fields=f, adrlines=al,
                            issues=issues, guesses=guesses))
    out = os.path.join(out_dir, os.path.splitext(os.path.basename(path))[0] + "-structured.xml")
    tree.write(out, encoding="utf-8", xml_declaration=True)
    return out


def from_csv(path, mode, hint, results, pa=24):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        return
    keys = {re.sub(r"[\s_]+", " ", k.strip().lower()): k for k in rows[0].keys() if k}

    def pick(names):
        return next((keys[n] for n in names if n in keys), None)
    name_c, id_c, ctry_c, bic_c = (pick(COLUMNS[k]) for k in ("name", "id", "country", "bic"))
    addr_cs = [keys[k] for k in keys if re.fullmatch(ADDRESS_COLUMN, k)]
    struct_c = {t: pick(COLUMNS[t]) for t in ("StrtNm", "BldgNb", "PstCd", "TwnNm", "CtrySubDvsn")}
    for i, r in enumerate(rows, 2):
        base = dict(source=os.path.basename(path), ref=r.get(id_c, "") if id_c else f"row {i}",
                    name=r.get(name_c, "") if name_c else "")
        h = (r.get(ctry_c) or "").strip() if ctry_c else ""
        bic = (r.get(bic_c) or "").strip().upper() if bic_c else ""
        from_bic = bic[4:6] if not h and re.fullmatch(r"[A-Z0-9]{4}[A-Z]{2}\w{2}(?:\w{3})?", bic) else None
        h = h or from_bic or hint or ""
        lines = [r[c].strip() for c in addr_cs if (r.get(c) or "").strip()]
        given = {t: r[c].strip() for t, c in struct_c.items() if c and (r.get(c) or "").strip()}
        if given and not lines:
            f = dict(given)
            if len(h) == 2:
                f["Ctry"] = h.upper()
            kind = "structured" if f.get("TwnNm") and f.get("Ctry") else "review"
            results.append(dict(base, original="(already in columns)", kind=kind, confidence="", fields=f, adrlines=[],
                                issues=validate(f, []), guesses=[]))
            continue
        extra = [given[k] for k in ("PstCd", "TwnNm") if k in given]
        res = parse_address(lines + extra + ([h] if len(h) > 2 else []), h if len(h) == 2 else None)
        kind, f, al, issues, guesses, conf = finish(res, mode, pa, from_bic)
        results.append(dict(base, original=" | ".join(lines), kind=kind, confidence=conf, fields=f, adrlines=al,
                            issues=issues, guesses=guesses))


def from_mt(path, mode, hint, results, pa=24):
    text = open(path, encoding="utf-8", errors="replace").read().replace("\r\n", "\n")
    for m in re.finditer(r"(?m)^:(50K|50F|59|59F):(.*?)(?=^:\d{2}[A-Z]?:|^-}|\Z)", text, re.S):
        tag, body = m.group(1), [l.strip() for l in m.group(2).strip().split("\n") if l.strip()]
        if body and body[0].startswith("/"):
            body = body[1:]
        if tag.endswith("F"):
            name = " ".join(l[2:] for l in body if l.startswith("1/"))
            street = [l[2:] for l in body if l.startswith("2/")]
            town = [l[2:] for l in body if l.startswith("3/")]
            if town:
                cc, _, rest = town[0].partition("/")
                res = parse_address(street + [rest], cc.strip().upper())
            else:
                res = parse_address(street, hint)
        else:
            name, addr = (body[0] if body else ""), body[1:]
            res = parse_address(addr, hint)
        kind, fields, al, issues, guesses, conf = finish(res, mode, pa)
        results.append(dict(source=os.path.basename(path), ref=f":{tag}:", name=name,
                            original=" | ".join(body[1:] if not tag.endswith("F") else body), kind=kind, confidence=conf,
                            fields=fields, adrlines=al, issues=issues, guesses=guesses))


def cell(s, n=None):
    """Text for a Markdown table cell: pipes escaped, no line breaks."""
    s = re.sub(r"\s+", " ", str(s)).strip()
    if n and len(s) > n:
        s = s[:n - 1].rstrip() + "…"
    return s.replace("|", "\\|")


def guessed(r):
    shown = "read as " + ", ".join(f"{k}={r['fields'][k]}" for k in FIELDS if r["fields"].get(k))
    al = "; ".join(f"left in AdrLine {i}: {l}" for i, l in enumerate(r["adrlines"], 1))
    return "; ".join(x for x in (r.get("guesses") and "; ".join(r["guesses"]), al, shown) if x)


def report(results, written, schemas):
    counts = {}
    for r in results:
        counts[r["kind"]] = counts.get(r["kind"], 0) + 1
    rep = ["# Structured address report", "",
           "| Result | Addresses |", "|---|---|"] + [f"| {k} | {v} |" for k, v in sorted(counts.items())]
    if schemas:
        rep += ["", "## Message versions", "", "| File | Message | PostalAddress |", "|---|---|---|"]
        rep += [f"| {cell(f)} | {cell(m)} | {cell(n)} |" for (f, m), n in sorted(schemas.items())]
    review = [r for r in results if r["kind"] == "review" or r["issues"]]
    if review:
        rep += ["", "## Needs a person", "", "| Source | Ref | Name | Original | Why |", "|---|---|---|---|---|"]
        rep += [f"| {cell(r['source'])} | {cell(r['ref'])} | {cell(r['name'], 30)} | {cell(r['original'], 70)} | "
                f"{cell('; '.join(r['issues']), 200)} |" for r in review[:300]]
    check = [r for r in results if r not in review and (r["kind"] == "hybrid" or r["confidence"] == "medium")]
    if check:
        rep += ["", "## Check these", "",
                "Converted, but partly guessed: medium confidence or hybrid. Check what was guessed before sending.", "",
                "| Source | Ref | Name | Original | Result | What was guessed |", "|---|---|---|---|---|---|"]
        rep += [f"| {cell(r['source'])} | {cell(r['ref'])} | {cell(r['name'], 30)} | {cell(r['original'], 70)} | "
                f"{cell(r['kind'] + (', ' + r['confidence'] if r['confidence'] else ''))} | {cell(guessed(r), 240)} |"
                for r in check[:300]]
    rep += ["", "## Rules applied", "",
            "- Every postal address needs at least the town (TwnNm) and country (Ctry) in their own elements.",
            "- Structured: no AdrLine at all. Hybrid: town and country structured plus at most two AdrLine of 70 characters, "
            "without repeating the structured data.",
            "- Swift planned to stop accepting fully unstructured addresses in CBPR+ from 14 November 2026; on 27 August 2026 "
            "it postponed that step, and the new date was due by December 2026. Market infrastructures set their own dates, "
            "so check with your bank or scheme."]
    if any(n.startswith("PostalAddress6") for n in (schemas or {}).values()):
        rep += ["- Older message versions use PostalAddress6, which has StrtNm, BldgNb, PstCd, TwnNm, CtrySubDvsn, Ctry and "
                "up to 7 AdrLine but no building name, floor, PO box, room, town location or district. Those parts were "
                "written to an AdrLine (kept within the 2-line hybrid limit). The version boundaries the skill assumes are "
                "in references/address-rules.md."]
    rep += ["", "Check high-volume or unusual countries with a sample before sending payments. This converts data; it "
            "doesn't verify that an address exists."]
    if written:
        rep += ["", "Rewritten messages: " + ", ".join(f"`{os.path.basename(x)}`" for x in written)]
    return rep, counts


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", default="structured-addresses")
    ap.add_argument("--mode", choices=["auto", "structured", "hybrid"], default="auto")
    ap.add_argument("--country-hint", help="country (ISO code) for addresses that don't name one")
    ap.add_argument("--postal-address", choices=["auto", "6", "24"], default="auto",
                    help="auto: PostalAddress6 or 24 from the XML message version (CSV and MT: 24); 6 or 24 to force")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    results, written, schemas = [], [], {}
    pa = 6 if a.postal_address == "6" else 24
    for p in a.inputs:
        if not os.path.exists(p):
            sys.exit(f"not found: {p}")
        head = open(p, "rb").read(3000).decode("utf-8", "replace").lstrip("\ufeff \r\n")
        try:
            if head.startswith("<"):
                written.append(rewrite_xml(p, a.out, a.mode, a.country_hint, results, a.postal_address, schemas))
            elif re.search(r"(?m)^:(20|50[AFK]|59[AF]?):", head) or "{4:" in head:
                from_mt(p, a.mode, a.country_hint, results, pa)
            else:
                from_csv(p, a.mode, a.country_hint, results, pa)
        except ET.ParseError as e:
            sys.exit(f"{p}: not well-formed XML ({e})")
    if not results:
        print("No addresses found.")
        return 1
    with open(os.path.join(a.out, "addresses.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source", "ref", "name", "original", "result", "confidence"] + FIELDS +
                   ["AdrLine1", "AdrLine2", "issues", "guessed"])
        for r in results:
            w.writerow([r["source"], r["ref"], r["name"], r["original"], r["kind"], r["confidence"]] +
                       [r["fields"].get(k, "") for k in FIELDS] + (r["adrlines"] + ["", ""])[:2] +
                       ["; ".join(r["issues"]), "; ".join(r.get("guesses", []))])
    rep, counts = report(results, written, schemas)
    open(os.path.join(a.out, "address-report.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    print(f"{len(results)} addresses: " + ", ".join(f"{v} {k}" for k, v in sorted(counts.items())) + f" -> {a.out}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
