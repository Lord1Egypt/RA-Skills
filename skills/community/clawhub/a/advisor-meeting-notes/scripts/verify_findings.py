#!/usr/bin/env python3
"""Verify an agent's review of a transcript against the checklist before anything is written up.

    python verify_findings.py findings.json scan.json [--checklist references/checklists/<pack>.md]

The checklist defaults to the one scan.json was made with (else wealth-advice). findings.json:
{"findings": [{"category": "promissory", "turn": 6, "quote": "it basically can't fail", "severity": "high",
               "explanation": "..."}],
 "cleared": {"off_channel": "no mention of other channels", ...},
 "required": {"mini_miranda": {"status": "met", "turn": 1, "quote": "this is an attempt to collect a debt"},
              "debt_advice_signpost": {"status": "missing", "reason": "customer in hardship; no signposting"},
              "dispute_rights": {"status": "not_applicable", "reason": "no dispute raised"}},
 "scan_flags_dismissed": {"3": "client asked a question; advisor's answer was compliant"}}

Checks: every quote appears verbatim (case/spacing-insensitive) in the cited turn; every "must not happen"
category is reported or cleared with a reason; every "must happen" item is met (with a verified quote from the
staff member), missing or not applicable (with a reason); every keyword-scan flag is covered by a finding (same turn, or for something the
customer said, the next three turns) or dismissed. Exit code 1 if anything fails. Standard library only.
"""
import json, os, re, sys

DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "checklists", "wealth-advice.md")
BUILTIN = ["promissory", "projection", "off_channel", "pressure", "discretion", "outside_business", "confidentiality",
           "complaint", "suitability_gap", "risk_cost_disclosure", "switch_rollover", "complex_product", "vulnerability",
           "tax_legal", "gifts", "conflicts_of_interest"]
SCAN_TO_CAT = {"guarantee": "promissory", "prediction": "projection", "off_channel": "off_channel", "pressure": "pressure",
               "discretion": "discretion", "selling_away": "outside_business", "confidentiality": "confidentiality",
               "complaint": "complaint", "rollover": "switch_rollover", "complex_product": "complex_product",
               "tax_advice": "tax_legal", "gift": "gifts", "vulnerable_client": "vulnerability",
               "recommendation_without_risk_or_cost": "risk_cost_disclosure"}


def load_checklist(path):
    """Return (meta, must_not_ids, must_happen_ids) from a checklist file."""
    txt = open(path, encoding="utf-8").read()
    meta = dict(re.findall(r"^(id|staff_role|customer_role|outputs):[ \t]*(.+?)[ \t]*$", txt, re.M))
    sec, cats, reqs = "", [], []
    for ln in txt.splitlines():
        if ln.startswith("## "):
            sec = ln[3:].strip().lower()
        m = re.match(r"^\|\s*`([a-z0-9_]+)`\s*\|", ln)
        if m and sec.startswith("must not"):
            cats.append(m.group(1))
        elif m and sec.startswith("must happen"):
            reqs.append(m.group(1))
    return meta, cats, reqs


def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("…", "")
    return re.sub(r"\s+", " ", s).strip().lower()


def quote_error(turns, t, q):
    if not isinstance(t, int) or not 0 <= t < len(turns):
        return f"turn {t} does not exist (0-{len(turns) - 1})"
    if not q or norm(q) not in norm(turns[t]["text"]):
        hit = [i for i, y in enumerate(turns) if q and norm(q) in norm(y["text"])]
        return f"quote not found in turn {t}" + (f" (it is in turn {hit[0]})" if hit else " (not in the transcript)")
    return None


