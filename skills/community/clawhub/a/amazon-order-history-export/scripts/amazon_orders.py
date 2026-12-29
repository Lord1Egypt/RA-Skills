#!/usr/bin/env python3
"""Amazon order history -> Excel and CSV: every item, every order, spending by month and year, refunds, your own
categories, and a budget-app import file.

    python amazon_orders.py "Your Orders.zip" --out amazon/
    python amazon_orders.py Retail.OrderHistory.1.csv refunds.csv --out amazon/ --from 2026-01-01 --to 2026-12-31
    python amazon_orders.py orders.zip --out amazon/ --tag "Office=printer,ink,paper,desk" --tag "Kids=lego,crayon"

Reads the "Request your data" download (Retail.OrderHistory CSVs, zipped or not), older Order History Reports and
refund or return CSVs. Options: --from/--to YYYY-MM-DD, --tz ZONE (order times are UTC in the download),
--tag "Name=word,word" (repeatable; first match on the product name wins), --site amazon.com (one store only).
Standard library only; nothing is uploaded.
"""
import argparse
import csv
import os
import re
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from amazon_read import dedupe, item_tax, item_total, mark_shared, read  # noqa: E402
from xlsx_out import write_xlsx  # noqa: E402


def zone(name):
    if not name:
        return None
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:
        sys.exit(f"Unknown time zone {name!r} (on Windows: pip install tzdata)")


def tagger(specs):
    rules = []
    for s in specs:
        name, _, words = s.partition("=")
        if not words:
            sys.exit(f"--tag needs Name=word,word (got {s!r})")
        ws = [re.escape(w.strip()) for w in words.split(",") if w.strip()]
        rules.append((name.strip(), re.compile(r"\b(?:" + "|".join(ws) + r")(?:e?s)?\b", re.I)))  # whole words, plurals

    def tag(product):
        for name, rx in rules:
            if rx.search(product or ""):
                return name
        return "Untagged" if rules else ""
    return tag


