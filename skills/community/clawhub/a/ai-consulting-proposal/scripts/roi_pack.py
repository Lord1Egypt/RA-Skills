#!/usr/bin/env python3
"""Check a pain ledger and print the ROI summary for an AI consulting proposal.

Usage:
  roi_pack.py check   ledger.json [--rate 0.30]
  roi_pack.py summary ledger.json [--rate 0.30]

Standard library only. Exit 0 = ledger is clean, 1 = errors, 2 = bad usage.
"""
import json
import sys

BUCKETS = ("make_money", "improve_quality", "save_time")
BASES = ("client_stated", "derived", "assumption")
DEFAULT_RATE = 0.30
VAGUE = ("works well", "work well", "good ux", "user friendly", "user-friendly",
         "easy to use", "is intuitive", "looks good", "as expected", "is robust")


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def validate(ledger, rate=DEFAULT_RATE):
    """Return a list of error strings. Empty means clean."""
    errs = []
    if not isinstance(ledger, dict):
        return ["ledger must be a JSON object"]
    if not _num(rate) or not 0 < rate < 1:
        errs.append("rate must be between 0 and 1 (e.g. 0.30)")
    pains = ledger.get("pains")
    if not isinstance(pains, list) or not pains:
        return errs + ["pains must be a non-empty list"]
    ids = set()
    for i, p in enumerate(pains):
        tag = "pain %s" % (p.get("id", i) if isinstance(p, dict) else i)
        if not isinstance(p, dict):
            errs.append("%s: must be an object" % tag)
            continue
        pid = p.get("id")
        if not isinstance(pid, str) or not pid.strip():
            errs.append("%s: id is required" % tag)
        elif pid in ids:
            errs.append("%s: duplicate id" % tag)
        else:
            ids.add(pid)
        if p.get("bucket") not in BUCKETS:
            errs.append("%s: bucket must be one of %s" % (tag, ", ".join(BUCKETS)))
        v = p.get("annual_value")
        if not _num(v) or v <= 0:
            errs.append("%s: annual_value must be a number above 0" % tag)
        basis = p.get("basis")
        if basis not in BASES:
            errs.append("%s: basis must be one of %s" % (tag, ", ".join(BASES)))
        if basis in ("client_stated", "derived"):
            for f in ("quote", "speaker"):
                if not str(p.get(f, "")).strip():
                    errs.append("%s: %s is required for a %s figure (no quote, no number)" % (tag, f, basis))
        if basis == "derived" and not str(p.get("formula", "")).strip():
            errs.append("%s: formula is required for a derived figure" % tag)
        if basis == "assumption" and not str(p.get("note", "")).strip():
            errs.append("%s: note is required for an assumption (say what is guessed)" % tag)
    yf = ledger.get("year1_factor", 1.0)
    if not _num(yf) or not 0 < yf <= 1.5:
        errs.append("year1_factor must be a number above 0 and at most 1.5 (1.0 = full annual ROI lands in year 1)")
    unq = ledger.get("unquantified")
    if not isinstance(unq, list):
        errs.append("unquantified must be a list (use [] if nothing, and say so in the proposal)")
    feats = ledger.get("features", [])
    if not isinstance(feats, list):
        errs.append("features must be a list")
        feats = []
    for i, f in enumerate(feats):
        tag = "feature %s" % (f.get("name", i) if isinstance(f, dict) else i)
        if not isinstance(f, dict):
            errs.append("%s: must be an object" % tag)
            continue
        if not str(f.get("name", "")).strip():
            errs.append("%s: name is required" % tag)
        dw = str(f.get("done_when", "")).strip()
        if not dw:
            errs.append('%s: done_when is required (one checkable sentence)' % tag)
        elif len(dw.split()) < 6:
            errs.append("%s: done_when is too short to be a test (name the thing, the amount and how it is checked)" % tag)
        elif any(v in dw.lower() for v in VAGUE):
            errs.append("%s: done_when is vague; say what a person would measure or see" % tag)
        d = f.get("days_to_roi")
        if not _num(d) or d < 0:
            errs.append("%s: days_to_roi must be a number, 0 or more" % tag)
        refs = f.get("pain_ids")
        if not isinstance(refs, list) or not refs:
            errs.append("%s: pain_ids must list at least one pain id" % tag)
        else:
            for r in refs:
                if r not in ids:
                    errs.append("%s: pain_ids has unknown id %r" % (tag, r))
    return errs


