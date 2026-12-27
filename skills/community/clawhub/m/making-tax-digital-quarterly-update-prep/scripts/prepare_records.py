#!/usr/bin/env python3
"""Turn bank and card statements (and receipts) into categorised digital records for Making Tax Digital.

    python prepare_records.py business.csv rent.ofx card.json --account-names "Business,Rent,Card" --config business.json
                              [--receipts receipts.csv] [--keep records.csv] [--out records.csv]

Reads every format parse_statements.py reads (CSV, Excel, OFX, QIF, CAMT, MT940, Plaid, UK Open Banking,
GoCardless JSON). Each transaction gets a business, an HMRC category and a status (business, personal, transfer,
duplicate, receipt-matched, ignore), with the reason in 'note'. Anything uncertain gets a 'check' note for the
person to confirm: the script never silently guesses. Also:
- the same transaction loaded twice (e.g. a CSV and an OFX of one account) is marked duplicate;
- money out of one of your accounts and into another (same amount, within 3 days) is marked transfer;
- receipts (receipts.csv: date, amount, supplier, paid_by, business, category, note) are matched to the bank
  payment they belong to so nothing is counted twice; cash receipts become records of their own;
- --keep carries over every decision from an earlier records.csv (categories, splits, edited amounts, rows you
  added), so each quarter you only review the new transactions.
Standard library only.
"""
import argparse, csv, hashlib, io, json, os, re, sys
from collections import Counter, defaultdict
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mtd_rules import CATEGORIES, btype, fmt, load_config, money, suggest
import parse_statements
from parse_statements import read_account

parse_statements.AMBIGUOUS = "dmy"  # UK banks write day/month

FIELDS = ["id", "date", "account", "description", "amount", "business", "category", "status", "note", "check", "source"]


def norm(desc):
    return re.sub(r"[^a-z0-9]", "", desc.lower())[:24]


