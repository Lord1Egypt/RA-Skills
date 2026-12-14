#!/usr/bin/env python3
"""Red flags and metrics tables from underwriting.json (underwrite.py), for the underwriting memo.

    python report.py underwriting.json [--out metrics.md]

Adds "flags" to underwriting.json and writes the Markdown tables the memo is built on. Thresholds are
explained in references/red-flags.md. Refuses to run while review items are undecided. Standard library only.
"""
import argparse, json, statistics as st, sys
from collections import Counter


def flags(data, tx, groups, m):
    """data needs 'accounts'; tx are classified transactions; m the metrics."""
    F = []
    add = lambda sev, what, ev: F.append({"severity": sev, "flag": what, "evidence": ev})
    for a in data["accounts"]:
        if a["balance_breaks"]:
            b = a["balance_breaks"][0]
            add("high", "running balance doesn't add up (missing rows, edits or misread values)", f"{a['account']}: {len(a['balance_breaks'])} break(s), first on {b['date']} (row {b['row']}): expected {b['expected']}, shown {b['shown']}")
    for r in m["monthly"]:
        if r["nsf"] >= 3:
            add("high", "3+ returned or unpaid items in a month", f"{r['month']}: {r['nsf']}")
    nsf = sum(r["nsf"] for r in m["monthly"])
    if 0 < nsf and not any(f["flag"].startswith("3+") for f in F):
        add("medium", "returned or unpaid items", f"{nsf} in the period")
    if (m.get("negative_days") or 0) >= 5:
        add("high" if m["negative_days"] >= 15 else "medium", "days with a negative combined balance", f"{m['negative_days']} days")
    debt = [d for d in m["active_debt_positions"] if d["frequency"] in ("daily", "weekly")]  # advances, not term loans
    if len(debt) >= 2:
        ov = [(a, b) for i, a in enumerate(debt) for b in debt[i + 1:] if a["first"] <= b["last"] and b["first"] <= a["last"]]
        if ov:
            add("high", "stacking: overlapping daily or weekly advances", "; ".join(f"{a['payee']} ({a['frequency']} {a['amount']}) and {b['payee']} ({b['frequency']} {b['amount']})" for a, b in ov[:3]))
    for t in tx:
        if t["category"] == "loan_proceeds" and any(p["first"] < t["date"] <= p["last"] for p in debt):
            add("high", "new funding received while an existing advance was being repaid", f"{t['date']} {t['description']} {t['amount']}")
    rv = [r["revenue"] for r in m["monthly"]]
    if len(rv) >= 3 and rv[-1] < 0.7 * st.mean(rv[:-1]):
        add("high", "latest full month's revenue more than 30% below the earlier average", f"{m['monthly'][-1]['month']}: {rv[-1]} vs {round(st.mean(rv[:-1]), 2)}")
    elif (m.get("revenue_trend") or 0) <= -0.2:
        add("medium", "revenue down 20%+ (last 3 months vs first 3)", f"{m['revenue_trend']:+.0%}")
    hb = m.get("holdback_existing") or 0
    if hb > 0.15:
        add("high" if hb > 0.25 else "medium", "current debt service is a large share of revenue", f"{hb:.0%} of average monthly revenue (run-rate {m['current_monthly_debt_service']:,.2f}/month)")
    if m["top_payers"] and m["top_payers"][0]["share"] > 0.4 and not m["top_payers"][0]["payer"].startswith("("):
        add("high" if m["top_payers"][0]["share"] > 0.6 else "medium", "revenue concentrated in one payer", f"{m['top_payers'][0]['payer']}: {m['top_payers'][0]['share']:.0%}")
    if m["cash_share"] > 0.3:
        add("medium", "high share of cash deposits", f"{m['cash_share']:.0%} of revenue")
    gam = [t for t in tx if t["category"] == "gambling"]
    if gam:
        add("medium", "gambling transactions", f"{len(gam)} totalling {round(-sum(t['amount'] for t in gam), 2)}")
    od = sum(r["owner_draws"] for r in m["monthly"]); rv_t = sum(rv) or 1
    if od / rv_t > 0.3:
        add("medium", "owner draws above 30% of revenue", f"{od / rv_t:.0%}")
    dup = Counter((t["account"], t["date"], t["amount"], t["description"]) for t in tx)
    d2 = [k for k, n in dup.items() if n > 1 and abs(k[2]) >= 100]
    if d2:
        add("low", "possible duplicate rows", f"{len(d2)} sets, e.g. {d2[0][1]} {d2[0][3]} {d2[0][2]}")
    if len(m["full_months"]) < 3:
        add("medium", "fewer than three full months of statements", ", ".join(m["full_months"]) or "none")
    order = {"high": 0, "medium": 1, "low": 2}
    return sorted(F, key=lambda f: order[f["severity"]])


