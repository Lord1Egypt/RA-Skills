#!/usr/bin/env python3
"""Check a letter-of-credit presentation for discrepancies.

    python lc_check.py presentation.json [--out report.json]

Input: references/fields.md (prepare_presentation.py normalises values copied as printed).
Exact checks only; rules cited by UCP 600 / ISBP 821 article. Decision support.
"""
import argparse, json, re, sys
from datetime import date, timedelta
from difflib import SequenceMatcher

LEGAL = r"\b(ltd|limited|llc|inc|incorporated|co|company|corp|corporation|gmbh|ag|sa|s\.a|plc|pte|pty|bv|nv|srl|spa|llp|lp)\b\.?"
STOP = {"the", "and", "of", "for", "with", "per", "in", "to", "as", "a", "an", "on", "at", "by", "from", "terms", "incoterms", "2020", "2010"}
DEFECT = re.compile(r"damag|torn|wet|stain|broken|leak|crack|dent|insufficient|inadequate|unprotected|rusty|missing|short", re.I)
COUNTABLE = {"pcs", "pieces", "piece", "units", "unit", "sets", "set", "cartons", "carton", "boxes", "box", "items", "item",
             "bags", "bag", "drums", "drum", "pallets", "pallet", "cases", "case", "bales", "bale", "rolls", "roll", "pairs", "pair"}
ISSUES: list = []
PASSED: list = []


def add(sev, doc, check, found, expected, basis, fix):
    ISSUES.append({"severity": sev, "document": doc, "check": check, "found": found,
                   "expected": expected, "basis": basis, "fix": fix})


def ok(check):
    PASSED.append(check)


def d(s):
    try:
        return date.fromisoformat(s) if s else None
    except (TypeError, ValueError):
        sys.exit(f"'{s}' isn't YYYY-MM-DD: run prepare_presentation.py normalise first")


