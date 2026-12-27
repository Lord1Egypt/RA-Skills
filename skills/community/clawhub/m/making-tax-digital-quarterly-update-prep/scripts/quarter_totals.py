#!/usr/bin/env python3
"""Work out a Making Tax Digital quarterly update from categorised records: cumulative totals from the start of
the tax year to the end of the quarter, for each business, in HMRC's categories.

    python quarter_totals.py records.csv --config business.json --quarter 2 [--previous update-q1.json]
                             [--out-dir .] [--strict]

Checks every record first (stops on a business record with no category, a category that doesn't belong to that
kind of business, or an unknown business). Then, per business:
- cumulative income and expense totals by category (updates are cumulative from 6 April, or 1 April with
  calendar quarters), plus the quarter on its own so the person can sense-check it;
- consolidated expenses (total income and total expenses only) when business.json asks for it AND turnover is
  under the £90,000 VAT threshold; otherwise the full categories, with the reason;
- residential property finance costs always on their own line, never in the expense total;
- with --previous (last quarter's update JSON): what changed in earlier months, so corrections are visible.
Writes update-qN.md (to read), update-qN.json (for the next quarter's --previous) and update-qN.xlsx (summary and
records, for bridging software or an accountant). It prepares figures; it doesn't send anything to HMRC.
Standard library only.
"""
import argparse, csv, json, os, sys, zipfile
from collections import defaultdict
from datetime import date
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mtd_rules import CATEGORIES, DIRECTION, STATUSES, VAT_THRESHOLD, btype, fmt, load_config, money, periods, quarter_of

ZERO = money(0)


def load_records(path, cfg):
    errors, recs = [], []
    ids = {b["id"] for b in cfg["businesses"]}
    for n, r in enumerate(csv.DictReader(open(path, encoding="utf-8-sig")), 2):
        where = f"row {n} ({r.get('date')} {r.get('description', '')[:30]})"
        try:
            r["_date"] = date.fromisoformat(r["date"])
            r["_amt"] = money(r["amount"])
        except (ValueError, ArithmeticError):
            errors.append(f"{where}: date must be YYYY-MM-DD and amount a number")
            continue
        st = (r.get("status") or "").strip().lower()
        if st not in STATUSES:
            errors.append(f"{where}: status '{st}' must be one of {', '.join(STATUSES)}")
            continue
        r["status"] = st
        if st == "business":
            if r.get("business") not in ids:
                errors.append(f"{where}: business '{r.get('business')}' isn't in business.json ({', '.join(sorted(ids))})")
                continue
            cats = CATEGORIES[btype(cfg, r["business"])]
            if r.get("category") not in cats:
                errors.append(f"{where}: category '{r.get('category')}' isn't a {btype(cfg, r['business'])} category "
                              f"({', '.join(cats)})")
                continue
        recs.append(r)
    return recs, errors


def totals(recs, bid, cats, start, end):
    t = defaultdict(lambda: ZERO)
    for r in recs:
        if r["status"] == "business" and r["business"] == bid and start <= r["_date"] <= end:
            kind = cats[r["category"]][0]
            t[r["category"]] += r["_amt"] if kind == "income" else -r["_amt"]
    return t


def lines(t, cats, consolidated):
    """-> [(label, amount)] in HMRC's order. Consolidated: total income, total expenses, finance costs apart."""
    inc = [(c, t[c]) for c, (k, _) in cats.items() if k == "income"]
    exp = [(c, t[c]) for c, (k, _) in cats.items() if k == "expense"]
    fin = [(c, t[c]) for c, (k, _) in cats.items() if k == "finance"]
    if consolidated:
        out = [("income", "Total income", sum((v for _, v in inc), ZERO)), ("expense", "Total expenses", sum((v for _, v in exp), ZERO))]
    else:
        out = [("income", cats[c][1], v) for c, v in inc] + [("expense", cats[c][1], v) for c, v in exp]
    return out + [("finance", cats[c][1], v) for c, v in fin]


