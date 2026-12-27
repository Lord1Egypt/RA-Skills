#!/usr/bin/env python3
"""Apply a reviewed plan.json (profile_pii.py) to related CSV tables: consistent, format-preserving pseudonyms.

    python deidentify.py plan.json --key-file deid.key --out-dir deidentified/ [--date-shift-days 180]

The same value in the same domain always gets the same output (keyed HMAC-SHA256), so joins keep working and a re-run
with the same key reproduces the output. Keep the key secret and out of the output (a new one is created if missing).
Fakes are obviously unreal: 9xx SSNs, QQ NI numbers, test cards, valid-check IBANs, 10.x IPs, example.com emails,
reserved phone ranges (see references/actions.md).

Actions: keep, drop, redact, pseudonymise, fake_email, fake_phone, fake_ssn, fake_nino, fake_card, fake_iban,
fake_digits, fake_id_auto, fake_ip, shift_date, generalise_date (year), generalise_postcode, fake_first_name, fake_last_name,
fake_full_name, fake_address, generalise_age (10-year band), age_band (birth date -> 10-year age band),
generalise_rare (values held by fewer than "min_count" rows, default 5, become "Other"), scrub_text (PII inside text, with
text_pii.py, plus the names, emails and phones in other columns; "presidio" in the plan adds Microsoft Presidio if installed).
"""
import argparse, csv, io, json, os, secrets, sys
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # sibling modules, however the script is loaded
from fakers import (Faker, NULLISH, FIRSTS, LASTS, STREETS, SUFFIX, RX_EMAIL, RX_SSN, RX_NINO, RX_CARD,  # noqa: E402,F401
                    RX_PHONE, RX_ADDR, DATE_FMTS, parse_date, luhn)  # re-exported: other scripts use deidentify.X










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




ORDER = {"fake_first_name": 0, "fake_last_name": 0, "fake_full_name": 0}  # names first, so free text can reuse them


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan"); ap.add_argument("--key-file", required=True); ap.add_argument("--out-dir", required=True)
    ap.add_argument("--date-shift-days", type=int, default=180)
    ap.add_argument("--reference-date", help="date for age_band (YYYY-MM-DD; default today)")
    a = ap.parse_args()
    plan = json.load(open(a.plan, encoding="utf-8"))
    if not os.path.exists(a.key_file):
        with open(a.key_file, "w") as f:
            f.write(secrets.token_hex(32))
        print(f"Created a new key in {a.key_file}: keep it secret and don't share it with the output")
    key = bytes.fromhex(open(a.key_file).read().strip())
    os.makedirs(a.out_dir, exist_ok=True)
    if os.path.abspath(os.path.dirname(a.key_file) or ".") == os.path.abspath(a.out_dir):
        sys.exit("Keep the key file outside the output folder.")
    base = os.path.dirname(os.path.abspath(a.plan))
    srcs = {os.path.splitext(os.path.basename(p))[0]: p if os.path.isabs(p) else os.path.join(base, p) for p in plan["sources"]}
    loaded, fmts = {}, {}
    for t, info in plan["tables"].items():
        r, fmts[t] = sniff(srcs[t])
        loaded[t] = (r[0], r[1:], {c["column"]: c for c in info["columns"]})
    avoid = {}  # real values: fakes must not equal them
    for t, (head, rows, cols) in loaded.items():
        for i, c in enumerate(head):
            spec = cols.get(c, {})
            if spec.get("action") in ("pseudonymise", "fake_digits", "fake_phone", "shift_date"):
                dom = "phone" if spec["action"] == "fake_phone" else spec.get("domain") or f"{t}.{c}"
                avoid.setdefault(dom, set()).update(r[i].strip() for r in rows if i < len(r))
            if spec.get("action") in ("fake_first_name", "fake_last_name", "fake_full_name"):
                avoid.setdefault("__names__", set()).update(w.lower() for r in rows if i < len(r) for w in r[i].split())
    fk = Faker(key, a.date_shift_days, avoid, datetime.strptime(a.reference_date, "%Y-%m-%d") if a.reference_date else None)
    fk.presidio = plan.get("presidio")
    # pass 1: names (scrub_text reuses them); pass 2: the rest
    out = {t: [list(row) for row in rows] for t, (head, rows, cols) in loaded.items()}
    summary = {}
    for p in (0, 1):
        for t, (head, rows, cols) in loaded.items():
            ent = next((i for i, c in enumerate(head) if cols.get(c, {}).get("entity")), None)
            if ent is None:
                ent = next((i for i, c in enumerate(head) if cols.get(c, {}).get("type") == "identifier"), None)
            for i, c in enumerate(head):
                spec = cols.get(c, {"action": "keep", "domain": f"{t}.{c}"})
                act = spec["action"]
                if (ORDER.get(act, 1) != p) or act in ("keep", "drop"):
                    continue
                if act == "generalise_rare":
                    n = int(spec.get("min_count", 5)); cnt = {}
                    for row in rows:
                        if i < len(row):
                            cnt[row[i].strip()] = cnt.get(row[i].strip(), 0) + 1
                    for k, row in enumerate(rows):
                        if i < len(row) and row[i].strip() and cnt[row[i].strip()] < n:
                            out[t][k][i] = "Other"
                    summary.setdefault(t, {})[c] = act
                    continue
                for k, row in enumerate(rows):
                    if i < len(row):
                        out[t][k][i] = fk.apply(act, row[i], spec.get("domain") or f"{t}.{c}", row[ent] if ent is not None and ent < len(row) else None)
                summary.setdefault(t, {})[c] = act
    for t, (head, rows, cols) in loaded.items():
        keep = [i for i, c in enumerate(head) if cols.get(c, {}).get("action") != "drop"]
        fm = fmts[t]; buf = io.StringIO()
        w = csv.writer(buf, delimiter=fm["delimiter"], lineterminator=fm["newline"], quoting=csv.QUOTE_ALL if fm["quote_all"] else csv.QUOTE_MINIMAL)
        w.writerow([head[i] for i in keep])
        for row in out[t]:
            w.writerow([row[i] if i < len(row) else "" for i in keep])
        try:  # same encoding, BOM, delimiter, quoting and line endings as the source
            data = buf.getvalue().encode(fm["encoding"])
        except UnicodeEncodeError:
            data = buf.getvalue().encode("utf-8"); print(f"note: {t} written as UTF-8 (a value didn't fit {fm['encoding']})")
        open(os.path.join(a.out_dir, os.path.basename(srcs[t])), "wb").write((b"\xef\xbb\xbf" if fm["bom"] else b"") + data)
        dropped = [c for c in head if cols.get(c, {}).get("action") == "drop"]
        print(f"{t}: {len(rows)} rows; " + ", ".join(f"{c}={act}" for c, act in summary.get(t, {}).items()) + (f"; dropped {', '.join(dropped)}" if dropped else ""))
    print(f"Written to {a.out_dir}. Next: python risk_report.py {a.plan} {a.out_dir}")


if __name__ == "__main__":
    main()