def read_receipts(path):
    raw = open(path, "rb").read().decode("utf-8-sig")
    out = []
    for i, r in enumerate(csv.DictReader(io.StringIO(raw)), 2):
        r = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
        if not r.get("date") or not r.get("amount"):
            continue
        out.append(dict(r, row=i, amount=abs(money(r["amount"]))))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("statements", nargs="*")
    ap.add_argument("--account-names", help="one name per statement file, matching the 'accounts' in business.json")
    ap.add_argument("--config", required=True)
    ap.add_argument("--receipts")
    ap.add_argument("--keep", help="an earlier records.csv whose decisions to keep")
    ap.add_argument("--date-format", default="auto", choices=["auto", "dmy", "mdy", "ymd"])
    ap.add_argument("--out", default="records.csv")
    a = ap.parse_args()
    try:
        cfg = load_config(a.config)
    except (ValueError, KeyError, json.JSONDecodeError) as x:
        sys.exit(f"ERROR   business.json: {x}")
    names = [x.strip() for x in a.account_names.split(",")] if a.account_names else [os.path.splitext(os.path.basename(p))[0] for p in a.statements]
    if len(names) != len(a.statements):
        sys.exit("ERROR   --account-names needs one name per statement file")
    recs, seen_ids = [], Counter()
    for path, name in zip(a.statements, names):
        for acct, txns, skipped, note, *rest in read_account(path, name, a.date_format):
            print(f"Read {os.path.basename(path)} as account '{acct}': {len(txns)} transaction(s)" + (f", {len(skipped)} row(s) skipped" if skipped else "")
                  + (f" ({note})" if note else ""))
            for t in txns:
                amt = money(t["amount"])
                base = f"{acct}|{t['date']}|{amt}|{norm(t['description'])}"
                seen_ids[base] += 1
                rid = hashlib.sha1(f"{base}|{seen_ids[base]}".encode()).hexdigest()[:10]
                recs.append({"id": rid, "date": t["date"], "account": acct, "description": t["description"], "amount": amt,
                             "_hint": t.get("hint", ""), "_file": os.path.basename(path), "source": f"{os.path.basename(path)} row {t.get('row', '')}"})
    # the same transaction in two files
    first = {}
    for r in recs:
        k = (r["date"], r["amount"], norm(r["description"]))
        if k in first and first[k]["_file"] != r["_file"]:
            r.update(status="duplicate", business="", category="", note=f"same as {first[k]['source']}", check="")
        else:
            first.setdefault(k, r)
    # transfers between your own accounts
    live = [r for r in recs if "status" not in r]
    outs = [r for r in live if r["amount"] < 0]
    used = set()
    for o in outs:
        do = date.fromisoformat(o["date"])
        for i in live:
            if (i["amount"] == -o["amount"] and i["account"] != o["account"] and id(i) not in used
                    and abs((date.fromisoformat(i["date"]) - do).days) <= 3):
                for r, other in ((o, i), (i, o)):
                    r.update(status="transfer", business="", category="", check="",
                             note=f"moved between your own accounts ({fmt(abs(o['amount']))} {o['account']} to {i['account']}, {i['date']})")
                used |= {id(i), id(o)}
                break
    for r in recs:
        if "status" not in r:
            b, status, cat, note, check = suggest(r["description"], r["amount"], r["account"], cfg, r["_hint"])
            r.update(business=b, status=status, category=cat, note=note, check="yes" if check else "")
    # receipts
    if a.receipts:
        for rc in read_receipts(a.receipts):
            cands = [r for r in recs if r["status"] in ("business", "personal") and r["amount"] == -rc["amount"]
                     and abs((date.fromisoformat(r["date"]) - date.fromisoformat(rc["date"])).days) <= 4]
            words = [w for w in re.findall(r"[a-z]{3,}", rc.get("supplier", "").lower())]
            cands.sort(key=lambda r: (-sum(w in r["description"].lower() for w in words),
                                      abs((date.fromisoformat(r["date"]) - date.fromisoformat(rc["date"])).days)))
            label = f"receipt row {rc['row']} ({rc.get('supplier') or 'no supplier'})"
            rrow = {"id": "rcpt-" + hashlib.sha1(f"{rc['date']}|{rc['amount']}|{rc.get('supplier')}|{rc['row']}".encode()).hexdigest()[:8],
                    "date": rc["date"], "account": rc.get("paid_by") or "receipt", "description": rc.get("supplier", ""),
                    "amount": -rc["amount"], "source": os.path.basename(a.receipts) + f" row {rc['row']}"}
            if cands:
                m = cands[0]
                if rc.get("category"):
                    m.update(status="business", business=rc.get("business") or m.get("business") or "", category=rc["category"], check="")
                m["note"] = (m.get("note", "") + f"; matched to {label}").strip("; ")
                rrow.update(business="", category="", status="receipt-matched", check="", note=f"same payment as {m['source']}: counted there")
            elif (rc.get("paid_by") or "").lower() in ("cash", "personal", "personal card"):
                rrow.update(business=rc.get("business") or (cfg["businesses"][0]["id"] if len(cfg["businesses"]) == 1 else ""),
                            category=rc.get("category", ""), status="business", note=f"paid {rc.get('paid_by')}: from {label}",
                            check="" if rc.get("category") else "yes")
            else:
                rrow.update(business=rc.get("business", ""), category=rc.get("category", ""), status="business",
                            note=f"{label}: no matching bank payment found", check="yes: if it was paid from an account you haven't "
                            "loaded, load that statement (or it'll be counted twice later); if cash, set paid_by to cash")
            recs.append(rrow)
    # earlier decisions
    kept = 0
    if a.keep and os.path.exists(a.keep):
        old = {r["id"]: r for r in csv.DictReader(open(a.keep, encoding="utf-8-sig"))}
        ids = {r["id"] for r in recs}
        for r in recs:
            o = old.get(r["id"])
            if o:
                if money(o["amount"]) != r["amount"]:
                    print(f"Kept your edited amount for {r['date']} {r['description']}: {o['amount']} (statement shows {r['amount']})")
                r.update({k: o[k] for k in ("business", "category", "status", "note", "check")}, amount=money(o["amount"]))
                kept += 1
        for o in old.values():
            if o["id"] not in ids and not o.get("source", "").startswith(tuple(os.path.basename(p) for p in a.statements)):
                recs.append(dict(o, amount=money(o["amount"])))  # rows you added (splits, cash) stay
                kept += 1
    recs.sort(key=lambda r: (r["date"], r["account"], r["id"]))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in recs:
            w.writerow(dict(r, amount=f"{r['amount']:.2f}"))
    st = Counter(r["status"] for r in recs)
    print(f"Written {a.out}: {len(recs)} record(s): " + ", ".join(f"{n} {k}" for k, n in st.most_common()) + (f"; {kept} kept from {a.keep}" if kept else ""))
    todo = [r for r in recs if r.get("check")]
    if todo:
        print(f"{len(todo)} record(s) need a person to confirm (the 'check' column). Review them, fix business/category/status, "
              "and clear 'check' when settled:")
        for r in todo[:15]:
            print(f"  {r['date']}  {r['amount']:>10}  {r['description'][:40]:<40}  {r['status']} {r['category']}: {r['note'][:70]}")
        if len(todo) > 15:
            print(f"  ... and {len(todo) - 15} more")
    by = defaultdict(lambda: [money(0), money(0)])
    for r in recs:
        if r["status"] == "business" and r["category"]:
            kind = CATEGORIES.get(btype(cfg, r["business"]) or "", {}).get(r["category"], ("?",))[0]
            by[r["business"]][0 if kind == "income" else 1] += r["amount"] if kind == "income" else -r["amount"]
    for b, (inc, exp) in by.items():
        print(f"  {b}: income {fmt(inc)}, expenses {fmt(exp)} (all dates; quarter totals come from quarter_totals.py)")


if __name__ == "__main__":
    main()
