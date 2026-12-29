#!/usr/bin/env python3
"""Turn PayPal, Stripe, Shopify Payments and Square exports into bank-statement files for Xero and QuickBooks, with
fees split from sales, so the processor can be reconciled like a bank account and the payouts match the bank.

    python payouts.py Download.CSV --out books/                       # PayPal Activity Download
    python payouts.py balance_history.csv --out books/ --to xero --date-out dmy
    python payouts.py payment_transactions_export.csv --out books/ --style net

Writes one file set per processor and currency: <proc>-<CUR>-xero.csv, <proc>-<CUR>-quickbooks.csv,
<proc>-<CUR>-ledger.csv (every field), and payouts-report.md (monthly sales, refunds, fees and payouts; each payout
checked against its transactions; anything skipped). Standard library only; nothing is uploaded.
"""
import argparse
import csv
import os
import sys
from collections import defaultdict
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from processor_read import read_processor  # noqa: E402

LABEL = {"sale": "Sale", "refund": "Refund", "payout": "Payout to bank", "fee": "Fee", "dispute": "Dispute / chargeback",
         "adjustment": "Adjustment", "conversion": "Currency conversion", "purchase": "Payment sent", "hold": "Hold / reserve",
         "transfer": "Transfer", "other": "Other"}


def fmt(d, order):
    return d.strftime("%d/%m/%Y" if order == "dmy" else "%m/%d/%Y")