def memo(r):
    m, L = r["metrics"], []
    L += [f"## Statement analysis {m['period'][0]} to {m['period'][1]}", "",
          "| Month | Deposits | Revenue | Revenue days | Debt service | Operating out | Owner draws | Returned/NSF | OD fees | Avg daily bal | Min bal | Neg days |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {x['month']} | {x['deposits']:,.2f} | {x['revenue']:,.2f} | {x['revenue_days']} | {x['debt_service']:,.2f} | {x['operating_out']:,.2f} | {x['owner_draws']:,.2f} | {x['nsf']} | {x['overdraft_fees']} | {x['avg_daily_balance'] if x['avg_daily_balance'] is not None else 'n/a'} | {x['min_balance'] if x['min_balance'] is not None else 'n/a'} | {x['negative_days'] if x['negative_days'] is not None else 'n/a'} |" for x in m["monthly"]]
    L += ["", f"Average monthly revenue {m['avg_monthly_revenue']:,.2f}; current debt service run-rate {m['current_monthly_debt_service']:,.2f}/month"
          + (f" ({m['holdback_existing']:.0%} of revenue)" if "holdback_existing" in m else "") + f" (period average {m['avg_monthly_debt_service']:,.2f}); "
          f"cash flow before debt {m.get('cash_flow_before_debt', 'n/a')}" + (f"; coverage {m['coverage_existing']}x" if m.get("coverage_existing") else "")]
    if "proposed" in m:
        p = m["proposed"]
        L += [f"Proposed {p['frequency']} payment {p['payment']}: {p['monthly']:,.2f}/month; holdback with it {p['holdback_with_proposed']:.0%}; coverage {p['coverage_with_proposed']}x"]
    L += ["", "**Debt positions:** " + ("; ".join(f"{d['payee']} {d['frequency']} {d['amount']} ({d['first']} to {d['last']})" for d in m["active_debt_positions"]) or "none detected")]
    L += ["**Top payers:** " + "; ".join(f"{p['payer']} {p['share']:.0%}" for p in m["top_payers"])]
    L += ["", "| Severity | Red flag | Evidence |", "|---|---|---|"] + [f"| {f['severity'].upper()} | {f['flag']} | {f['evidence']} |" for f in r["flags"]]
    open_q = [q for q in r["review_queue"] if not q["decided"]]
    L += ["", f"**Review queue:** {len(r['review_queue'])} item(s), {len(open_q)} undecided"]
    L += [f"- {q['id']} " + (f"{q['date']} {q['account']} {q['amount']:,.2f} \"{q['description']}\"" if not q.get("recurring") else f"{q['payee']} {q['frequency']} {q['amount']} x{q['count']}") + f": {q['why']}" for q in open_q[:40]]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("underwriting"); ap.add_argument("--out", default="metrics.md")
    a = ap.parse_args()
    r = json.load(open(a.underwriting, encoding="utf-8"))
    open_q = [q["id"] for q in r["review_queue"] if not q["decided"]]
    if open_q or r.get("decision_errors"):
        sys.exit("Not ready: " + (f"undecided review items {', '.join(open_q)}" if open_q else "") + (f" decision errors {r['decision_errors']}" if r.get("decision_errors") else "")
                 + ". Decide them and re-run underwrite.py --decisions --strict first.")
    r["flags"] = flags(r, r["transactions"], r["recurring_groups"], r["metrics"])
    json.dump(r, open(a.underwriting, "w", encoding="utf-8"), indent=1)
    md = memo(r)
    open(a.out, "w", encoding="utf-8").write(md)
    print(md)


if __name__ == "__main__":
    main()
