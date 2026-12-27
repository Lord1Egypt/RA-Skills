#!/usr/bin/env python3
"""Check a Form 1084 someone else prepared: recompute it from the return figures and show every line that differs,
with the add-back or deduction that was missed and the corrected totals.

    python check_1084.py returns.json prepared_1084.csv [--out review]

prepared_1084.csv: the 1084 as filled in, one figure per row: line,year,amount (and optionally business). Lines
use the form's numbering (1, 2a, 3a ... 11m). Deductions may be entered positive or negative: lines the form
subtracts are read as negative either way. Put the prepared monthly figure on a row with line "monthly" (year blank).
Writes <out>.md. Standard library only.
"""
import argparse, csv, os, sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cash_flow_1084 import ZERO, analyse, d, load, money
from rules_1084 import LINES

SUBTRACT = {ln for fm, f, ln, label, sign, ref in LINES if sign < 0 and not any(
    l2 == ln and s2 > 0 for _, _, l2, _, s2, _ in LINES)} | {"8f", "10e", "11i"}
SKIP = {"8h", "10g", "11k", "11m"}   # subtotals: checked through the totals


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("returns")
    ap.add_argument("prepared")
    ap.add_argument("--out", default="review")
    a = ap.parse_args()
    try:
        data = load(a.returns)
    except (ValueError, KeyError) as e:
        sys.exit(f"ERROR   {a.returns}: {e}")
    res = analyse(data)
    if res["missing"]:
        sys.exit("NOT CHECKED: a schedule the return refers to is missing:\n" +
                 "\n".join(f for f in res["flags"] if f.startswith("MISSING")))
    mine = defaultdict(lambda: ZERO)
    items = defaultdict(list)          # (line, year) -> [(label, ref, amount)]
    for ln in res["lines"]:
        if ln["line"] in SKIP:
            continue
        mine[(ln["line"], ln["year"])] += ln["amount"]
        items[(ln["line"], ln["year"])].append((ln["label"], ln["ref"], ln["amount"], ln["source"]))
    theirs = defaultdict(lambda: ZERO)
    their_monthly = None
    for r in csv.DictReader(open(a.prepared, encoding="utf-8-sig")):
        r = {k.strip().lower(): (v or "").strip() for k, v in r.items()}
        line = r["line"].lower()
        if line == "monthly":
            their_monthly = d(r["amount"])
            continue
        if line in SKIP or not r.get("amount"):
            continue
        amt = d(r["amount"])
        if line in SUBTRACT:
            amt = -abs(amt)
        theirs[(line, int(r["year"]))] += amt
    diffs = []
    for key in sorted(set(mine) | set(theirs), key=lambda k: (k[1], k[0])):
        m, t = mine.get(key, ZERO), theirs.get(key, ZERO)
        if m != t:
            what = "; ".join(f"{lab} ({ref}) {money(amt)}" for lab, ref, amt, src in items.get(key, [])) or "nothing on the return"
            kind = ("missed" if t == 0 else "not supported by the return" if m == 0 else "different amount")
            gap = [it for it in items.get(key, []) if it[2] == m - t]
            if t != 0 and m != 0 and gap:
                kind = f"missed {gap[0][0].lower()} ({gap[0][1]})"
            diffs.append((key, t, m, kind, what))
    years = res["years"]
    their_year = {y: sum((v for (ln, yy), v in theirs.items() if yy == y), ZERO) for y in years}
    my_year = {y: sum((s["years"].get(y, ZERO) for s in res["sources"]), ZERO) for y in years}
    r = res["result"]
    md = ["# Review of a prepared Form 1084", "",
          f"{len(diffs)} line(s) differ from the figures recomputed from the returns." if diffs else
          "Every line matches the figures recomputed from the returns.", ""]
    if diffs:
        md += ["| Year | 1084 line | Prepared | Recomputed | Difference | What the return shows |", "|---|---|---|---|---|---|"]
        for (ln, y), t, m, kind, what in diffs:
            md.append(f"| {y} | {ln} | {money(t)} | {money(m)} | {money(m - t)} ({kind}) | {what} |")
        md.append("")
    md += ["| Year | Prepared total | Recomputed total |", "|---|---|---|"]
    md += [f"| {y} | {money(their_year[y])} | {money(my_year[y])} |" for y in years]
    md += ["", f"Monthly qualifying income: prepared {money(their_monthly) if their_monthly is not None else 'not given'}, "
           f"recomputed {money(r['total_monthly_settled'])}"
           + (f" (with declining sources at their most recent year: {money(r['total_if_declines_stabilized'])})"
              if r.get("declining_sources") else "") + ".", ""]
    if res["flags"]:
        md += ["Flags from the recomputation:", ""] + [f"- {f}" for f in res["flags"]] + [""]
    open(a.out + ".md", "w", encoding="utf-8").write("\n".join(md))
    for (ln, y), t, m, kind, what in diffs:
        print(f"{y} line {ln}: prepared {money(t)}, recomputed {money(m)} ({kind}): {what}")
    print("Totals: " + "; ".join(f"{y} prepared {money(their_year[y])} vs {money(my_year[y])}" for y in years))
    print(f"Monthly: prepared {money(their_monthly) if their_monthly is not None else 'not given'}, recomputed "
          f"{money(r['total_monthly_settled'])}. Written {a.out}.md")
    sys.exit(1 if diffs else 0)


if __name__ == "__main__":
    main()