def lines_for(r, proc, style):
    """Statement lines for one transaction: gross and fee apart (split) or net (net)."""
    ref = r["ref"]
    who = r["name"] or proc
    what = LABEL[r["kind"]] + (f" {ref}" if ref else "")
    if r["kind"] == "payout":
        return [(r["net"], f"{proc} payout", f"{proc} payout to bank" + (f" {r['payout_id'] or ref}" if (r["payout_id"] or ref) else ""), ref)]
    if r["kind"] == "fee" and not r["gross"]:
        return [(r["net"], proc, f"{proc} fee" + (f" {ref}" if ref else ""), ref)]
    if style == "net" or not r["fee"]:
        return [(r["net"], who, what, ref)]
    return [(r["gross"], who, what, ref), (r["fee"], proc, f"{proc} fee for {ref or who}", ref)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("exports", nargs="+")
    ap.add_argument("--out", default="payouts")
    ap.add_argument("--to", default="xero,quickbooks,ledger")
    ap.add_argument("--style", choices=["split", "net"], default="split")
    ap.add_argument("--date-format", choices=["dmy", "mdy", "ymd"], help="how dates are written in the export (default: worked out)")
    ap.add_argument("--date-out", choices=["dmy", "mdy"], help="date order for Xero/QuickBooks files (default: as the export)")
    ap.add_argument("--currency", default="USD", help="currency for exports that don't name one (Square)")
    ap.add_argument("--from", dest="start")
    ap.add_argument("--to-date", dest="end")
    a = ap.parse_args(argv)
    fm = {x.strip() for x in a.to.split(",")}
    groups = defaultdict(list)  # (proc, currency) -> rows
    notes, skipped_all = [], []
    order_seen = None
    for p in a.exports:
        if not os.path.exists(p):
            sys.exit(f"not found: {p}")
        try:
            proc, rows, skipped, (order, guessed) = read_processor(p, a.date_format)
        except ValueError as e:
            sys.exit(f"{p}: {e}")
        order_seen = order_seen or order
        if guessed:
            notes.append(f"{os.path.basename(p)}: no day above 12, so dates were read as month/day (US); rerun with "
                         "--date-format dmy if the account is outside the US")
        skipped_all += [f"{os.path.basename(p)} {s}" for s in skipped]
        # Shopify (and Stripe activity exports) list payouts only as a payout id on each transaction: add them
        if not any(r["kind"] == "payout" for r in rows) and any(r["payout_id"] for r in rows):
            first_day = min(r["date"] for r in rows)
            by = defaultdict(list)
            for r in rows:
                if r["payout_id"] and r.get("payout_status") not in ("pending", "in_transit", "scheduled"):
                    by[(r["payout_id"], r["currency"])].append(r)
            for (pid, cur), rs in by.items():
                pdate = max((r["payout_date"] for r in rs if r["payout_date"]), default=max(r["date"] for r in rs))
                rows.append({"date": pdate, "kind": "payout", "gross": -round(sum(r["net"] for r in rs), 2), "fee": 0.0,
                             "net": -round(sum(r["net"] for r in rs), 2), "currency": cur, "name": proc, "ref": pid,
                             "payout_id": pid, "payout_date": pdate, "raw_type": "payout (from payout id)", "line": 0, "balance": None,
                             "partial": min(r["date"] for r in rs) <= first_day + timedelta(days=7)})
            notes.append(f"{os.path.basename(p)}: payouts built from the payout id on each transaction ({len(by)} payouts); "
                         "pending transactions aren't in a payout yet")
        if any(not r["currency"] for r in rows):
            notes.append(f"{os.path.basename(p)}: no currency column; {a.currency} assumed (set --currency)")
        for r in rows:
            if (a.start and r["date"].isoformat() < a.start) or (a.end and r["date"].isoformat() > a.end):
                continue
            groups[(proc, r["currency"] or a.currency.upper())].append(r)
    if not groups:
        print("No transactions found.")
        return 1
    dout = a.date_out or ("dmy" if order_seen == "dmy" else "mdy")
    os.makedirs(a.out, exist_ok=True)
    rep = ["# Payment processor report", "",
           f"Style: {'gross sales and fees on separate lines' if a.style == 'split' else 'one net line per transaction'}. "
           f"Each file's lines add up to the change in the processor balance, so in Xero or QuickBooks set the processor up as "
           f"its own bank account and record payouts as transfers to the real bank account.", ""]
    for (proc, cur), rows in sorted(groups.items()):
        rows.sort(key=lambda r: (r["date"], r["line"]))
        stem = os.path.join(a.out, f"{proc.lower()}-{cur}")
        stmt = []
        for r in rows:
            for amt, payee, desc, ref in lines_for(r, proc, a.style):
                if abs(amt) >= 0.005:
                    stmt.append((r["date"], round(amt, 2), payee, desc, ref))
        if "xero" in fm:
            with open(stem + "-xero.csv", "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["Date", "Amount", "Payee", "Description", "Reference"])
                w.writerows([fmt(d, dout), f"{amt:.2f}", payee[:50], desc, ref] for d, amt, payee, desc, ref in stmt)
        if "quickbooks" in fm:
            with open(stem + "-quickbooks.csv", "w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["Date", "Description", "Amount"])
                w.writerows([fmt(d, dout), f"{payee}: {desc}" if payee not in desc else desc, f"{amt:.2f}"] for d, amt, payee, desc, ref in stmt)
        if "ledger" in fm:
            with open(stem + "-ledger.csv", "w", encoding="utf-8-sig", newline="") as f:
                w = csv.writer(f)
                w.writerow(["date", "kind", "type_in_export", "name", "reference", "gross", "fee", "net", "currency", "payout_id", "payout_date", "export_line"])
                for r in rows:
                    w.writerow([r["date"].isoformat(), r["kind"], r["raw_type"], r["name"], r["ref"], f"{r['gross']:.2f}", f"{r['fee']:.2f}",
                                f"{r['net']:.2f}", cur, r["payout_id"], r["payout_date"].isoformat() if r["payout_date"] else "", r["line"]])
        # monthly summary
        mon = defaultdict(lambda: defaultdict(float))
        for r in rows:
            m = r["date"].strftime("%Y-%m")
            k = r["kind"]
            if k == "sale":
                mon[m]["sales"] += r["gross"]
            elif k == "refund":
                mon[m]["refunds"] += r["gross"]
            elif k == "payout":
                mon[m]["payouts"] += r["net"]
            elif k == "dispute":
                mon[m]["disputes"] += r["gross"]
            elif k not in ("fee",):
                mon[m]["other"] += r["gross"]
            mon[m]["fees"] += r["fee"] + (r["net"] if k == "fee" and not r["gross"] else (r["gross"] if k == "fee" else 0))
            mon[m]["net_change"] += r["net"]
        total = sum(amt for _, amt, *_ in stmt)
        rep += [f"## {proc} ({cur})", "", f"{len(rows)} transactions, {rows[0]['date']} to {rows[-1]['date']}; {len(stmt)} statement lines "
                f"adding up to {total:,.2f} (the change in the {proc} balance).", "",
                "| Month | Sales | Refunds | Fees | Disputes | Other | Payouts | Balance change |", "|---|---|---|---|---|---|---|---|"]
        for m in sorted(mon):
            g = mon[m]
            rep.append(f"| {m} | {g['sales']:,.2f} | {g['refunds']:,.2f} | {g['fees']:,.2f} | {g['disputes']:,.2f} | {g['other']:,.2f} | "
                       f"{g['payouts']:,.2f} | {g['net_change']:,.2f} |")
        bal = [r for r in rows if r.get("balance") is not None]
        if len(bal) >= 2:
            breaks = [r for prev, r in zip(bal, bal[1:]) if abs(prev["balance"] + r["net"] - r["balance"]) > 0.015]
            rep += ["", f"Running balance: {len(breaks)} break(s)" + (" (missing or out-of-order lines around: " +
                    ", ".join(f"line {r['line']}" for r in breaks[:5]) + ")" if breaks else "; every line adds up.")]
        payouts = [r for r in rows if r["kind"] == "payout" and r["payout_id"]]
        if payouts:
            rep += ["", "| Payout | Date | Amount to bank | Transactions in it |", "|---|---|---|---|"]
            for po in payouts:
                inside = [r for r in rows if r["payout_id"] == po["payout_id"] and r is not po and r["kind"] != "payout"]
                s = round(sum(r["net"] for r in inside), 2)
                flag = "" if abs(s + po["net"]) < 0.005 else f" **(transactions add up to {s:,.2f})**"
                if po.get("partial"):
                    flag += " **(may include sales from before this export: check against the bank deposit)**"
                rep.append(f"| {po['payout_id']} | {po['date']} | {-po['net']:,.2f} | {len(inside)}{flag} |")
        conv = [r for r in rows if r["kind"] == "conversion"]
        if conv:
            rep += ["", f"{len(conv)} currency conversion line(s): each currency has its own file, so record the pair as a transfer "
                    "between the two currency accounts."]
        holds = [r for r in rows if r["kind"] == "hold"]
        if holds:
            rep += ["", f"{len(holds)} hold or reserve line(s) move money in and out of the available balance; they net to "
                    f"{sum(r['net'] for r in holds):,.2f}."]
        rep.append("")
    if notes or skipped_all:
        rep += ["## Notes", ""] + [f"- {n}" for n in notes] + [f"- skipped {s}" for s in skipped_all[:200]]
    rep += ["", "Check one month against the processor's own statement before importing a whole year."]
    open(os.path.join(a.out, "payouts-report.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    for (proc, cur), rows in sorted(groups.items()):
        print(f"{proc} {cur}: {len(rows)} transactions -> {a.out}/{proc.lower()}-{cur}-*.csv")
    if skipped_all:
        print(f"{len(skipped_all)} line(s) skipped or flagged; see payouts-report.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
