#!/usr/bin/env python3
"""Check a de-identified copy against the originals: leftover personal data, broken joins, changed rows, and
re-identification risk from quasi-identifiers.

    python risk_report.py plan.json deidentified/ [--out risk.json] [--k 5]

Fails (exit 1) when any original personal value appears anywhere in the output, when real-looking emails,
phone numbers, SSNs, NI numbers or card numbers remain, when a join's match rate changes, or when row counts
differ. Reports k-anonymity on the columns marked "quasi" (the smallest group of rows sharing the same
combination, and the share of rows that are unique), before and after. Standard library only.
"""
import argparse, csv, io, json, os, re, sys
from collections import Counter

PII = {"email", "phone", "us_ssn", "uk_nino", "card_number", "iban", "uk_sort_code", "account_number", "ip_address",
       "date_of_birth", "first_name", "last_name", "full_name", "street_address", "identifier", "vehicle_id", "national_id",
       "sensitive"}
LEAK = {
    "email": re.compile(r"\b[\w.+'-]+@(?!example\.com\b)[\w-]+(?:\.[\w-]+)+\b", re.I),
    "us_ssn": re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b"),
    "uk_nino": re.compile(r"\b(?!BG|GB|NK|KN|TN|NT|ZZ|QQ)[A-CEGHJ-PR-TW-Z][A-CEGHJ-NPR-TW-Z] ?\d{2} ?\d{2} ?\d{2} ?[A-D]\b", re.I),
    "card_number": re.compile(r"\b(?!400000)(?:\d[ -]?){12,18}\d\b"),
    "phone": re.compile(r"(?:(?<!\w)(?<!\d\.)(?!(?:\+44 |0)7700 900|555-01)(?:\+?\d{1,3}[ .-]?)?(?:\(\d{2,5}\)[ .-]?)?\d{2,5}[ .-]\d{3,6}(?:[ .-]?\d{3,4})?(?!\w|\.\d)|(?<![\w.])(?:\+\d{1,3}[ .]?(?:\(0\)[ .]?)?|0)\d{1,4}(?:[ .]\d{2,4}){2,5}(?![\w.]|\.\d))"),
}


SAFE = re.compile(r"^(?:9\d\d-\d\d-\d{4}|QQ ?\d\d ?\d\d ?\d\d ?C|\+?(?:44 |0)7700 900\d{3}|\+?(?:44 |0)20 7946 0\d{3}|555-01\d\d|400000[\d -]+)$")
safe_phone = lambda s: bool(re.match(r"^(?:\+\d{2}|0?)000", re.sub(r"[^\d+]", "", s)))
NULLISH = {"null", "none", "n/a", "na", "nan", "nil", "-", "--", "#n/a", "(null)", "undefined"}  # the faker's unassignable "000" numbers  # the faker's own reserved formats



def sniff(path):
    """Encoding, BOM, delimiter, quoting and line ending of a delimited text file, so output can match it."""
    raw = open(path, "rb").read()
    encs = ["utf-16"] if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig", "cp1252", "latin-1"]
    for enc in encs:
        try:
            text = raw.decode(enc); break
        except UnicodeDecodeError:
            pass
    lines = text.splitlines()[:50]
    best = (0, ",")
    for d in (",", ";", "\t", "|"):
        counts = [len(r) for r in csv.reader(lines, delimiter=d)]
        if counts and counts[0] > 1:
            score = counts[0] * sum(c == counts[0] for c in counts) / len(counts)
            best = max(best, (score, d))
    d = best[1]; head = lines[0] if lines else ""
    fmt = {"encoding": "utf-8" if enc == "utf-8-sig" else enc, "bom": raw[:3] == b"\xef\xbb\xbf", "delimiter": d,
           "newline": "\r\n" if "\r\n" in text[:5000] else "\n", "quote_all": bool(head) and all(x.startswith('"') for x in head.split(d))}
    rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=d))
    return rows, fmt


