#!/usr/bin/env python3
"""Check a letter-of-credit presentation for discrepancies.

    python lc_check.py presentation.json [--out report.json]

Input: references/fields.md (prepare_presentation.py normalises values copied as printed).
Exact checks only; rules cited by UCP 600 / ISBP 821 article. Decision support.
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # sibling modules
from lc_checks import ISSUES, PASSED, port_ok, check_required_docs, check_timing, check_invoice, check_transport, check_insurance, check_origin_and_others, check_consistency  # noqa: E402,F401






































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
