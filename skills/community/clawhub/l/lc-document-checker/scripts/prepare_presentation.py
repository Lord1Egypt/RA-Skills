#!/usr/bin/env python3
"""Prepare presentation.json for lc_check.py: read a SWIFT credit, and normalise values copied as printed.

    python prepare_presentation.py mt700 credit.txt [mt701.txt ...] [--amend mt707.txt ...] --out lc_terms.json
    python prepare_presentation.py normalise presentation.json [--date-order dmy|mdy] --out presentation.clean.json

mt700: reads MT700 / MT710 / MT720 text (":20:" style tags, with or without the block headers), with any MT701 /
  MT711 / MT721 continuation messages (in the same file or listed after it; 45B, 46B and 47B are appended), into the "lc"
  part of presentation.json: number, dates, amount and tolerance, parties, shipment terms, ports, goods line,
  documents required, additional conditions and presentation period. Amendments (MT707) are applied in order
  (new expiry, latest shipment, increase/decrease or new amount, replaced 45A/46A/47A, free-text changes listed
  for you to apply). Fields it can't read with certainty are listed under "_check" for you to complete; copy the
  result into presentation.json as "lc" once checked.
normalise: converts what you copied as printed into the form lc_check.py needs, listing every change:
  dates ("30 NOV 2026", "261130", "30.11.2026", "Nov 30, 2026", "2026/11/30") to YYYY-MM-DD; amounts
  ("USD 194,750.00", "194.750,00", "USD194750,") to numbers; weights ("9,430.000 KGS", "9.43 MT", "20,790 LBS")
  to kg; quantities ("4,100 PCS") to {"value", "unit"}. Numeric dates like 02/10/2026 are refused unless
  --date-order says which is the day. Standard library only.
"""
import argparse, json, re, sys
from datetime import date

MON = "jan feb mar apr may jun jul aug sep oct nov dec".split()
DATE_KEYS = re.compile(r"(?:^|_)date$|^date_|expiry_date|issue_date|shipped_on_board")
MONEY_KEYS = re.compile(r"amount|price|insured|^value_usd")
WEIGHT_KEYS = re.compile(r"weight")
DOCS = [("commercial_invoice", r"commercial invoice|\binvoice"), ("bill_of_lading", r"bills? of lading|\bb/l\b|ocean bill"),
        ("transport_document", r"combined transport|multimodal|multi-modal|transport document|\bctd\b|road consignment|\bcmr\b|rail consignment"),
        ("air_waybill", r"air ?waybill"), ("packing_list", r"packing list"), ("insurance_certificate", r"insurance (?:certificate|policy)"),
        ("certificate_of_origin", r"certificate of origin"), ("inspection_certificate", r"inspection certificate"),
        ("beneficiary_certificate", r"beneficiary'?s? certificate"), ("weight_list", r"weight (?:list|certificate)"), ("draft", r"\bdrafts?\b")]
DEMONYM = {"chinese": "China", "indian": "India", "vietnamese": "Vietnam", "turkish": "Turkey", "german": "Germany", "italian": "Italy",
           "japanese": "Japan", "korean": "Korea", "thai": "Thailand", "bangladeshi": "Bangladesh", "pakistani": "Pakistan", "american": "USA",
           "british": "United Kingdom", "french": "France", "spanish": "Spain", "brazilian": "Brazil", "mexican": "Mexico", "indonesian": "Indonesia",
           "malaysian": "Malaysia", "egyptian": "Egypt", "taiwanese": "Taiwan", "dutch": "Netherlands", "canadian": "Canada", "australian": "Australia"}
WORDNUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "single": 1, "duplicate": 2, "triplicate": 3,
           "quadruplicate": 4, "quintuplicate": 5, "sextuplicate": 6}


