#!/usr/bin/env python3
"""Verify a review of a financial promotion against the document and the checklist before writing it up.

    python verify_findings.py findings.json scan.json [--checklist references/checklists/<pack>.md]

findings.json:
{"findings": [{"category": "promissory", "segment": 3, "quote": "your money is completely safe", "severity": "high",
               "explanation": "...", "fix": "..."}],
 "cleared": {"testimonials": "none in the promotion", ...},
 "required": {"risk_warning": {"status": "met", "segment": 9, "quote": "Capital at risk"},
              "past_performance_warning": {"status": "missing", "reason": "5-year return shown in segment 2"},
              "apr_disclosure": {"status": "not_applicable", "reason": "not a credit product"}},
 "scan_flags_dismissed": {"2": "'safe' describes data security, not the investment"}}

Checks: every quote appears verbatim (case/spacing-insensitive) in the cited segment; every "must not" category
is reported or cleared with a reason; every "must include" item is met (verified quote), missing or not
applicable (with a reason); items the checklist marks prominent are not met by small print alone; items with
prescribed wording are met only by that exact wording; a requirement the scan found triggered can't be
marked not applicable without saying why the trigger doesn't count; every keyword flag is reported or
dismissed. Exit code 1 if anything fails. Standard library only.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))


def load_checklist(path):
    txt = open(path, encoding="utf-8").read()
    meta = dict(re.findall(r"^(id|outputs|applies_to):[ \t]*(.+?)[ \t]*$", txt, re.M))
    sec, fence, cats, reqs, prominent, exact = "", False, [], [], set(), {}
    for ln in txt.splitlines():
        if ln.startswith("## "):
            sec, fence = ln[3:].strip().lower(), False; continue
        if ln.startswith("```"):
            fence = not fence; continue
        m = re.match(r"^\|\s*`([a-z0-9_]+)`\s*\|", ln)
        if m and not fence and sec.startswith("must not"):
            cats.append(m.group(1))
        elif m and not fence and sec.startswith("must include"):
            reqs.append(m.group(1))
            if re.search(r"\|\s*prominent\s*\|?\s*$", ln, re.I):
                prominent.add(m.group(1))
        elif fence and sec.startswith("exact") and " | " in ln:
            r, t = [x.strip() for x in ln.split(" | ", 1)]
            exact.setdefault(r, []).append(t)
    return meta, cats, reqs, prominent, exact


def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("…", "").replace(" ", " ")
    return re.sub(r"\s+", " ", s).strip().lower()


def quote_error(segs, i, q):
    if not isinstance(i, int) or not 0 <= i < len(segs):
        return f"segment {i} does not exist (0-{len(segs) - 1})"
    if not q or norm(q) not in norm(segs[i]["text"]):
        hit = [k for k, s in enumerate(segs) if q and norm(q) in norm(s["text"])]
        return f"quote not found in segment {i}" + (f" (it is in segment {hit[0]})" if hit else " (not in the document)")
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
    path = path or scan.get("checklist", "")
    if not os.path.exists(path):  # scan made on another machine: find the checklist by id
        path = os.path.join(HERE, "..", "references", "checklists", f"{scan.get('checklist_id')}.md")
    if not os.path.exists(path):
        sys.exit("Checklist not found: pass --checklist")
    meta, cats, reqs, prominent, exact = load_checklist(path)
    segs = scan["segments"]
    errors, warnings, reported = [], [], set()
    for k, x in enumerate(f.get("findings", [])):
        if x.get("category") not in cats:
            errors.append(f"finding {k}: unknown category '{x.get('category')}' (use one of {', '.join(cats)})")
        e = quote_error(segs, x.get("segment"), x.get("quote", ""))
        if e:
            errors.append(f"finding {k}: {e}")
        if x.get("severity") not in ("high", "medium", "low"):
            errors.append(f"finding {k}: severity must be high, medium or low")
        reported.add(x.get("category"))
    cleared = f.get("cleared", {})
    left = [c for c in cats if c not in reported and not str(cleared.get(c, "")).strip()]
    if left:
        errors.append("categories neither reported nor cleared with a reason: " + ", ".join(left))
    req, n_missing, trig = f.get("required", {}), 0, scan.get("triggered", {})
    for r in reqs:
        x = req.get(r)
        if not isinstance(x, dict) or x.get("status") not in ("met", "missing", "not_applicable"):
            errors.append(f"required item '{r}': give status met, missing or not_applicable"); continue
        if x["status"] == "met":
            e = quote_error(segs, x.get("segment"), x.get("quote", ""))
            if e:
                errors.append(f"required item '{r}': {e}"); continue
            if segs[x["segment"]]["kind"] in ("hidden", "notes"):
                errors.append(f"required item '{r}': segment {x['segment']} is {segs[x['segment']]['kind']} text the customer never sees; mark it missing")
            elif r in prominent and segs[x["segment"]]["kind"] == "small":
                errors.append(f"required item '{r}' must be prominent but the evidence (segment {x['segment']}) is small print: "
                              "mark it missing, or cite prominent evidence")
            if r in exact and not any(norm(t) in norm(x["quote"]) for t in exact[r]):
                errors.append(f"required item '{r}' needs the prescribed wording; the quote doesn't contain it: "
                              + " / ".join(f'"{t}"' for t in exact[r]))
        elif not str(x.get("reason", "")).strip():
            errors.append(f"required item '{r}': {x['status']} needs a reason")
        else:
            n_missing += x["status"] == "missing"
            if x["status"] == "not_applicable" and r in trig and not str(x.get("trigger_dismissed", "")).strip():
                s = trig[r][0]
                errors.append(f"required item '{r}' is marked not applicable but the scan found a trigger in segment {s['segment']} "
                              f"(\"{s['quote']}\"): add \"trigger_dismissed\" with why it doesn't apply, or change the status")
    for r in req:
        if r not in reqs:
            warnings.append(f"required item '{r}' is not in the checklist (ignored)")
    dismissed = {str(k): v for k, v in f.get("scan_flags_dismissed", {}).items()}
    for i, fl in enumerate(scan.get("flags", [])):
        covered = any(x.get("category") == fl["category"] and x.get("segment") == fl["segment"] for x in f.get("findings", []))
        if not covered and not str(dismissed.get(str(i), "")).strip():
            errors.append(f"scan flag {i} ({fl['category']}, segment {fl['segment']}: \"{fl['quote'][:60]}\") is neither reported nor dismissed")
    print(f"checklist {meta.get('id', path)}: {len(f.get('findings', []))} finding(s), {len(cleared)} category(ies) cleared, "
          + (f"{n_missing} of {len(reqs)} required item(s) missing, " if reqs else "") + f"{len(dismissed)} scan flag(s) dismissed")
    for e in errors:
        print("ERROR  ", e)
    for w in warnings:
        print("warning", w)
    print("VERIFIED" if not errors else "NOT VERIFIED: fix the errors above before writing anything up")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
