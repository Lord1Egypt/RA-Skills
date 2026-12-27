#!/usr/bin/env python3
"""Self-employed income for a Fannie Mae loan: a Form 1084-style cash flow analysis from tax-return figures.

    python cash_flow_1084.py returns.json [--out analysis]       # or returns.csv (year,form,business,field,value)
    python cash_flow_1084.py --template schedule_c,k1_1120s,form_1120s > returns.json

Applies the 1084 lines to each record (form, business, year; see references/input.md), the ownership share to
business-return adjustments, then per source: the two-year trend (declining income is never averaged), K-1
distributions and liquidity, and flags. Writes <out>.md, .json, .xlsx and .csv. It calculates; the underwriter
decides. Standard library only.
"""
import argparse, json, os, sys
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rules_1084 import (FORM_1084, FORMS, GUIDE, INFO_FIELDS, LINES, MILEAGE_DEPRECIATION, SCHEDULE1, SOURCE_KIND,
                       DOC_NOTES)

from input_1084 import CENT, ZERO, d, money, truthy, load  # noqa: E402,F401
BUSINESS_FORMS = ("form_1065", "form_1120s")
K1_FOR = {"form_1065": "k1_1065", "form_1120s": "k1_1120s"}










# ---------- calculation ----------
def analyse(data):
    flags, assumptions, documents, notes = [], [], [], []
    adj_year = defaultdict(lambda: defaultdict(lambda: ZERO))
    years = sorted({int(r["year"]) for form in FORMS for r in data.get(form, [])} |
                   {int(r["year"]) for r in data.get("form_1040", [])})
    lines = []          # one row per 1084 line item: source, form, line, label, tax_ref, year -> amount
    source_year = defaultdict(lambda: defaultdict(lambda: ZERO))
    ownership = {}
    # ownership from the K-1s (needed for the business-return adjustments)
    for k1 in ("k1_1065", "k1_1120s"):
        for r in data.get(k1, []):
            if r.get("ownership_pct") not in (None, ""):
                ownership[(k1, r.get("business", ""), int(r["year"]))] = d(r["ownership_pct"]) / 100
    for form in FORMS:
        for r in data.get(form, []):
            year, biz = int(r["year"]), r.get("business", "")
            src = f"{SOURCE_KIND[form]}: {biz}" if biz else SOURCE_KIND[form]
            rec = dict(r)
            if form == "schedule_c":
                if rec.get("business_miles") not in (None, "") and truthy(rec.get("standard_mileage", "yes")) \
                        and rec.get("mileage_depreciation") in (None, ""):
                    rate = MILEAGE_DEPRECIATION.get(year)
                    if rate is None:
                        flags.append(f"{src} {year}: no standard-mileage depreciation rate on file for {year}; enter "
                                     "mileage_depreciation yourself")
                    else:
                        rec["mileage_depreciation"] = (d(rec["business_miles"]) * rate / 100).quantize(CENT, ROUND_HALF_UP)
                        assumptions.append(f"{src} {year}: vehicle depreciation {d(rec['business_miles']):,.0f} business miles "
                                           f"x {rate} cents = {money(rec['mileage_depreciation'])} (standard mileage rate taken)")
                if rec.get("meals_excluded") in (None, "") and rec.get("meals_deductible") not in (None, ""):
                    rec["meals_excluded"] = d(rec["meals_deductible"])
                    assumptions.append(f"{src} {year}: non-deductible meals taken as equal to the deductible amount on "
                                       f"line 24b ({money(d(rec['meals_deductible']))}), i.e. the 50% limit; check the "
                                       "preparer's workpapers")
            if form == "w2" and not truthy(rec.get("ein_matches", "yes")):
                flags.append(f"{src} {year}: the W-2 employer EIN doesn't match the business; wages belong in the "
                             "ordinary income analysis, not line 1")
            if form == "k1_1065" and d(rec.get("guaranteed_payments")) and not truthy(rec.get("guaranteed_payments_history", "")):
                both = sum(1 for x in data.get("k1_1065", []) if x.get("business", "") == biz and d(x.get("guaranteed_payments")))
                if both < 2:
                    flags.append(f"{src} {year}: guaranteed payments of {money(d(rec['guaranteed_payments']))} need a two-year "
                                 "history of receipt; left in, confirm the history or remove them")
            mult = Decimal(1)
            if form in BUSINESS_FORMS:
                own = ownership.get((K1_FOR[form], biz, year))
                if own is None:
                    own = d(rec.get("ownership_pct")) / 100 if rec.get("ownership_pct") not in (None, "") else None
                if own is None:
                    flags.append(f"{src} {year}: no ownership percentage (K-1); business adjustments not applied")
                    continue
                mult = own
                if own < Decimal("0.25"):
                    flags.append(f"{src} {year}: ownership {own * 100:g}% is under 25%: business returns aren't normally "
                                 "required; adjustments from the business return applied because they were given")
            if form == "form_1120":
                own = d(rec.get("ownership_pct")) if rec.get("ownership_pct") not in (None, "") else None
                if own is None or own < 100:
                    flags.append(f"{src} {year}: C corporation income can be used only when the borrower owns 100% "
                                 f"(ownership {'not given' if own is None else f'{own:g}%'}); excluded")
                    continue
            if truthy(rec.get("notes_roll_over", "")) and d(rec.get("notes_payable_lt1yr")):
                rec["notes_payable_lt1yr"] = "0"
                assumptions.append(f"{src} {year}: notes payable in under a year not deducted: they roll over "
                                   "regularly or are covered by liquid assets (document this)")
            if rec.get("note"):
                notes.append(f"{src} {year}: {rec['note']}")
            for fld, why in DOC_NOTES:
                if d(rec.get(fld)) > 0:
                    documents.append(f"{src} {year}: {money(d(rec[fld]))} {why}")
            sub = ZERO
            for fm, field, ln, label, sign, ref in LINES:
                if fm != form or rec.get(field) in (None, ""):
                    continue
                amt = d(rec[field]) * sign
                if form in BUSINESS_FORMS:
                    sub += amt
                    lines.append({"source": src, "form": form, "line": ln, "label": label, "ref": ref, "year": year,
                                  "amount": amt, "share": None})
                    continue
                lines.append({"source": src, "form": form, "line": ln, "label": label, "ref": ref, "year": year,
                              "amount": amt, "share": None})
                source_year[src][year] += amt
            if form in BUSINESS_FORMS:
                share = (sub * mult).quantize(CENT, ROUND_HALF_UP)
                ln = "8i" if form == "form_1065" else "10h"
                lines.append({"source": src, "form": form, "line": "8h" if form == "form_1065" else "10g",
                              "label": "Subtotal of the business-return adjustments", "ref": "", "year": year,
                              "amount": sub, "share": None})
                lines.append({"source": src, "form": form, "line": ln, "year": year, "amount": share, "share": mult,
                              "label": f"Borrower's share: subtotal x {(mult * 100).normalize():f}% ownership", "ref": "Schedule K-1 ownership"})
                source_year[src][year] += share
                adj_year[src][year] += share
    # Form 1040 Schedule 1: income with no schedule behind it
    for r in data.get("form_1040", []):
        y = int(r["year"])
        for key, (what, forms, name) in SCHEDULE1.items():
            amt = d(r.get(key))
            if not amt:
                continue
            have = [x for f in forms for x in data.get(f, []) if int(x["year"]) == y]
            if not have:
                flags.append(f"MISSING {y}: Schedule 1 line {key.replace('schedule1_line', '')} shows "
                             f"{what} of {money(amt)} but no {name} was provided. Ask for it before relying on this analysis.")
            elif key == "schedule1_line3":
                total = sum((d(x.get("net_profit")) for x in have), ZERO)
                if total != amt:
                    flags.append(f"CHECK {y}: Schedule C net profits add up to {money(total)} but Schedule 1 line 3 shows "
                                 f"{money(amt)}: a Schedule C may be missing")
    missing = any(f.startswith("MISSING") for f in flags)
    # K-1 income against distributions, and liquidity
    liquidity = []
    for k1, bform in (("k1_1065", "form_1065"), ("k1_1120s", "form_1120s")):
        for r in data.get(k1, []):
            y, biz = int(r["year"]), r.get("business", "")
            inc = d(r.get("ordinary_income")) + d(r.get("net_rental"))
            if inc <= 0:
                continue
            dist = d(r.get("distributions")) if r.get("distributions") not in (None, "") else None
            row = {"source": f"{SOURCE_KIND[k1]}: {biz}", "year": y, "k1_income": inc, "distributions": dist}
            if dist is not None and dist >= inc:
                row["result"] = "supported by distributions"
            else:
                bs = next((x for x in data.get(bform, []) if x.get("business", "") == biz and int(x["year"]) == y
                           and x.get("current_liabilities") not in (None, "")), None)
                if bs and d(bs["current_liabilities"]) > 0:
                    ca, inv, cl = d(bs.get("current_assets")), d(bs.get("inventory")), d(bs["current_liabilities"])
                    use_quick = truthy(bs.get("inventory_reliant", "")) or inv > 0
                    ratio = ((ca - inv) if use_quick else ca) / cl
                    row["ratio"] = f"{'quick' if use_quick else 'current'} ratio {ratio:.2f}"
                    row["result"] = "liquidity adequate (1.0 or more)" if ratio >= 1 else "LIQUIDITY BELOW 1.0"
                    if ratio < 1:
                        flags.append(f"{row['source']} {y}: K-1 income {money(inc)} isn't backed by distributions and the "
                                     f"{row['ratio']} is under 1.0: the K-1 income may not be usable")
                else:
                    row["result"] = "LIQUIDITY CHECK NEEDED"
                    flags.append(f"{row['source']} {y}: K-1 income {money(inc)} is more than distributions "
                                 f"({money(dist) if dist is not None else 'not given'}); verify business liquidity "
                                 "(quick or current ratio from Schedule L, 1.0 or more) before using it")
            liquidity.append(row)
    for (src, y), row in {(q["source"], q["year"]): q for q in liquidity}.items():
        p = next((q for q in liquidity if q["source"] == src and q["year"] == y - 1), None)
        if p and p["distributions"] and row["distributions"] is not None and row["distributions"] < p["distributions"] * Decimal("0.75"):
            flags.append(f"{src} {y}: distributions fell from {money(p['distributions'])} to {money(row['distributions'])}; "
                         "ask why (B3-3.6-07 looks for a stable history of distributions)")
    # trend and qualifying income per source
    sources = []
    last = years[-1] if years else None
    prev = years[-2] if len(years) > 1 else None
    for src, by in source_year.items():
        ys = sorted(by)
        s = {"source": src, "years": {y: by[y] for y in ys}}
        if len(ys) == 1 or prev is None or prev not in by:
            y = ys[-1]
            s.update(method="one year only", exact=by[y] / 12,
                     note="Only one year: allowed only when the business has existed 5 years and the borrower has "
                          "owned 25% or more for 5 years (B3-3.5-01)")
            if y != last:
                s["note"] = f"No {last} figures for this source: is it still operating?"
                flags.append(f"{src}: no {last} figures; confirm the business still operates")
        else:
            y1, y2 = by[prev], by[last]
            avg = (y1 + y2) / 24          # kept unrounded: the total is rounded once, at the end
            recent = y2 / 12
            change = ((y2 - y1) / abs(y1) * 100).quantize(Decimal("0.1")) if y1 else None
            s["change_pct"] = change
            s["avg24"], s["recent12"] = avg, recent
            if y2 < 0 or y1 < 0:
                s.update(method="loss: lower of the 24-month average and the most recent year", exact=min(avg, recent))
                flags.append(f"{src}: a loss in {prev if y1 < 0 else last}; included as an offset against other income. "
                             "Ask whether the loss continues.")
            elif y2 >= y1:
                s.update(method="24-month average (stable or increasing)", exact=avg)
            else:
                s.update(method="DECLINING: no averaging", exact=None, decision=True)
                a = adj_year[src][last] - adj_year[src][prev] if src in adj_year else None
                mv = lambda v: f"{'rose' if v >= 0 else 'fell'} by {money(abs(v))}"
                why = (f" The borrower's share of the business-return adjustments (line {'8h' if src.startswith('Partnership') else '10g'}) {mv(a)}; the K-1 and "
                       f"other lines {mv(y2 - y1 - a)}." if a else "")
                flags.append(f"{src}: income fell {abs(change)}% from {money(y1)} ({prev}) to {money(y2)} ({last}).{why} "
                             "Declining income may not be averaged. If the decline has stabilized, use the most recent "
                             f"year ({money(recent)} a month); otherwise more analysis is needed. Underwriter's decision.")
        sources.append(s)
    q = lambda v: v.quantize(CENT, ROUND_HALF_UP)
    total = sum((s["exact"] for s in sources if s.get("exact") is not None), ZERO)
    declining = [s for s in sources if s.get("decision")]
    result = {"total_monthly_settled": q(total), "declining_sources": len(declining)}
    if declining:
        result["total_if_declines_stabilized"] = q(total + sum((s["recent12"] for s in declining), ZERO))
        result["total_averaged_not_allowed"] = q(total + sum((s["avg24"] for s in declining), ZERO))
    for s in sources:  # rounded figures for display; the total above uses the unrounded ones
        ex = s.pop("exact", None)
        s["monthly"] = q(ex) if ex is not None else None
        for k in ("avg24", "recent12"):
            if k in s:
                s[k] = q(s[k])
    return {"years": years, "lines": lines, "sources": sources, "liquidity": liquidity, "flags": flags,
            "assumptions": assumptions, "documents": documents, "notes": notes + ([data["note"]] if data.get("note") else []), "result": result, "missing": missing}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("returns", nargs="?")
    ap.add_argument("--out", default="analysis")
    ap.add_argument("--template", help="print an input template for these forms, e.g. schedule_c,k1_1120s,form_1120s")
    a = ap.parse_args()
    if a.template:
        bad = [f for f in a.template.split(",") if f not in FORMS]
        if bad:
            sys.exit(f"unknown form(s) {bad}; choose from {', '.join(FORMS)}")
        from report_1084 import template
        print(json.dumps(template(a.template.split(",")), indent=1))
        return
    if not a.returns:
        ap.error("give the returns file, or --template")
    try:
        data = load(a.returns)
    except (ValueError, KeyError, json.JSONDecodeError, ArithmeticError) as e:
        sys.exit(f"ERROR   {a.returns}: {e}")
    res = analyse(data)
    if res["missing"]:
        res["result"] = {"total_monthly_settled": None, "declining_sources": 0, "not_worked_out": "a schedule is missing"}
        for s in res["sources"]:
            for k in ("monthly", "avg24", "recent12"):
                s.pop(k, None)
    from report_1084 import write
    write(res, data, a.out)
    r = res["result"]
    if res["missing"]:
        for f in [f for f in res["flags"] if f.startswith("MISSING")]:
            print(f)
        print(f"NOT WORKED OUT: a schedule is missing; no income figure produced. Written {a.out}.md with the flags.")
        sys.exit(3)
    for s in res["sources"]:
        print(f"{s['source']}: {', '.join(f'{y} {money(v)}' for y, v in s['years'].items())}: {s['method']}"
              + (f", {money(s['monthly'])}/month" if s.get("monthly") is not None else
                 f", {money(s['recent12'])}/month if the decline has stabilized"))
    print(f"Monthly qualifying income (settled sources): {money(r['total_monthly_settled'])}"
          + (f"; with declining sources at their most recent year: {money(r['total_if_declines_stabilized'])}"
             if r["declining_sources"] else ""))
    print(f"{len(res['flags'])} flag(s). Written {a.out}.md, .json, .csv and .xlsx")


if __name__ == "__main__":
    main()