def to_date(s, order=None):
    if not isinstance(s, str):
        return s, None
    t = s.strip()
    if re.fullmatch(r"\d{4}-\d\d-\d\d", t):
        return t, None
    m = re.fullmatch(r"(\d{4})[/.](\d{1,2})[/.](\d{1,2})", t) or re.fullmatch(r"(\d{4})(\d\d)(\d\d)", t)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3])).isoformat(), None
    m = re.fullmatch(r"(\d\d)(\d\d)(\d\d)", t)  # SWIFT YYMMDD
    if m:
        return date(2000 + int(m[1]), int(m[2]), int(m[3])).isoformat(), None
    m = re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)?[ \-./]*([A-Za-z]{3})[a-z]*\.?[ \-./,]*(\d{2,4})", t)
    if m and m[2].lower() in MON:
        y = int(m[3]) + (2000 if len(m[3]) == 2 else 0)
        return date(y, MON.index(m[2].lower()) + 1, int(m[1])).isoformat(), None
    m = re.fullmatch(r"([A-Za-z]{3})[a-z]*\.? (\d{1,2})(?:st|nd|rd|th)?,? (\d{4})", t)
    if m and m[1].lower() in MON:
        return date(int(m[3]), MON.index(m[1].lower()) + 1, int(m[2])).isoformat(), None
    m = re.fullmatch(r"(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})", t)
    if m:
        a, b, y = int(m[1]), int(m[2]), int(m[3]) + (2000 if len(m[3]) == 2 else 0)
        if a > 12 or (order == "dmy"):
            return date(y, b, a).isoformat(), None
        if b > 12 or order == "mdy":
            return date(y, a, b).isoformat(), None
        return s, f"'{s}' could be day/month or month/day: re-run with --date-order dmy or mdy"
    return s, f"'{s}' isn't a date I can read: write it as YYYY-MM-DD"


def to_num(s):
    if isinstance(s, (int, float)) or s is None:
        return s, None
    t = re.sub(r"[A-Za-z$€£¥\s']", "", str(s))
    neg = t.startswith("-"); t = t.lstrip("-")
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+,\d{1,2}|\d+,", t):  # 194.750,00 / 184500,00 / SWIFT 184500,
        t = t.replace(".", "").replace(",", ".")
    else:
        t = t.replace(",", "")
    try:
        v = float(t.rstrip("."))
    except ValueError:
        return s, f"'{s}' isn't a number I can read"
    return (-v if neg else v), None


def to_kg(s):
    if isinstance(s, (int, float)) or s is None:
        return s, None
    v, e = to_num(s)
    if e:
        return s, e
    u = str(s).lower()
    if re.search(r"\b(?:mt|tons?|tonnes?|t)\b", u):
        v *= 1000
    elif re.search(r"\blbs?\b|pounds?", u):
        v = round(v * 0.45359237, 3)
    return v, None


def normalise(data, order):
    changes, errors = [], []

    def walk(x, path, key=None):
        if isinstance(x, dict):
            if key == "quantity" and isinstance(x.get("value"), str):
                v, e = to_num(x["value"])
                (errors if e else changes).append(e or f"{path}.value: {x['value']!r} -> {v}")
                return dict(x, value=int(v) if not e and float(v).is_integer() else v)
            return {k: walk(v, f"{path}.{k}", k) for k, v in x.items()}
        if isinstance(x, list):
            return [walk(v, f"{path}[{i}]", key) for i, v in enumerate(x)]
        if not isinstance(x, str) or key is None:
            return x
        if key == "quantity":  # "4,100 PCS"
            m = re.match(r"^\s*([\d.,']+)\s*([A-Za-z].*)?$", x)
            if m:
                v, e = to_num(m[1])
                if not e:
                    out = {"value": int(v) if float(v).is_integer() else v, "unit": (m[2] or "").strip().upper()}
                    changes.append(f"{path}: {x!r} -> {out}"); return out
            return x
        fn = to_date if DATE_KEYS.search(key) else to_num if MONEY_KEYS.search(key) or key in ("packages", "originals", "originals_issued",
                                                                                         "originals_presented", "presentation_days") else to_kg if WEIGHT_KEYS.search(key) else None
        if not fn:
            return x
        v, e = fn(x, order) if fn is to_date else fn(x)
        if e:
            errors.append(f"{path}: {e}"); return x
        if fn is not to_date and key in ("packages", "originals", "originals_issued", "originals_presented", "presentation_days"):
            v = int(v)
        if v != x:
            changes.append(f"{path}: {x!r} -> {v!r}")
        return v
    return walk(data, "$"), changes, errors


