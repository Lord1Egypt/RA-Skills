#!/usr/bin/env python3
"""Adversarial self-check for smb-bookkeeper v0.2.0 — INDEPENDENT of the
bundled test suite. Replays each of the 20 gaps from review-notes-v2.md
with the reviewer's own inputs and prints PASS/FAIL per gap. Run from the
skill directory; writes only under /tmp/adv/. Exit 0 only if all gaps pass.
"""
import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent  # the skill root
PY = SKILL / "scripts" / "bookkeeper.py"
WORK = Path("/tmp/adv")
WORK.mkdir(exist_ok=True)

results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")


def run(args, inp=None):
    p = subprocess.run([sys.executable, str(PY)] + args,
                       capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def w(name, data):
    p = WORK / name
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return p


def inv(num="T-1", **kw):
    d = {"invoice_number": num, "type": "invoice",
         "issue_date": "2026-10-01", "due_date": "2026-11-20",
         "status": "sent",
         "business": {"name": "Shop — SAMPLE", "address": "A",
                      "email": "t@example.com", "phone": "01XXX"},
         "client": {"name": "Client", "address": "B"},
         "currency": "BDT", "currency_symbol": "৳",
         "items": [{"description": "Job", "qty": 1, "unit_price": 5000}]}
    d.update(kw)
    return d


# Gap 1 — paid status with balance
p = w("g1.json", [inv(amount_paid=1000, status="paid")])
c, o, e = run(["overdue", "--invoices", str(p), "--as-of", "2026-11-11"])
check("1 paid-but-owed counts ৳4,000", "বাকি): ৳4,000" in o and c == 2, f"exit={c}")

# Gap 2 — mixed currency
a = inv("A-1", items=[{"description": "J", "qty": 1, "unit_price": 5000}])
b = inv("B-1", currency="USD", currency_symbol="$",
        items=[{"description": "J", "qty": 1, "unit_price": 100}])
p = w("g2.json", [a, b])
c, o, e = run(["overdue", "--invoices", str(p), "--as-of", "2026-11-11"])
check("2 mixed currency: no merged total",
      "৳5,000 + $100" in o and "5,100" not in o, f"exit={c}")
c, o, e = run(["cashflow", "--invoices", str(p), "--expenses",
               str(w("g2e.json", [])), "--month", "2026-11",
               "--as-of", "2026-11-11"])
check("2b cashflow refuses merged net", "cannot be computed across currencies" in o)

# Gap 3 — three crash vectors
p = w("g3a.json", ["oops", inv()])
c, o, e = run(["overdue", "--invoices", str(p), "--as-of", "2026-11-11"])
check("3a non-dict invoice row: exit 2, no traceback",
      c == 2 and "Traceback" not in e and "not an object" in e, f"exit={c}")
p = w("g3b.json", ["oops", {"date": "2026-11-03", "category": "Materials",
                            "amount": 1200, "note": "x"}])
c, o, e = run(["expense", "list", "--ledger", str(p)])
check("3b non-dict expense row: exit 2, no traceback",
      c == 2 and "Traceback" not in e, f"exit={c}")
p = w("g3c.json", [inv(items=[{"description": "J", "qty": 1,
                               "unit_price": 1e30}])])
c, o, e = run(["invoice", "--input", str(p), "--out", str(WORK / "x.html")])
check("3c 1e30 amount: exit 2, no traceback",
      c == 2 and "Traceback" not in e, f"exit={c}")

# Gap 4 — final deadline
p = w("g4.json", [inv(due_date="2026-10-01")])
c, o, e = run(["overdue", "--invoices", str(p), "--as-of", "2026-11-11",
               "--json"])
d = json.loads(o)
check("4 final deadline never past",
      "2026-11-18" in d["invoices"][0]["reminder_body"]
      and "2026-11-07" not in d["invoices"][0]["reminder_body"])

# Gap 5 — invalid row loud + exit 2
bad = inv("BAD", due_date="not-a-date")
good = inv("OK", items=[{"description": "J", "qty": 1, "unit_price": 1000}])
p = w("g5.json", [bad, good])
c, o, e = run(["overdue", "--invoices", str(p), "--as-of", "2026-11-11"])
check("5 overdue: loud skip + exit 2",
      c == 2 and "skipped 1 ledger row" in e and "BAD" in e, f"exit={c}")
c, o, e = run(["cashflow", "--invoices", str(p), "--expenses",
               str(w("g5e.json", [])), "--month", "2026-11",
               "--as-of", "2026-11-11"])
check("5b cashflow warns like overdue", c == 2 and "skipped 1 ledger row" in e)

# Gap 6 — rounding (single invoice OBJECT, not a list)
p = w("g6.json", inv(items=[{"description": "J", "qty": 1,
                             "unit_price": 2.345}]))
c, o, e = run(["invoice", "--input", str(p), "--out", str(WORK / "g6.html")])
check("6a 2.345 rounds half-up to 2.35", "total ৳2.35" in o, o.strip().splitlines()[-1] if o else "")
p = w("g6b.json", inv(items=[{"description": "J", "qty": 1.005,
                              "unit_price": 100}]))
c, o, e = run(["invoice", "--input", str(p), "--out", str(WORK / "g6b.html")])
check("6b qty 1.005 kept exact (total 100.50)", "total ৳100.50" in o)

# Gap 7 — per-line tax
p = w("g7.json", inv(items=[{"description": "Part", "qty": 1,
                             "unit_price": 0.35}] * 3,
                     tax={"name": "VAT", "rate_percent": 15}))
c, o, e = run(["invoice", "--input", str(p), "--out", str(WORK / "g7.html")])
check("7 per-line tax 3×0.35 @15% = 0.15", "VAT (15.00%): ৳0.15" in o,
      [l for l in o.splitlines() if "VAT" in l])

# Gap 8 — demo receipt
c, o, e = run(["demo", "--outdir", str(WORK / "demo")])
r = (WORK / "demo" / "receipt-en.html").read_text(encoding="utf-8")
check("8 demo receipt shows paid 4,500 + balance 675",
      "Payment received: 2026-11-05" in r and "৳4,500" in r and "৳675" in r)
c, o, e = run(["receipt", "--input", str(SKILL / "samples" / "invoice-input.json"),
               "--out", str(WORK / "r0.html"), "--paid-date", "2026-11-05",
               "--amount-paid", "0"])
check("8b zero-amount receipt refused", c == 2 and "greater than 0" in e)

# Gap 9 — drafts in cashflow
draft = inv("D-1", status="draft", issue_date="2026-11-08",
            items=[{"description": "J", "qty": 1, "unit_price": 7300}])
p = w("g9.json", [draft])
c, o, e = run(["cashflow", "--invoices", str(p), "--expenses",
               str(w("g9e.json", [])), "--month", "2026-11",
               "--as-of", "2026-11-11"])
check("9 draft-only ledger: invoiced ৳0 + drafts line",
      "invoiced this month:   ৳0" in o and "drafts not yet sent:   ৳7,300" in o, f"exit={c}")

# Gap 10 — paid, no paid_date
p = w("g10.json", [inv(amount_paid=5000, status="paid")])
c, o, e = run(["cashflow", "--invoices", str(p), "--expenses",
               str(w("g10e.json", [])), "--month", "2026-11",
               "--as-of", "2026-11-11"])
check("10 paid without paid_date warns + exit 2",
      c == 2 and "no paid_date" in e, f"exit={c}")

# Gap 11 — --month
p = w("g11.json", [{"date": "2026-10-02", "category": "Materials",
                    "amount": 1800, "note": "x"},
                   {"date": "2026-11-03", "category": "Materials",
                    "amount": 5600, "note": "y"}])
c, o, e = run(["expense", "list", "--ledger", str(p), "--month", "2026-1"])
check("11 --month 2026-1 rejected", c == 2 and "YYYY-MM" in e, f"exit={c}")

# Gap 12 — real day counts
p = w("g12.json", [inv("D8", due_date="2026-11-03",
                       items=[{"description": "J", "qty": 1, "unit_price": 100}]),
                   inv("D16", due_date="2026-10-26",
                       items=[{"description": "J", "qty": 1, "unit_price": 100}])])
c, o, e = run(["overdue", "--invoices", str(p), "--as-of", "2026-11-11"])
check("12 drafts say 8 / 16 days, not 7 / 14",
      "8 days overdue" in o and "16 days overdue" in o
      and "is now 7 days overdue" not in o)

# Gap 13 — Bengali subjects
c, o, e = run(["overdue", "--invoices", str(p), "--as-of", "2026-11-11",
               "--lang", "bn", "--json"])
d = json.loads(o)
subs = [row["reminder_subject"] for row in d["invoices"]]
check("13 BN subjects say পেরিয়ে গেছে, not দিন বাকি",
      all("পেরিয়ে গেছে" in s for s in subs)
      and not any("দিন বাকি" in s for s in subs), subs)
bn = (SKILL / "samples" / "invoice-sample-bn.html").read_text(encoding="utf-8")
check("13b BN invoice: Bengali disclaimer + উপমোট + Bengali-digit dates",
      "আইনি, কর বা আর্থিক পরামর্শ নয়" in bn and "উপমোট" in bn
      and "২০২৬-১১-০২" in bn and "মোট (উপ-মোট)" not in bn)

# Gap 14 — qty
en = (SKILL / "samples" / "invoice-sample-en.html").read_text(encoding="utf-8")
check("14 qty prints '3', not '3.00'", ">3<" in en and "3.00" not in en)

# Gap 15 — duplicates + sample consistency
p = w("g15.json", [inv("DUP-1"), inv("DUP-1", due_date="2026-11-25")])
c, o, e = run(["overdue", "--invoices", str(p), "--as-of", "2026-11-11"])
check("15 duplicates warn + exit 2",
      c == 2 and "duplicate invoice number(s) DUP-1" in e, f"exit={c}")
ledger = json.loads((SKILL / "samples" / "invoices.json").read_text())
nums = {row["invoice_number"] for row in ledger}
check("15b sample inputs use INV-2026-009, not in ledger 001–008",
      "INV-2026-009" not in nums and len(nums) == 8)

# Gap 16 — date sanity
p = w("g16.json", inv(issue_date="2026-11-20", due_date="2026-11-01"))
c, o, e = run(["invoice", "--input", str(p), "--out", str(WORK / "x.html")])
check("16a due before issue rejected", c == 2 and "on or after issue_date" in e)
c, o, e = run(["receipt", "--input", str(SKILL / "samples" / "invoice-input.json"),
               "--out", str(WORK / "r.html"), "--paid-date", "2026-01-01",
               "--amount-paid", "100"])
check("16b paid before issue rejected", c == 2)
p = w("g16c.json", inv(amount_paid=6000))
c, o, e = run(["invoice", "--input", str(p), "--out", str(WORK / "x.html")])
check("16c overpayment warns on invoice cmd",
      c == 0 and "exceeds the total by ৳1,000" in e)

# Gap 17 — config fields live
c, o, e = run(["invoice", "--input",
               str(SKILL / "samples" / "invoice-input.json"),
               "--out", str(WORK / "g17.html"), "--config",
               str(SKILL / "config" / "bd.json")])
h = (WORK / "g17.html").read_text(encoding="utf-8")
check("17 config terms + BIN + PO render",
      "Terms:</strong> Net 30" in h and "Tax ID (BIN): 0000000000000" in h
      and "PO number:" in h)

# Gap 18 — verify + render (render checked separately; here: verify cmd)
c, o, e = run(["verify"])
check("18 verify command: 45 tests pass", c == 0 and "45 tests, all passed" in o, o.strip().splitlines()[-1] if o else "")

# Gap 19 — quote
q = inv("Q-2026-020", type="quote", due_date=None, valid_until="2026-11-30",
        discount_percent=10,
        items=[{"description": "J", "qty": 1, "unit_price": 12000}])
p = w("g19.json", q)
c, o, e = run(["invoice", "--input", str(p), "--out", str(WORK / "q.html")])
h = (WORK / "q.html").read_text(encoding="utf-8")
check("19 quote: no paid/balance, 'Quote number'",
      "Quote number:" in h and "Amount paid" not in h and "Balance due" not in h)
c, o, e = run(["invoice", "--input", str(p), "--out", str(WORK / "q.md"),
               "--format", "md"])
m = (WORK / "q.md").read_text(encoding="utf-8")
check("19b quote MD agrees with HTML", "Amount paid" not in m and "Balance due" not in m)

# Gap 20 — minus sign, stale touch, derived status
c, o, e = run(["cashflow", "--invoices", str(SKILL / "samples" / "invoices.json"),
               "--expenses", str(SKILL / "samples" / "expenses.json"),
               "--month", "2026-11", "--as-of", "2026-11-11"])
check("20a negative cash prints −৳4,100", "−৳4,100" in o and "৳-4,100" not in o)
c, o, e = run(["overdue", "--invoices", str(SKILL / "samples" / "invoices.json"),
               "--as-of", "2026-11-11"])
check("20b stale next touch says 'send now (was due …)'",
      "send now (was due 2026-11-10)" in o and "now (scheduled" not in o)
c, o, e = run(["overdue", "--invoices", str(SKILL / "samples" / "invoices.json"),
               "--as-of", "2026-11-11", "--json"])
d = json.loads(o)
check("20c JSON carries derived status",
      all("status" in row for row in d["invoices"])
      and d["invoices"][0]["status"] == "overdue")

fails = [r for r in results if not r[1]]
print(f"\n{len(results) - len(fails)}/{len(results)} adversarial checks passed")
sys.exit(1 if fails else 0)