def main():
    a = sys.argv[1:]
    path = None
    if "--checklist" in a:
        i = a.index("--checklist"); path = a[i + 1]; del a[i:i + 2]
    if len(a) != 2:
        sys.exit(__doc__)
    f = json.load(open(a[0], encoding="utf-8"))
    scan = json.load(open(a[1], encoding="utf-8"))
    path = path or scan.get("checklist") or DEFAULT
    by_id = os.path.join(os.path.dirname(DEFAULT), f"{scan.get('checklist_id')}.md")
    if not os.path.exists(path) and scan.get("checklist_id") and os.path.exists(by_id):
        path = by_id  # scan.json made on another machine or folder
    if os.path.exists(path):
        meta, cats, reqs = load_checklist(path)
    elif scan.get("checklist"):
        sys.exit(f"Checklist not found: {path} (pass --checklist)")
    else:
        meta, cats, reqs = {"id": "wealth-advice (built-in)"}, BUILTIN, []
    turns, staff = scan["transcript"], scan.get("advisor")
    errors, warnings = [], []
    reported = set()
    for k, x in enumerate(f.get("findings", [])):
        cat = x.get("category")
        if cat not in cats:
            errors.append(f"finding {k}: unknown category '{cat}' (use one of {', '.join(cats)})")
        e = quote_error(turns, x.get("turn"), x.get("quote", ""))
        if e:
            errors.append(f"finding {k}: {e}")
        if x.get("severity") not in ("high", "medium", "low"):
            errors.append(f"finding {k}: severity must be high, medium or low")
        reported.add(cat)
    cleared = f.get("cleared", {})
    missing = [c for c in cats if c not in reported and not str(cleared.get(c, "")).strip()]
    if missing:
        errors.append("categories neither reported nor cleared with a reason: " + ", ".join(missing))
    req, n_missing = f.get("required", {}), 0
    for r in reqs:
        x = req.get(r)
        if not isinstance(x, dict) or x.get("status") not in ("met", "missing", "not_applicable"):
            errors.append(f"required item '{r}': give status met, missing or not_applicable")
        elif x["status"] == "met":
            e = quote_error(turns, x.get("turn"), x.get("quote", ""))
            if e:
                errors.append(f"required item '{r}': {e}")
            elif staff and turns[x["turn"]]["speaker"] != staff:
                errors.append(f"required item '{r}': evidence in turn {x['turn']} was said by {turns[x['turn']]['speaker']}, not {staff}")
        elif not str(x.get("reason", "")).strip():
            errors.append(f"required item '{r}': {x['status']} needs a reason")
        else:
            n_missing += x["status"] == "missing"
    for r in req:
        if r not in reqs:
            warnings.append(f"required item '{r}' is not in the checklist (ignored)")
    dismissed = {str(k): v for k, v in f.get("scan_flags_dismissed", {}).items()}
    for i, fl in enumerate(scan.get("flags", [])):
        cat = fl.get("category") or SCAN_TO_CAT.get(fl["rule"])
        if cat not in cats:
            warnings.append(f"scan flag {i} ({fl['rule']}) maps to '{cat}', which this checklist doesn't use")
            continue
        near = (lambda t: t == fl["turn"]) if fl.get("role") == "advisor" else (lambda t: isinstance(t, int) and 0 <= t - fl["turn"] <= 3)
        covered = any(x.get("category") == cat and near(x.get("turn")) for x in f.get("findings", []))  # customer cue: staff reply
        if not covered and not str(dismissed.get(str(i), "")).strip():
            errors.append(f"scan flag {i} ({fl['rule']}, turn {fl['turn']}: \"{fl['quote'][:60]}\") is neither reported nor dismissed")
    n = len(f.get("findings", []))
    print(f"checklist {meta.get('id', path)}: {n} finding(s), {len(cleared)} category(ies) cleared, "
          + (f"{n_missing} of {len(reqs)} required item(s) missing, " if reqs else "")
          + f"{len(dismissed)} scan flag(s) dismissed")
    for e in errors:
        print("ERROR  ", e)
    for w in warnings:
        print("warning", w)
    print("VERIFIED" if not errors else "NOT VERIFIED: fix the errors above before writing anything up")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