def r2(x):
    return round(x + 0.0, 2)


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows([f"{x:.2f}" if isinstance(x, float) else x for x in row] for row in rows)  # money: 2 decimals


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", default="amazon-orders")
    ap.add_argument("--from", dest="start")
    ap.add_argument("--to", dest="end")
    ap.add_argument("--tz", default="")
    ap.add_argument("--tag", action="append", default=[])
    ap.add_argument("--site", default="")
    a = ap.parse_args(argv)
    tz = zone(a.tz)
    try:
        data = read(a.inputs, tz)
    except FileNotFoundError as e:
        sys.exit(f"Not found: {e}")
    if not data["items"] and not data["refunds"]:
        print("No Amazon order rows found. Expected Retail.OrderHistory CSVs from Amazon's 'Request your data' "
              "(category 'Your Orders'), or an Order History Report. See references/getting-your-data.md.")
        if data["skipped"]:
            print("CSV files that didn't look like orders: " + ", ".join(data["skipped"][:10]))
        return 1
    items, dropped = dedupe(data["items"])
    shared = mark_shared(items)
    tag = tagger(a.tag)
    start = date.fromisoformat(a.start) if a.start else None
    end = date.fromisoformat(a.end) if a.end else None

    def keep(dt, site=""):
        if a.site and a.site.lower() not in (site or "").lower():
            return False
        d = dt.date() if dt else None
        return not ((start and (not d or d < start)) or (end and (not d or d > end)))
    items = [r for r in items if keep(r["date"], r["website"])]
    refunds = [r for r in data["refunds"] if keep(r["refund_date"] or r["date"], r["website"])]
    cancelled = [r for r in items if "cancel" in (r["status"] or "").lower()]
    spent = [r for r in items if r not in cancelled]
    os.makedirs(a.out, exist_ok=True)

    head = ["date", "order_id", "product", "asin", "quantity", "unit_price", "tax", "shipping", "discount", "total",
            "currency", "status", "ship_date", "payment", "website", "category", "tag"]
    rows = []
    for r in sorted(items, key=lambda r: (str(r["date"] or ""), r["order_id"])):
        rows.append([r["date"].date() if r["date"] else None, r["order_id"], r["product"], r["asin"], r["qty"], r["unit"],
                     item_tax(r), r["shipping"], r["discount"], item_total(r),
                     r["currency"], r["status"] or r["ship_status"], r["ship_date"].date() if r["ship_date"] else None,
                     r["payment"], r["website"], r["category"], tag(r["product"])])
    write_csv(os.path.join(a.out, "amazon-items.csv"), head, [[x.isoformat() if isinstance(x, date) else x for x in row] for row in rows])

    refund_by_order = {}
    for f in refunds:
        refund_by_order[f["order_id"]] = refund_by_order.get(f["order_id"], 0) + abs(f["refund"] or 0)
    orders = {}
    for r in spent:
        o = orders.setdefault(r["order_id"], {"date": r["date"], "products": [], "total": 0.0, "currency": r["currency"],
                                              "items": 0, "website": r["website"]})
        o["products"].append(r["product"])
        o["total"] += item_total(r)
        o["items"] += r["qty"]
        if r["date"] and (not o["date"] or r["date"] < o["date"]):
            o["date"] = r["date"]
    orows = []
    for oid, o in sorted(orders.items(), key=lambda kv: (str(kv[1]["date"] or ""), kv[0])):
        ref = r2(refund_by_order.get(oid, 0))
        orows.append([o["date"].date() if o["date"] else None, oid, o["items"], " | ".join(o["products"])[:500], r2(o["total"]),
                      ref, r2(o["total"] - ref), o["currency"], o["website"]])
    ohead = ["date", "order_id", "items", "products", "total", "refunded", "net", "currency", "website"]
    write_csv(os.path.join(a.out, "amazon-orders.csv"), ohead, [[x.isoformat() if isinstance(x, date) else x for x in row] for row in orows])

    by_month, by_year, by_tag = {}, {}, {}
    for r in spent:
        if not r["date"]:
            continue
        cur = r["currency"] or "?"
        t = item_total(r)
        for d, k in ((by_month, (r["date"].strftime("%Y-%m"), cur)), (by_year, (r["date"].year, cur))):
            e = d.setdefault(k, [0.0, set(), 0])
            e[0] += t
            e[1].add(r["order_id"])
            e[2] += r["qty"]
        if a.tag:
            k = (tag(r["product"]), cur)
            by_tag[k] = by_tag.get(k, 0.0) + t
    main_cur = max({r["currency"] for r in spent if r["currency"]} or {"?"},
                   key=lambda c: sum(1 for r in spent if r["currency"] == c))
    ref_year = {}
    for f in refunds:
        d = f["refund_date"] or f["date"]
        k = (d.year if d else 0, f["currency"] or main_cur)
        ref_year[k] = ref_year.get(k, 0.0) + abs(f["refund"] or 0)
    mrows = [[m, c, r2(v[0]), len(v[1]), v[2]] for (m, c), v in sorted(by_month.items())]
    yrows = []
    for y, c in sorted(set(by_year) | set(ref_year), key=lambda k: (k[0], k[1])):
        v = by_year.get((y, c), [0.0, set(), 0])
        f = ref_year.get((y, c), 0.0)
        yrows.append([y or "no date", c, r2(v[0]), len(v[1]), v[2], r2(f), r2(v[0] - f)])
    write_csv(os.path.join(a.out, "spending-by-month.csv"), ["month", "currency", "spent", "orders", "items"], mrows)
    write_csv(os.path.join(a.out, "spending-by-year.csv"), ["year", "currency", "spent", "orders", "items", "refunded", "net"], yrows)

    budget = {}  # currency -> rows: a budget app account holds one currency
    for row in orows:
        budget.setdefault(row[7], []).append([row[0].isoformat() if row[0] else "", "Amazon", f"Order {row[1]}: {row[3][:120]}", f"{row[4]:.2f}", ""])
    for f in refunds:
        d = f["refund_date"] or f["date"]
        budget.setdefault(f["currency"] or main_cur, []).append([d.date().isoformat() if d else "", "Amazon", f"Refund for order {f['order_id']}",
                                                                 "", f"{abs(f['refund'] or 0):.2f}"])
    for c, b in budget.items():
        write_csv(os.path.join(a.out, "budget-import.csv" if len(budget) == 1 else f"budget-import-{c or 'unknown'}.csv"),
                  ["Date", "Payee", "Memo", "Outflow", "Inflow"], sorted(b, key=lambda x: x[0]))

    sheets = [("Items", head, rows, {"date": [0, 12], "money": [5, 6, 7, 8, 9]}),
              ("Orders", ohead, orows, {"date": [0], "money": [4, 5, 6]}),
              ("By month", ["month", "currency", "spent", "orders", "items"], mrows, {"money": [2]}),
              ("By year", ["year", "currency", "spent", "orders", "items", "refunded", "net"], yrows, {"money": [2, 5, 6]})]
    if refunds:
        frows = [[(f["refund_date"] or f["date"]).date() if (f["refund_date"] or f["date"]) else None, f["order_id"],
                  abs(f["refund"] or 0), f["currency"], f["status"]] for f in refunds]
        sheets.append(("Refunds", ["date", "order_id", "refunded", "currency", "status"], frows, {"date": [0], "money": [2]}))
    if a.tag:
        trows = [[t, c, r2(v)] for (t, c), v in sorted(by_tag.items(), key=lambda kv: -kv[1])]
        sheets.append(("Tags", ["tag", "currency", "spent"], trows, {"money": [2]}))
        write_csv(os.path.join(a.out, "spending-by-tag.csv"), ["tag", "currency", "spent"], trows)
    write_xlsx(os.path.join(a.out, "amazon-orders.xlsx"), sheets)

    L = ["# Amazon order history report", ""]
    L += [f"- {n}: {k}, {c} rows" for n, k, c in data["files"]]
    if data["skipped"]:
        L.append(f"- Not order files (ignored): {', '.join(sorted(set(data['skipped']))[:12])}")
    if data["digital"]:
        L.append(f"- Digital orders (Kindle, apps, video; not read, not in the totals): {', '.join(sorted(set(data['digital']))[:12])}")
    L += ["", f"Items: {len(items)} in {len({r['order_id'] for r in items})} orders"
          + (f", from {min(r['date'] for r in items if r['date']):%d %b %Y} to {max(r['date'] for r in items if r['date']):%d %b %Y}"
             if any(r["date"] for r in items) else ""), ""]
    if yrows:
        L += ["| Year | Currency | Spent | Orders | Items | Refunded | Net |", "|---|---|---|---|---|---|---|"]
        L += [f"| {y} | {c} | {s:,.2f} | {o} | {i} | {f:,.2f} | {n:,.2f} |" for y, c, s, o, i, f, n in yrows]
        L.append("")
    if a.tag and by_tag:
        L += ["## By tag", ""] + [f"- {t} ({c}): {v:,.2f}" for (t, c), v in sorted(by_tag.items(), key=lambda kv: -kv[1])] + [""]
    top = {}
    for r in spent:
        top[(r["product"], r["currency"])] = top.get((r["product"], r["currency"]), 0.0) + item_total(r)
    if top:
        L += ["## Biggest spends by product", ""]
        L += [f"- {p[:90]}: {c} {v:,.2f}" for (p, c), v in sorted(top.items(), key=lambda kv: -kv[1])[:10]] + [""]
    notes = []
    if cancelled:
        notes.append(f"{len(cancelled)} cancelled item{' is' if len(cancelled) == 1 else 's are'} listed but left out of spending.")
    if dropped:
        notes.append(f"{dropped} row{' was' if dropped == 1 else 's were'} repeated across overlapping files and counted once.")
    if len({r['currency'] for r in spent if r['currency']}) > 1:
        notes.append("More than one currency: totals are kept per currency, never added together.")
    miss = sum(1 for r in items if r["total"] is None)
    if miss:
        notes.append(f"{miss} item{' has' if miss == 1 else 's have'} no total in the file; built from price, tax, shipping and discount.")
    if shared:
        notes.append(f"{shared} item{' has' if shared == 1 else 's have'} no total and share{'s' if shared == 1 else ''} a shipment with other items: "
                     "built from unit price and unit tax x quantity, as Amazon's subtotal there is for the whole shipment.")
    if len(budget) > 1:
        notes.append("Budget import: one file per currency (" + ", ".join(f"budget-import-{c or 'unknown'}.csv" for c in sorted(budget)) + ").")
    if not refunds:
        notes.append("No refund or return file was given, so refunds are 0. Amazon's download has them in a separate CSV.")
    else:
        notes.append("Refunds are matched per order and counted in the year they were paid, so a later year's net can be low "
                     "or negative. Return requests without a refund amount (CustomerReturns) aren't counted.")
    L += ["## Notes", ""] + [f"- {n}" for n in notes] + ["- Totals are Amazon's figures per item. A card statement shows charges "
                                                         "per shipment, so its amounts can differ from order totals."]
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