LABEL = re.compile(r"^(?:documentary credit number|sequence of total|form of documentary credit|date of issue|applicable rules|"
                   r"date and place of expiry|new date of expiry|applicant|beneficiary|currency code,? amount|(?:increase|decrease) of documentary "
                   r"credit amount|new documentary credit amount[^\n]*?|percentage credit amount tolerance|available with[ .]*by[ .]*|drafts at[ .]*|"
                   r"drawee|partial shipments|transhipment|port of loading(?:/airport of departure)?|port of discharge(?:/airport of destination)?|"
                   r"place of (?:taking in charge|receipt|final destination|dispatch)[^\n]*?|latest date of shipment|description of goods(?: and/or services)?|"
                   r"documents required|additional conditions|period for presentation(?: in days)?|confirmation instructions|charges|sender'?s reference|"
                   r"number of amendment|date of amendment|special payment conditions[^\n]*?|instructions to the [a-z/ ]+bank|"
                   r"sender to receiver information|narrative|changes? to [a-z ]+)(?=\s{2,}|\s*$)", re.I)


def swift_fields(text):
    """Tag -> value from MT text: raw FIN (block headers, CRLF, '-}'), bank printouts with field names beside or
    above the value, tags with or without the leading colon."""
    body = re.search(r"\{4:(.*?)(?:-\}|$)", text, re.S)
    body = (body.group(1) if body else text).replace("\r", "")
    out = {}
    for tag, val in re.findall(r"(?m)^[ \t]*:?(\d\d[A-Z]?):[ \t]*(.*?)(?=^[ \t]*:?\d\d[A-Z]?:|^-\}|\Z)", body, re.S):
        val = val.strip()
        m = LABEL.match(val)
        if m:
            val = val[m.end():].strip()
        val = "\n".join(x.strip() for x in val.split("\n"))
        out.setdefault(tag, []).append(val)
    return out


def swift_amount(v):
    m = re.match(r"^([A-Z]{3})\s*([\d.,]+)", v.replace(" ", ""))
    return (m[1], to_num(m[2])[0]) if m else (None, None)


def first_line_name(v):
    lines = [x.strip() for x in v.split("\n") if x.strip()]
    return {"name": lines[0], "address": ", ".join(lines[1:])} if lines else {"name": ""}


def plus_items(v):
    items = [re.sub(r"\s+", " ", x).strip() for x in re.split(r"(?m)^\s*(?:\+|\d{1,2}[.)]\s)", v) if x.strip()]
    return items or [re.sub(r"\s+", " ", v).strip()]


def docs_required(v):
    out = []
    for item in plus_items(v):
        low = item.lower()
        hits = sorted((m.start(), k) for k, rx in DOCS for m in [re.search(rx, low)] if m)  # the earliest document name decides
        kind = hits[0][1] if hits else None
        if kind and re.search(r"\b(?:declaration|statement|letter|attestation|confirmation|receipt|certificate|undertaking)\b", low[:hits[0][0]]):
            kind = None  # "declaration ... that the CTD ..." is a declaration, not a transport document
        if not kind:  # a certificate, declaration or statement the checks don't know: keep it for the examiner
            out.append({"type": "other", "originals": None, "text": item, "_check": "document type not recognised: record it under its own name"})
            continue
        m = re.search(r"\b(\d+|one|two|three|four|five|six|seven|eight)(?:\s+\(\d+\))?(?:\s+signed)?(?:\s+|-)(?:originals?|copies|fold)\b|"
                      r"in (duplicate|triplicate|quadruplicate|quintuplicate|sextuplicate)", low)
        n = (int(m[1]) if m and m[1] and m[1].isdigit() else WORDNUM.get((m[1] or m[2]) if m else "", None))
        full = "full set" in low and kind in ("bill_of_lading", "air_waybill", "transport_document")
        d = {"type": kind, "originals": None if full else n if n else 1, "text": item}
        if "signed" in low:
            d["signed"] = True
        if not m and "full set" not in low:
            d["_check"] = "number of originals not stated; 1 assumed"
        out.append(d)
    return out


def split_messages(text):
    """Several SWIFT messages in one text (block 4 each, or printouts separated by ':27:' restarts)."""
    blocks = re.findall(r"\{4:(.*?)(?:-\}|$)", text, re.S)
    return blocks if len(blocks) > 1 else [text]