def luhn(d):
    s, alt = 0, False
    for ch in reversed(d):
        n = int(ch)
        if alt:
            n = n * 2 - 9 if n > 4 else n * 2
        s += n; alt = not alt
    return s % 10 == 0


def read(path):
    r, fmt = sniff(path)
    return r[0], r[1:]


def col(head, rows, c):
    if c not in head:
        return None
    i = head.index(c)
    return [r[i] if i < len(r) else "" for r in rows]


def kanon(head, rows, cols):
    idx = [head.index(c) for c in cols if c in head]
    if not idx:
        return None
    g = Counter(tuple(r[i] if i < len(r) else "" for i in idx) for r in rows)
    return {"columns": [head[i] for i in idx], "min_group": min(g.values()), "unique_rows_share": round(sum(1 for v in g.values() if v == 1) / max(len(rows), 1), 3),
            "groups": len(g)}


def mask(v):
    return v[:2] + "…" + v[-2:] if len(v) > 6 else "…"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan"); ap.add_argument("out_dir"); ap.add_argument("--out", default="risk.json"); ap.add_argument("--k", type=int, default=5)
    a = ap.parse_args()
    plan = json.load(open(a.plan, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(a.plan))  # relative source paths are relative to the plan file
    srcs = {os.path.splitext(os.path.basename(p))[0]: p if os.path.isabs(p) else os.path.join(base, p) for p in plan["sources"]}
    orig, new = {}, {}
    for t, p in srcs.items():
        orig[t] = read(p)
        q = os.path.join(a.out_dir, os.path.basename(p))
        if not os.path.exists(q):
            sys.exit(f"missing output table {q}")
        new[t] = read(q)
    errors, rep = [], {"tables": {}, "joins": [], "leaks": []}
    # 1. original personal values anywhere in the output (whole cells, and inside text)
    secrets_ = {}
    for t, info in plan["tables"].items():
        head, rows = orig[t]
        for c in info["columns"]:
            if c["type"] in PII and c["action"] != "keep":
                for v in col(head, rows, c["column"]) or []:
                    v = v.strip()
                    if len(v) >= 4 and not re.fullmatch(r"\d{1,4}", v):
                        secrets_.setdefault(v.lower(), (f"{t}.{c['column']}", c["type"]))
    texts = []
    for t, (head, rows) in new.items():
        for row in rows:
            for i, v in enumerate(row):
                texts.append((t, head[i] if i < len(head) else "?", v))
    cells = {v.strip().lower() for _, _, v in texts}
    by_col = {}
    for t, c, v in texts:
        by_col.setdefault(f"{t}.{c}", set()).add(v.strip().lower())
    long_text = [(t, c, v.lower()) for t, c, v in texts if len(v) > 30]
    words = [s for s in secrets_ if " " in s or "@" in s or len(s) >= 6]
    ROWWISE = ("first_name", "last_name", "full_name", "date_of_birth")
    for s, (src, typ) in secrets_.items():
        # names and birth dates can coincide with another person's fake value; those are checked row by row below
        in_cells = False if typ in ROWWISE else s in cells
        hit = in_cells or (s in words and any(re.search(r"(?<!\w)" + re.escape(s) + r"(?!\w)", v) for _, _, v in long_text))
        if hit:
            rep["leaks"].append({"original_from": src, "value": mask(s)})
    # 2. real-looking identifiers left in columns that weren't replaced by construction (kept, scrubbed text, unknown).
    # Pseudonymised and fake_* columns are covered by check 1: their values are derived, so formats can look real.
    derived = {(t, c["column"]) for t, info in plan["tables"].items() for c in info["columns"]
               if c["action"] in ("pseudonymise", "fake_digits", "fake_card", "fake_iban", "fake_id_auto", "fake_ssn", "fake_nino",
                                  "fake_phone", "fake_email", "fake_ip", "redact", "generalise_rare", "age_band")}
    for t, c, v in texts:
        if (t, c) in derived:
            continue
        for k, rx in LEAK.items():
            for m in rx.finditer(v):
                if k == "card_number" and not luhn(re.sub(r"\D", "", m.group(0))):
                    continue
                if k == "phone" and not 9 <= len(re.sub(r"\D", "", m.group(0))) <= 15:
                    continue
                if SAFE.match(m.group(0).strip()) or (k == "phone" and safe_phone(m.group(0))):
                    continue
                rep["leaks"].append({"pattern": k, "table": t, "column": c, "value": mask(m.group(0))})
    for t, info in plan["tables"].items():  # row by row: a person's own name or birth date left unchanged
        (h0, r0), (h1, r1) = orig[t], new[t]
        for c in info["columns"]:
            if c["type"] in ROWWISE and c["action"] not in ("keep", "drop"):
                a0, a1 = col(h0, r0, c["column"]), col(h1, r1, c["column"])
                same = sum(1 for x, y in zip(a0 or [], a1 or []) if x.strip() and x.strip().lower() not in NULLISH and x.strip().lower() == y.strip().lower())
                if same:
                    rep["leaks"].append({"unchanged_rows": same, "table": t, "column": c["column"]})
    if rep["leaks"]:
        errors.append(f"{len(rep['leaks'])} possible leak(s) of personal data in the output")
    # 3. rows, kept columns, joins
    for t, info in plan["tables"].items():
        (h0, r0), (h1, r1) = orig[t], new[t]
        tr = {"rows_before": len(r0), "rows_after": len(r1)}
        if len(r0) != len(r1):
            errors.append(f"{t}: row count changed ({len(r0)} -> {len(r1)})")
        changed = [c["column"] for c in info["columns"] if c["action"] == "keep" and col(h0, r0, c["column"]) != col(h1, r1, c["column"])]
        if changed:
            errors.append(f"{t}: kept columns changed: {', '.join(changed)}")
        quasi = [c["column"] for c in info["columns"] if c.get("quasi")]
        if quasi:
            tr["k_before"], tr["k_after"] = kanon(h0, r0, quasi), kanon(h1, r1, quasi)
            if tr["k_after"] and tr["k_after"]["min_group"] < a.k:
                tr["k_warning"] = f"smallest group of rows sharing {', '.join(quasi)} is {tr['k_after']['min_group']} (< {a.k}); consider generalising more"
        rep["tables"][t] = tr
    for j in plan.get("joins", []):
        (lt, lc), (rt, rc) = j["left"].split(".", 1), j["right"].split(".", 1)
        def rate(d):
            L, Rv = col(*d[lt], lc), col(*d[rt], rc)
            if L is None or Rv is None:
                return None
            s = set(L); vals = [v for v in Rv if v]
            return round(sum(1 for v in vals if v in s) / max(len(vals), 1), 4)
        b, aft = rate(orig), rate(new)
        rep["joins"].append({"join": f"{j['left']} = {j['right']}", "match_before": b, "match_after": aft})
        if b != aft:
            errors.append(f"join {j['left']} = {j['right']} changed: {b} -> {aft} of rows match")
    rep["errors"] = errors
    json.dump(rep, open(a.out, "w", encoding="utf-8"), indent=1)
    for t, tr in rep["tables"].items():
        k = tr.get("k_after")
        print(f"{t}: rows {tr['rows_before']} -> {tr['rows_after']}" + (f"; quasi {k['columns']}: smallest group {tr['k_before']['min_group']} -> {k['min_group']}, unique rows {tr['k_before']['unique_rows_share']:.0%} -> {k['unique_rows_share']:.0%}" if k else ""))
        if tr.get("k_warning"):
            print("warning", tr["k_warning"])
    for j in rep["joins"]:
        print(f"join {j['join']}: {j['match_before']} -> {j['match_after']}")
    for l in rep["leaks"][:20]:
        print("LEAK   ", l)
    for e in errors:
        print("ERROR  ", e)
    print("PASSED" if not errors else "FAILED: fix the plan (types, actions) and re-run deidentify.py")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