def xlsx(path, sheets):
    """Minimal .xlsx writer: sheets = [(name, rows)]; numbers stay numbers."""
    def cell(ref, v):
        if isinstance(v, (int, float)) or (hasattr(v, "quantize")):
            return f'<c r="{ref}"><v>{v}</v></c>'
        return f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{escape(str(v))}</t></is></c>'

    def col(i):
        s = ""
        i += 1
        while i:
            i, r = divmod(i - 1, 26)
            s = chr(65 + r) + s
        return s
    z = zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED)
    z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
               '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
               '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
               + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                         for i in range(1, len(sheets) + 1)) + "</Types>")
    z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
               '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    z.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
               'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
               + "".join(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>' for i, (n, _) in enumerate(sheets, 1)) + "</sheets></workbook>")
    z.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
               + "".join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
                         f'Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1)) + "</Relationships>")
    for i, (_, rows) in enumerate(sheets, 1):
        body = "".join(f'<row r="{n}">' + "".join(cell(f"{col(c)}{n}", v) for c, v in enumerate(row) if v != "") + "</row>"
                       for n, row in enumerate(rows, 1))
        z.writestr(f"xl/worksheets/sheet{i}.xml", '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/'
                   f'spreadsheetml/2006/main"><sheetData>{body}</sheetData></worksheet>')
    z.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("records")
    ap.add_argument("--config", required=True)
    ap.add_argument("--quarter", type=int, required=True, choices=[1, 2, 3, 4])
    ap.add_argument("--previous", help="the update JSON written for the previous quarter")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--strict", action="store_true", help="stop if any record in the period still has a check note")
    a = ap.parse_args()
    try:
        cfg = load_config(a.config)
    except (ValueError, KeyError, json.JSONDecodeError) as x:
        sys.exit(f"ERROR   business.json: {x}")
    recs, errors = load_records(a.records, cfg)
    for e in errors:
        print("ERROR  ", e)
    if errors:
        sys.exit(f"Not worked out: fix the {len(errors)} record(s) above in {a.records}")
    ty, cal = cfg["tax_year"], cfg["calendar_quarters"]
    ps = periods(ty, cal)
    _, start, end, deadline = ps[a.quarter - 1]
    prev_end = ps[a.quarter - 2][2] if a.quarter > 1 else None
    in_period = [r for r in recs if start <= r["_date"] <= end]
    outside = [r for r in recs if quarter_of(r["_date"], ty, cal) is None]
    checks = [r for r in in_period if (r.get("check") or "").strip()]
    previous = json.load(open(a.previous, encoding="utf-8")) if a.previous else None
    out = {"tax_year": ty, "quarter": a.quarter, "period_start": start.isoformat(), "period_end": end.isoformat(),
           "deadline": deadline.isoformat(), "calendar_quarters": cal, "categories_from": DIRECTION, "businesses": []}
    md = [f"# Making Tax Digital quarterly update {a.quarter}, tax year {ty}", "",
          f"Cumulative period: {start:%d %B %Y} to {end:%d %B %Y}. Send by **{deadline:%d %B %Y}**. "
          f"{'Calendar' if cal else 'Standard'} update periods.", "",
          "These are the figures to enter in your MTD-compatible software (or bridging software). They are cumulative: "
          "each update covers the whole tax year so far, so a correction to an earlier month is simply included.", ""]
    warnings = []
    for b in cfg["businesses"]:
        bid, typ = b["id"], b["type"]
        cats = CATEGORIES[typ]
        t = totals(recs, bid, cats, start, end)
        tp = totals(recs, bid, cats, start, prev_end) if prev_end else defaultdict(lambda: ZERO)
        income = sum((v for c, v in t.items() if cats[c][0] == "income"), ZERO)
        consolidated, why = False, ""
        if b.get("consolidated"):
            if b.get("annual_turnover") is not None:
                turnover, basis = money(b["annual_turnover"]), "annual turnover given in business.json"
            else:
                days = (min(end, max((r["_date"] for r in in_period), default=start)) - start).days + 1
                turnover, basis = (income * 365 / max(days, 1)).quantize(money(0)), f"this year's income so far, scaled to 12 months ({days} days)"
            if turnover < VAT_THRESHOLD:
                consolidated, why = True, f"consolidated expenses: turnover {fmt(turnover)} ({basis}) is under the {fmt(VAT_THRESHOLD)} VAT threshold"
            else:
                why = (f"consolidated expenses asked for, but turnover {fmt(turnover)} ({basis}) isn't under the {fmt(VAT_THRESHOLD)} VAT "
                       "threshold, so the full categories are needed")
                warnings.append(f"{b.get('name', bid)}: {why}")
        ls, lp = lines(t, cats, consolidated), lines(tp, cats, consolidated)
        name = b.get("name") or bid
        md += [f"## {name} ({typ.replace('-', ' ')})", ""] + ([why, ""] if why else [])
        md += ["| | HMRC category | Cumulative to " + f"{end:%d %b}" + " | This quarter |", "|---|---|---|---|"]
        entry = {"id": bid, "name": name, "type": typ, "consolidated": consolidated, "note": why, "lines": []}
        for (kind, label, v), (_, _, pv) in zip(ls, lp):
            if v == 0 and pv == 0 and not consolidated and kind != "income":
                continue
            md.append(f"| {kind} | {label} | {fmt(v)} | {fmt(v - pv)} |")
            entry["lines"].append({"kind": kind, "category": label, "cumulative": str(v), "this_quarter": str(v - pv)})
        exp_total = sum((v for k, _, v in ls if k == "expense"), ZERO)
        inc_total = sum((v for k, _, v in ls if k == "income"), ZERO)
        md += ["", f"Income {fmt(inc_total)}, expenses {fmt(exp_total)}"
               + (", residential finance costs reported separately (relief is given as a tax reduction, not as an expense)"
                  if typ == "uk-property" else "") + ".", ""]
        entry.update(total_income=str(inc_total), total_expenses=str(exp_total))
        if previous:
            pb = next((x for x in previous.get("businesses", []) if x["id"] == bid), None)
            if pb and a.quarter > 1:
                was = {x["category"]: money(x["cumulative"]) for x in pb["lines"]}
                now = {label: v for _, label, v in lp}
                ch = [(k, now.get(k, ZERO) - was.get(k, ZERO)) for k in dict.fromkeys(list(was) + list(now)) if now.get(k, ZERO) != was.get(k, ZERO)]
                if ch:
                    md += [f"**Changed since update {previous.get('quarter')}** (records dated up to {prev_end:%d %b} that were added or "
                           "corrected; they're included in this update's cumulative figures):", ""]
                    md += [f"- {k}: {fmt(d) if d < 0 else '+' + fmt(d)}" for k, d in ch] + [""]
                    entry["changed_since_previous"] = {k: str(d) for k, d in ch}
        out["businesses"].append(entry)
    ex = defaultdict(lambda: [0, ZERO])
    for r in in_period:
        if r["status"] != "business":
            ex[r["status"]][0] += 1
            ex[r["status"]][1] += abs(r["_amt"])
    if ex:
        md += ["## Left out of the totals", "", "| Why | Records | Amount |", "|---|---|---|"]
        md += [f"| {s} | {n} | {fmt(v)} |" for s, (n, v) in sorted(ex.items())] + [""]
    if checks:
        md += [f"## Still to confirm ({len(checks)})", "", "These records still have a check note. The totals above use the suggested "
               "category; confirm or correct each one in records.csv, clear its check, and run this again.", ""]
        md += [f"- {r['date']} {r['description'][:40]} {fmt(r['_amt'])}: {r.get('note', '')}" for r in checks[:30]] + [""]
    md += ["## Notes", "", f"- Categories from the {DIRECTION}.",
           "- No accounting or tax adjustments are needed in quarterly updates; those are made once, after the fourth update, "
           "before the tax return.", "- Every quarterly update has to be sent, even with no income or expenses."]
    md += [f"- {w}" for w in warnings]
    if outside:
        md.append(f"- {len(outside)} record(s) fall outside the {ty} tax year and are not counted.")
    os.makedirs(a.out_dir, exist_ok=True)
    base = os.path.join(a.out_dir, f"update-q{a.quarter}")
    open(base + ".md", "w", encoding="utf-8").write("\n".join(md) + "\n")
    json.dump(out, open(base + ".json", "w", encoding="utf-8"), indent=1)
    summary = [["Business", "Type", "Kind", "HMRC category", "Cumulative", "This quarter"]]
    for e in out["businesses"]:
        summary += [[e["name"], e["type"], x["kind"], x["category"], float(x["cumulative"]), float(x["this_quarter"])] for x in e["lines"]]
    rows = [["Date", "Account", "Description", "Amount", "Business", "Category", "Status", "Note"]]
    rows += [[r["date"], r.get("account", ""), r.get("description", ""), float(r["_amt"]), r.get("business", ""),
              CATEGORIES[btype(cfg, r["business"])][r["category"]][1] if r["status"] == "business" else "", r["status"], r.get("note", "")]
             for r in sorted(in_period, key=lambda r: r["_date"])]
    xlsx(base + ".xlsx", [("Summary", summary), ("Records", rows)])
    for e in out["businesses"]:
        print(f"{e['name']}: income {fmt(money(e['total_income']))}, expenses {fmt(money(e['total_expenses']))}"
              + (" (consolidated)" if e["consolidated"] else ""))
    for w in warnings:
        print("WARNING", w)
    print(f"Written {base}.md, .json and .xlsx: quarter {a.quarter} ({start} to {end}), due {deadline}")
    if checks:
        print(f"WARNING {len(checks)} record(s) in the period still have a check note (listed in the report)")
        if a.strict:
            sys.exit(1)


if __name__ == "__main__":
    main()