def norm_name(s):
    s = re.sub(LEGAL, " ", (s or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def same_party(a, b):
    na, nb = norm_name(a), norm_name(b)
    if not na or not nb:
        return None
    if na == nb:
        return "same"
    return "close" if SequenceMatcher(None, na, nb).ratio() >= 0.88 else "different"


def norm_port(s):
    s = re.sub(r"\b(port of|port|harbou?r|seaport)\b", " ", (s or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def port_ok(lc_port, doc_port):
    if not lc_port or not doc_port:
        return None
    m = re.search(r"any\s+(.*?)\s*ports?(?:\s+(?:in|of)\s+(.+))?$", lc_port.lower())
    if m:
        key = (m.group(2) or m.group(1) or "").strip()[:4]
        return bool(key) and key in doc_port.lower()
    a, b = norm_port(lc_port), norm_port(doc_port)
    return a == b or a in b or b in a


def terms(s):
    return {w for w in re.findall(r"[a-z0-9][a-z0-9\-/.]*", (s or "").lower()) if len(w) > 2 and w not in STOP}


def qty_tol(lc):
    if lc.get("about"):
        return 0.10
    unit = (lc.get("quantity") or {}).get("unit", "").lower()
    return 0.0 if unit in COUNTABLE else 0.05


def amount_limits(lc):
    amt = float(lc["amount"])
    if lc.get("about"):
        return amt * 0.9, amt * 1.1
    return amt * (1 - lc.get("tolerance_minus_pct", 0) / 100), amt * (1 + lc.get("tolerance_plus_pct", 0) / 100)


def money(x, cur=""):
    return f"{cur} {x:,.2f}".strip()


# ---------------------------------------------------------------- checks
def check_required_docs(lc, docs):
    by_type = {}
    for doc in docs:
        by_type.setdefault(doc["type"], []).append(doc)
    for req in lc.get("documents_required", []):
        t = req["type"]
        got = by_type.get(t, [])
        if not got:
            add("discrepancy", t, "Required document presented", "not presented", "presented", "UCP 600 art. 14(a), 15",
                f"Present the {t.replace('_', ' ')} called for by the credit.")
            continue
        need = req.get("originals")
        have = sum(x.get("originals", 1) for x in got)
        if t in ("bill_of_lading", "air_waybill", "transport_document") and got[0].get("originals_issued"):
            ok(f"{t}: presented (full-set check below)")
        elif need and have < need:
            add("discrepancy", t, "Number of originals", have, need, "UCP 600 art. 17; ISBP 821 A29",
                f"Present {need} original(s).")
        else:
            ok(f"{t}: presented ({have} original(s))")
        if req.get("signed") and any(x.get("signed") is False for x in got):
            add("discrepancy", t, "Signature", "unsigned", "signed, as the credit requires", "UCP 600 art. 3; ISBP 821 A35",
                "Obtain a signed document.")


def check_timing(lc, pres, docs):
    exp, latest, pdate = d(lc.get("expiry_date")), d(lc.get("latest_shipment_date")), d(pres.get("date"))
    bl = next((x for x in docs if x["type"] in ("bill_of_lading", "air_waybill", "transport_document")), None)
    ship = d(bl.get("shipped_on_board_date") or bl.get("date")) if bl else None
    days = int(lc.get("presentation_days") or 21)
    if pdate and exp:
        if pdate > exp:
            add("discrepancy", "presentation", "Presented within expiry", str(pdate), f"on or before {exp}",
                "UCP 600 art. 6(d)-(e)", "Credit expired: ask the applicant to waive or amend the expiry.")
        else:
            ok(f"presented {pdate} on or before expiry {exp}")
    if ship and latest:
        if ship > latest:
            add("discrepancy", bl["type"], "Shipment date", str(ship), f"on or before {latest}",
                "UCP 600 art. 20(a)(ii); credit field 44C", "Late shipment: needs an amendment or applicant waiver.")
        else:
            ok(f"shipped {ship} on or before latest shipment date {latest}")
    if ship and pdate:
        limit = min(ship + timedelta(days=days), exp) if exp else ship + timedelta(days=days)
        if pdate > limit:
            add("discrepancy", "presentation", "Presentation period", f"{(pdate - ship).days} days after shipment ({pdate})",
                f"within {days} days of shipment and before expiry (by {limit})", "UCP 600 art. 14(c); credit field 48",
                "Late presentation: cannot be corrected; only an applicant waiver helps.")
        else:
            ok(f"presented {(pdate - ship).days} days after shipment (limit {days})")
    for x in docs:
        xd = d(x.get("date"))
        if xd and pdate and xd > pdate:
            add("discrepancy", x["type"], "Document date", str(xd), f"not later than presentation date {pdate}",
                "UCP 600 art. 14(i); ISBP 821 A11", "Re-issue with a correct date.")
    return ship


def check_invoice(lc, docs):
    inv = next((x for x in docs if x["type"] == "commercial_invoice"), None)
    if not inv:
        return None
    cur = lc.get("currency")
    if inv.get("currency") and inv["currency"] != cur:
        add("discrepancy", "commercial_invoice", "Invoice currency", inv["currency"], cur, "UCP 600 art. 18(a)(iii)",
            "Re-issue the invoice in the credit currency.")
    lo, hi = amount_limits(lc)
    amt = float(inv.get("amount") or 0)
    if amt > hi + 0.005:
        add("discrepancy", "commercial_invoice", "Invoice amount within credit amount", money(amt, cur),
            f"at most {money(hi, cur)} (credit {money(float(lc['amount']), cur)} incl. tolerance)",
            "UCP 600 art. 18(b), 30(a)", "Reduce the invoice or obtain an increase amendment.")
    else:
        ok(f"invoice amount {money(amt, cur)} within limit {money(hi, cur)}")
    q, up = inv.get("quantity") or {}, inv.get("unit_price")
    if q.get("value") is not None and up is not None and amt and abs(q["value"] * up - amt) > max(0.01, amt * 0.0005):
        add("discrepancy", "commercial_invoice", "Invoice arithmetic", f"{q['value']} x {up} = {q['value'] * up:,.2f}",
            f"equals invoice total {amt:,.2f}", "ISBP 821 C (invoice), A23", "Correct the invoice calculation.")
    if lc.get("unit_price") is not None and up is not None and up > lc["unit_price"] + 1e-9:
        add("discrepancy", "commercial_invoice", "Unit price", up, f"not above {lc['unit_price']}", "UCP 600 art. 30(b)",
            "Invoice at the credit's unit price.")
    for role, who in (("beneficiary", "issuer"), ("applicant", "buyer")):
        r = same_party(lc.get(role, {}).get("name"), inv.get(who))
        if r == "different":
            add("discrepancy", "commercial_invoice", f"Invoice {who} = credit {role}", inv.get(who), lc[role]["name"],
                "UCP 600 art. 18(a)(i)-(ii)", "Invoice must be issued by the beneficiary and made out to the applicant.")
        elif r == "close":
            add("advisory", "commercial_invoice", f"Invoice {who} spelling", inv.get(who), lc[role]["name"],
                "ISBP 821 A23 (typing errors)", "Minor variation; confirm it can't be read as a different party.")
    missing = terms(lc.get("goods_description")) - terms(inv.get("goods_description"))
    if missing:
        add("discrepancy", "commercial_invoice", "Goods description corresponds with credit", inv.get("goods_description"),
            f"includes: {', '.join(sorted(missing))}", "UCP 600 art. 18(c); ISBP 821 C3",
            "Describe the goods as in the credit (extra detail is fine; omissions and changes are not).")
    else:
        ok("invoice goods description corresponds with the credit")
    lq = lc.get("quantity") or {}
    if lq.get("value") and q.get("value") is not None:
        tol = qty_tol(lc)
        if q["value"] > lq["value"] * (1 + tol) + 1e-9:
            add("discrepancy", "commercial_invoice", "Quantity", f"{q['value']} {q.get('unit', '')}",
                f"at most {lq['value'] * (1 + tol):g} {lq.get('unit', '')}", "UCP 600 art. 30(a)-(b)", "Ship/invoice within the credit quantity.")
        elif q["value"] < lq["value"] * (1 - tol) - 1e-9 and str(lc.get("partial_shipments", "")).lower().startswith("prohib"):
            add("discrepancy", "commercial_invoice", "Short shipment (partial shipments prohibited)", f"{q['value']} {q.get('unit', '')}",
                f"at least {lq['value'] * (1 - tol):g} {lq.get('unit', '')}", "UCP 600 art. 31(a), 30(b)", "Ship the full quantity or obtain an amendment.")
        else:
            ok(f"quantity {q['value']} within tolerance ({tol:.0%})")
    if lc.get("incoterm") and inv.get("incoterm") and lc["incoterm"].split()[0].upper() != inv["incoterm"].split()[0].upper():
        add("discrepancy", "commercial_invoice", "Trade term", inv["incoterm"], lc["incoterm"], "UCP 600 art. 18(c); ISBP 821 C8",
            "Show the trade term stated in the credit.")
    return inv


def check_transport(lc, docs):
    bl = next((x for x in docs if x["type"] in ("bill_of_lading", "air_waybill", "transport_document")), None)
    if not bl:
        return
    t = bl["type"]
    for f, basis in (("port_of_loading", "UCP 600 art. 20(a)(iii); field 44E"), ("port_of_discharge", "UCP 600 art. 20(a)(iii); field 44F")):
        r = port_ok(lc.get(f), bl.get(f))
        if r is False:
            add("discrepancy", t, f.replace("_", " ").capitalize(), bl.get(f), lc.get(f), basis, "Transport document must show the ports stated in the credit.")
        elif r:
            ok(f"{f.replace('_', ' ')} {bl.get(f)} matches credit")
    bad = [c for c in bl.get("clauses", []) if DEFECT.search(c)]
    if bad:
        add("discrepancy", t, "Clean transport document", "; ".join(bad), "no clause declaring defective goods or packaging",
            "UCP 600 art. 27", "Obtain a clean transport document.")
    else:
        ok("transport document is clean")
    if lc.get("full_set_required", True) and bl.get("originals_issued") and bl.get("originals_presented") is not None \
            and bl["originals_presented"] < bl["originals_issued"]:
        add("discrepancy", t, "Full set of originals", f"{bl['originals_presented']} of {bl['originals_issued']}",
            f"all {bl['originals_issued']} originals issued", "UCP 600 art. 20(a)(iv); ISBP 821 E12", "Present the full set of originals.")
    if bl.get("on_board_notation") is False:
        add("discrepancy", t, "Shipped on board", "no on-board notation", "dated on-board notation", "UCP 600 art. 20(a)(ii)",
            "Obtain an on-board notation.")
    if lc.get("transhipment", "").lower().startswith("prohib") and bl.get("transhipment"):
        add("advisory", t, "Transhipment", "shows transhipment", "prohibited by credit", "UCP 600 art. 20(c)",
            "Usually acceptable if one bill covers the whole carriage in containers; check.")
    want = lc.get("bl_consignee")
    if want and bl.get("consignee") and same_party(want, bl["consignee"]) == "different":
        add("discrepancy", t, "Consignee", bl["consignee"], want, "Credit field 46A; ISBP 821 E15", "Consign as the credit requires.")
    term = (lc.get("incoterm") or "").split()[0].upper()
    fr = (bl.get("freight") or "").lower()
    if term in ("CFR", "CIF", "CPT", "CIP") and fr and "prepaid" not in fr and "paid" not in fr:
        add("discrepancy", t, "Freight", bl.get("freight"), "freight prepaid (C-term)", "ISBP 821 E26", "Show freight prepaid.")


def check_insurance(lc, docs, ship, inv):
    ins = next((x for x in docs if x["type"] in ("insurance_certificate", "insurance_policy")), None)
    if not ins:
        return
    cur = lc.get("currency")
    if ins.get("currency") and ins["currency"] != cur:
        add("discrepancy", ins["type"], "Insurance currency", ins["currency"], cur, "UCP 600 art. 28(f)(i)", "Insure in the credit currency.")
    base = max(float(inv.get("amount") or 0), float(next((x.get("amount") or 0 for x in docs if x["type"] == "draft"), 0))) if inv else float(lc["amount"])
    need = base * float(lc.get("insurance_min_pct", 110)) / 100
    got = float(ins.get("insured_amount") or 0)
    if got + 0.005 < need:
        add("discrepancy", ins["type"], "Insured amount", money(got, cur), f"at least {money(need, cur)} ({lc.get('insurance_min_pct', 110)}% of {money(base, cur)})",
            "UCP 600 art. 28(f)(ii)", "Increase cover to the required percentage.")
    else:
        ok(f"insured amount {money(got, cur)} >= {money(need, cur)}")
    idate = d(ins.get("date"))
    if idate and ship and idate > ship and not ins.get("effective_from_shipment"):
        add("discrepancy", ins["type"], "Insurance date", str(idate), f"not later than shipment date {ship}", "UCP 600 art. 28(e)",
            "Cover must be effective no later than the shipment date (or state so).")
    req = [r.lower() for r in lc.get("insurance_risks", [])]
    have = " | ".join(ins.get("risks_covered", [])).lower()
    miss = [r for r in req if r not in have]
    if miss:
        add("discrepancy", ins["type"], "Risks covered", ins.get("risks_covered"), f"includes {miss}", "UCP 600 art. 28(g)-(h)",
            "Add the risks the credit requires.")


def check_origin_and_others(lc, docs):
    co = next((x for x in docs if x["type"] == "certificate_of_origin"), None)
    if co and lc.get("country_of_origin") and co.get("country_of_origin") \
            and norm_name(co["country_of_origin"]) != norm_name(lc["country_of_origin"]):
        add("discrepancy", "certificate_of_origin", "Country of origin", co["country_of_origin"], lc["country_of_origin"],
            "Credit field 46A; ISBP 821 L", "Certify the origin the credit requires.")
    dr = next((x for x in docs if x["type"] == "draft"), None)
    inv = next((x for x in docs if x["type"] == "commercial_invoice"), None)
    if dr and inv and dr.get("amount") is not None and inv.get("amount") is not None and abs(float(dr["amount"]) - float(inv["amount"])) > 0.005:
        add("advisory", "draft", "Draft amount equals invoice", dr["amount"], inv["amount"], "ISBP 821 B13",
            "Draft should normally be for the invoice value.")
    if lc.get("docs_must_show_lc_number"):
        for x in docs:
            if x["type"] != "draft" and x.get("lc_number") and x["lc_number"].replace(" ", "") != lc["number"].replace(" ", ""):
                add("discrepancy", x["type"], "Credit number shown", x["lc_number"], lc["number"], "Credit field 47A", "Show the correct credit number.")
            elif x["type"] != "draft" and not x.get("lc_number"):
                add("discrepancy", x["type"], "Credit number shown", "missing", lc["number"], "Credit field 47A", "Show the credit number.")


def check_consistency(docs):
    """Data in different documents must not conflict (UCP 600 art. 14(d))."""
    fields = {"gross_weight": 0.005, "net_weight": 0.005, "packages": 0, "vessel": None, "container": None,
              "port_of_loading": None, "port_of_discharge": None, "marks": None}
    for f, tol in fields.items():
        vals = [(x["type"], x[f]) for x in docs if x.get(f) not in (None, "")]
        if len(vals) < 2:
            continue
        base_t, base = vals[0]
        for t, v in vals[1:]:
            if tol is None:
                bad = (port_ok(base, v) is False) if "port" in f else norm_port(str(v)) != norm_port(str(base))
            else:
                bad = abs(float(v) - float(base)) > abs(float(base)) * tol
            if bad:
                add("discrepancy", f"{base_t} vs {t}", f"Consistent {f.replace('_', ' ')}", f"{t}: {v}", f"{base_t}: {base}",
                    "UCP 600 art. 14(d); ISBP 821 A23", "Correct the conflicting document.")
                break
        else:
            ok(f"{f.replace('_', ' ')} consistent across {len(vals)} documents")
    qs = [(x["type"], x["quantity"]) for x in docs if isinstance(x.get("quantity"), dict) and x["quantity"].get("value") is not None]
    for t, q in qs[1:]:
        if q.get("unit", "").lower() == qs[0][1].get("unit", "").lower() and abs(q["value"] - qs[0][1]["value"]) > 1e-9:
            add("discrepancy", f"{qs[0][0]} vs {t}", "Consistent quantity", f"{t}: {q['value']} {q.get('unit', '')}",
                f"{qs[0][0]}: {qs[0][1]['value']} {qs[0][1].get('unit', '')}", "UCP 600 art. 14(d)", "Correct the conflicting document.")


def run(data):
    ISSUES.clear(); PASSED.clear()
    lc, pres = data["lc"], data["presentation"]
    docs = pres["documents"]
    check_required_docs(lc, docs)
    ship = check_timing(lc, pres, docs)
    inv = check_invoice(lc, docs)
    check_transport(lc, docs)
    check_insurance(lc, docs, ship, inv)
    check_origin_and_others(lc, docs)
    check_consistency(docs)
    manual = [c for c in lc.get("additional_conditions", [])]
    n = sum(1 for i in ISSUES if i["severity"] == "discrepancy")
    return {"credit": lc.get("number"), "verdict": "DISCREPANT" if n else "NO DISCREPANCIES FOUND",
            "discrepancies": n, "advisories": len(ISSUES) - n, "issues": ISSUES[:], "passed_checks": PASSED[:],
            "manual_review": manual}


def markdown(r):
    L = [f"## LC {r['credit']}: **{r['verdict']}**", "",
         f"{r['discrepancies']} discrepancy(ies), {r['advisories']} advisory note(s), {len(r['passed_checks'])} checks passed.", ""]
    if r["issues"]:
        L += ["| # | Severity | Document | Check | Found | Expected | Basis | Suggested fix |", "|---|---|---|---|---|---|---|---|"]
        for k, i in enumerate(sorted(r["issues"], key=lambda i: i["severity"] != "discrepancy"), 1):
            L.append(f"| {k} | {i['severity'].upper()} | {i['document']} | {i['check']} | {i['found']} | {i['expected']} | {i['basis']} | {i['fix']} |")
    if r["manual_review"]:
        L += ["", "**Check by hand (additional conditions):**"] + [f"- {c}" for c in r["manual_review"]]
    return "\n".join(L).replace("\n\n\n", "\n\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("presentation"); ap.add_argument("--out", default="lc_report.json")
    a = ap.parse_args()
    try:
        r = run(json.load(open(a.presentation, encoding="utf-8")))
    except (TypeError, ValueError) as e:
        sys.exit(f"Bad value ({e}): run prepare_presentation.py normalise first")
    json.dump(r, open(a.out, "w", encoding="utf-8"), indent=1, default=str)
    print(markdown(r)); print(f"\nFull report: {a.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