def mt700(text, amendments, continuations=()):
    msgs = split_messages(text) + [m for c in continuations for m in split_messages(c)]
    f = swift_fields(msgs[0])
    for extra in msgs[1:]:  # MT701 / MT711 / MT721: 45B, 46B and 47B continue 45A, 46A and 47A
        h = swift_fields(extra)
        for b, a_ in (("45B", "45A"), ("46B", "46A"), ("47B", "47A"), ("45A", "45A"), ("46A", "46A"), ("47A", "47A")):
            for v in h.get(b, []):
                if b != a_ or extra is not msgs[0]:
                    f.setdefault(a_, [""])
                    f[a_][0] = (f[a_][0] + "\n" + v).strip()
    g = lambda t: (f.get(t) or [""])[0]
    lc, check = {}, []
    lc["number"] = g("20") or g("21")
    if g("31C"):
        lc["issue_date"] = to_date(g("31C"))[0]
    m = re.match(r"^(\d{6})\s*(.*)$", g("31D"), re.S)
    if m:
        lc["expiry_date"], lc["expiry_place"] = to_date(m[1])[0], m[2].strip()
    cur, amt = swift_amount(g("32B"))
    lc["currency"], lc["amount"] = cur, amt
    m = re.match(r"^(\d+)/(\d+)", g("39A"))
    lc["tolerance_plus_pct"], lc["tolerance_minus_pct"] = (int(m[1]), int(m[2])) if m else (0, 0)
    lc["about"] = bool(re.search(r"\b(?:about|approximately|circa)\b", g("45A") + g("39B"), re.I))
    lc["applicant"], lc["beneficiary"] = first_line_name(g("50")), first_line_name(g("59"))
    for tag, key in (("43P", "partial_shipments"), ("43T", "transhipment")):
        v = g(tag).upper()
        lc[key] = "prohibited" if re.search(r"NOT ALLOWED|PROHIBITED", v) else "allowed" if v else None
    lc["port_of_loading"] = g("44E") or g("44A")
    lc["port_of_discharge"] = g("44F") or g("44B")
    if not g("44E") and g("44A"):
        check.append("44A is a place of taking in charge / dispatch, not a port: check the transport document type (multimodal?)")
    if not g("44F") and g("44B"):
        check.append("44B is a place of final destination, not a port of discharge")
    if g("44C"):
        lc["latest_shipment_date"] = to_date(g("44C"))[0]
    m = re.match(r"^(\d+)", g("48"))
    lc["presentation_days"] = int(m[1]) if m else 21
    goods = re.sub(r"\s+", " ", g("45A").lstrip("+ ")).strip()
    lc["goods_line"] = goods
    m = re.search(r"([\d,]+)\s*(PCS|PIECES|UNITS|SETS|CARTONS|KGS?|MT|METRIC TONS?|PAIRS)\b", goods, re.I)
    if len(re.findall(r"(?m)^\s*\+?\s*\d[\d,]*\s+[A-Z]", g("45A"))) > 1:
        m = None
        check.append("45A lists several goods lines: record quantity and price per line from the credit; not filled in")
    if m:
        lc["quantity"] = {"value": int(m[1].replace(",", "")), "unit": m[2].upper()}
    m = re.search(r"(?:AT|@|UNIT PRICE[: ]*)\s*(?:USD|EUR|GBP|[A-Z]{3})?\s*([\d.,]+)\s*(?:PER|/|EACH)", goods, re.I)
    if m:
        lc["unit_price"] = to_num(m[1])[0]
    m = re.search(r"\b(EXW|FCA|FAS|FOB|CFR|CIF|CPT|CIP|DAP|DPU|DDP)\b[^.;+]*?(?:INCOTERMS?\s*\d{4})?(?=[.;+]|$)", goods, re.I)
    if m:
        lc["incoterm"] = m[0].strip()
    lc["goods_description"] = goods
    check.append("goods_description: keep only the goods words from 45A (drop quantity, price and trade terms)")
    lc["documents_required"] = docs_required(g("46A"))
    if (g("42C") or g("42A") or g("42D")) and not any(x["type"] == "draft" for x in lc["documents_required"]):
        lc["documents_required"].append({"type": "draft", "originals": 1, "text": "42C " + g("42C")})
    lc["full_set_required"] = bool(re.search(r"full set", g("46A"), re.I))
    m = re.search(r"(?:consigned |made out )?to (?:the )?order of ([^,\n]+?)(?:,|\n| marked| notify|$)", g("46A"), re.I)
    if m:
        lc["bl_consignee"] = f"TO ORDER OF {m[1].strip().upper()}"
    m = re.search(r"(\d{3})\s*(?:PCT|%|PERCENT)", g("46A"), re.I)
    if m:
        lc["insurance_min_pct"] = int(m[1])
    lc["insurance_risks"] = re.findall(r"institute [a-z ]+clauses(?: \([a-z]+\))?", g("46A"), re.I)
    txt = g("46A") + "\n" + g("45A")
    m = re.search(r"goods of ([A-Za-z]+) origin|country of origin[^.\n]*?(?:\bis|\bas|:|being)\s+([A-Za-z ]+?)(?:[.\n,]|$)|\borigin:\s*([A-Za-z ]+?)(?:[.\n,]|$)", txt, re.I)
    if m:
        c = (m[1] or m[2] or m[3]).strip().lower()
        lc["country_of_origin"] = DEMONYM.get(c, c.title())
    cond = plus_items(g("47A")) if g("47A") else []
    lc["additional_conditions"] = cond
    lc["docs_must_show_lc_number"] = any(re.search(r"(?:credit|l/?c) (?:no|number)", c, re.I) for c in cond)
    for a in amendments:
        h = swift_fields(a); ga = lambda t: (h.get(t) or [""])[0]
        if ga("31E"):
            lc["expiry_date"] = to_date(ga("31E"))[0]
        if ga("44C"):
            lc["latest_shipment_date"] = to_date(ga("44C"))[0]
        if ga("32B"):
            lc["amount"] = round(lc["amount"] + swift_amount(ga("32B"))[1], 2)
        if ga("33B"):
            lc["amount"] = round(lc["amount"] - swift_amount(ga("33B"))[1], 2)
        if ga("34B"):
            lc["amount"] = swift_amount(ga("34B"))[1]
        m = re.match(r"^(\d+)/(\d+)", ga("39A"))
        if m:
            lc["tolerance_plus_pct"], lc["tolerance_minus_pct"] = int(m[1]), int(m[2])
        for tag in ("44E", "44F", "43P", "43T"):
            if ga(tag):
                key = {"44E": "port_of_loading", "44F": "port_of_discharge", "43P": "partial_shipments", "43T": "transhipment"}[tag]
                lc[key] = ga(tag) if tag.startswith("44") else ("prohibited" if re.search(r"NOT ALLOWED|PROHIBITED", ga(tag), re.I) else "allowed")
        for tag in ("45B", "46B", "47B", "79"):
            if ga(tag):
                txt = re.sub(r"\s+", " ", ga(tag))[:300]
                check.append(f"amendment {tag} changes text: apply by hand: {txt}")
    for k in ("number", "expiry_date", "amount", "latest_shipment_date", "port_of_loading", "port_of_discharge"):
        if not lc.get(k):
            check.append(f"{k}: not found in the credit text")
    lc["_check"] = check
    return lc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("mt700"); m.add_argument("credit"); m.add_argument("continuations", nargs="*", help="MT701 / MT711 / MT721 files")
    m.add_argument("--amend", nargs="*", default=[]); m.add_argument("--out", required=True)
    n = sub.add_parser("normalise"); n.add_argument("presentation"); n.add_argument("--date-order", choices=["dmy", "mdy"]); n.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "mt700":
        rd = lambda p: open(p, encoding="utf-8", errors="replace").read()
        lc = mt700(rd(a.credit), [rd(p) for p in a.amend], [rd(p) for p in a.continuations])
        json.dump({"lc": lc}, open(a.out, "w", encoding="utf-8"), indent=1)
        print(f"Written {a.out}: {len(lc['documents_required'])} required document(s), {len(lc['additional_conditions'])} additional condition(s)")
        for c in lc["_check"]:
            print("CHECK", c)
        return
    data, changes, errors = normalise(json.load(open(a.presentation, encoding="utf-8")), a.date_order)
    for c in changes:
        print("changed", c)
    if errors:
        for e in errors:
            print("ERROR  ", e)
        sys.exit(f"{len(errors)} value(s) need fixing; nothing written")
    json.dump(data, open(a.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"Written {a.out} ({len(changes)} value(s) normalised)")


if __name__ == "__main__":
    main()