def compute(ledger, rate=DEFAULT_RATE):
    """Numbers for a clean ledger. Assumptions never enter the headline."""
    totals = {b: 0.0 for b in BUCKETS}
    assumed = {b: 0.0 for b in BUCKETS}
    for p in ledger["pains"]:
        (assumed if p["basis"] == "assumption" else totals)[p["bucket"]] += p["annual_value"]
    headline = sum(totals.values())
    shares = {b: (totals[b] / headline * 100 if headline else 0.0) for b in BUCKETS}
    factor = ledger.get("year1_factor", 1.0)
    year1 = headline * factor
    price = year1 * rate
    order = sorted(ledger.get("features", []), key=lambda f: (f["days_to_roi"], f["name"]))
    return {
        "totals": totals,
        "assumed": assumed,
        "headline": headline,
        "shares": shares,
        "year1_factor": factor,
        "year1_return": year1,
        "rate": rate,
        "price": price,
        "payback_months": (price / (year1 / 12) if year1 else None),
        "build_order": order,
    }


def _usd(x):
    return "${:,.0f}".format(x)


def render(ledger, c):
    out = []
    client = ledger.get("client", "the client")
    out.append("# ROI summary: %s" % client)
    out.append("")
    out.append("Headline annual ROI (quoted or derived pains only): **%s**" % _usd(c["headline"]))
    out.append("")
    out.append("| Bucket | Annual value | Share |")
    out.append("| --- | ---: | ---: |")
    for b in BUCKETS:
        out.append("| %s | %s | %.0f%% |" % (b.replace("_", " "), _usd(c["totals"][b]), c["shares"][b]))
    if any(c["assumed"].values()):
        out.append("")
        out.append("Assumptions, kept out of the headline: %s" % ", ".join(
            "%s %s" % (b.replace("_", " "), _usd(v)) for b, v in c["assumed"].items() if v))
    out.append("")
    out.append("Year 1 return: %s (headline x %.2f)" % (_usd(c["year1_return"]), c["year1_factor"]))
    out.append("Implementation price: %s = %.0f%% of year 1 return" % (_usd(c["price"]), c["rate"] * 100))
    if c["payback_months"] is not None:
        out.append("Payback on the fee: %.1f months of the year 1 return" % c["payback_months"])
    out.append("")
    if c["build_order"]:
        out.append("Build order (fastest return first):")
        for n, f in enumerate(c["build_order"], 1):
            out.append("%d. %s (%s days to first return). Done when: %s" % (n, f["name"], f["days_to_roi"], f["done_when"]))
        out.append("")
    unq = ledger.get("unquantified") or []
    out.append("Not quantified (say so in the proposal): %s" % ("; ".join(unq) if unq else "nothing listed"))
    return "\n".join(out)


def main(argv):
    args = list(argv[1:])
    rate = DEFAULT_RATE
    if "--rate" in args:
        i = args.index("--rate")
        try:
            rate = float(args[i + 1])
        except (IndexError, ValueError):
            print("--rate needs a number like 0.30", file=sys.stderr)
            return 2
        del args[i:i + 2]
    if len(args) != 2 or args[0] not in ("check", "summary"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        with open(args[1], encoding="utf-8") as fh:
            ledger = json.load(fh)
    except (OSError, ValueError) as e:
        print("cannot read ledger: %s" % e, file=sys.stderr)
        return 1
    errs = validate(ledger, rate)
    if errs:
        for e in errs:
            print("FAIL  " + e)
        print("%d error(s)" % len(errs))
        return 1
    if args[0] == "check":
        print("OK  %d pains, %d features" % (len(ledger["pains"]), len(ledger.get("features", []))))
        return 0
    print(render(ledger, compute(ledger, rate)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
