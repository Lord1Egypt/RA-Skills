# Adversarial Review — SMB Invoice + Bookkeeping v0.1.0 (sample)

**Reviewer:** adversarial reviewer (did not build the skill)
**Date:** 2026-11-11
**Scope:** `~/workspace/custom-skills/smb-bookkeeper/` — `scripts/bookkeeper.py`
(1,080 lines, sha256 `8c367d79caa4f924aa8fb3be04b5fae5b42a7bbf12276595b04fa7ce58f2c104`),
`SKILL.md`, `README.md`, `MEASUREMENTS.md`, `skill.yaml`, `config/`,
`samples/` (11 files), `research-notes.md`.
**Method:** ran the script on the shipped samples and on my own adversarial
inputs; every claimed number re-checked by hand; every defect below was
reproduced live (exit codes and outputs quoted). No files were modified.
No browser/print rendering was possible from this session — that gap
remains open (see gap 18).

## Verdict

**Not shippable as "ultra super quality" yet. Shippable as an honest v0.1.0
sample only after gaps 1–6 are fixed.** The core math on the clean sample
data is correct, and the docs are unusually honest. But a money tool that
(1) silently erases ৳4,000 of real money owed when a status string says
"paid", (2) adds taka and dollars into one meaningless total, and
(3) crashes with a Python traceback on three plausible bad inputs is not
trustworthy with a real ledger yet. The "25/25 QA" claim is accurate for
what that QA pass tested — but its scope was narrow: it never fed the
script a non-dict ledger row, a huge amount, a mixed-currency ledger, a
partially-paid "paid" invoice, or a >37-day-overdue final notice. This
review found 20 gaps; the top 6 are correctness defects, not polish.

## Claimed numbers — verification table

| # | Claim | Verdict |
|---|---|---|
| 1 | Invoice EN: subtotal ৳4,500 + VAT ৳675 (15%) = ৳5,175 | **VERIFIED**, live run + hand-check (3 × 1,500 = 4,500; 15% = 675) |
| 2 | Receipt: partial ৳4,500 on ৳5,175 → বাকি ৳675 | **VERIFIED via CLI**, live run. **BUT the `demo` receipt is broken** — gap 8. The shipped `samples/receipt-sample.html` is correct; the demo's is not. |
| 3 | Overdue as of 2026-11-11: 6 open owed ৳48,650; 4 overdue ৳28,250 | **VERIFIED**, live run + hand-check (8,500+6,200+3,750+9,800+5,400+15,000 = 48,650; overdue subset = 28,250) |
| 4 | Cash flow Nov 2026 net −৳4,100 | **VERIFIED** arithmetic (4,500 − 8,600), but the display is `৳-4,100`, not `−৳4,100` as SKILL.md/MEASUREMENTS write it — and "invoiced ৳27,700" includes a ৳7,300 **draft** (gap 9) |
| 5 | 12 expenses totalling ৳22,870 | **VERIFIED**, live run + hand-check (Oct ৳14,270 + Nov ৳8,600) |
| 6 | Demo ~0.07 s | **VERIFIED** (0.072–0.074 s real time, 3 runs) |
| 7 | Edge cases: empty ledgers, zero-item invoice, 10% discount quote, overdue boundaries, tax-inclusive math, 6 invalid inputs exit 2 | **VERIFIED as claimed** (quote 12,000 → 10,800; ৳1,150 gross → ৳150 VAT; boundaries 1/0/−1/7/30 days map correctly; all 6 invalid inputs exit 2). **BUT the invalid-input set is incomplete** — gaps 3 and 5 add crash/silent-drop vectors the QA pass never tried |

Net: **7 of 7 claimed groups verify on the happy path.** Every gap below
is something the claims do not cover, or a place where the claim and the
code disagree.

---

## Ranked gap list (most serious first)

### 1. CRITICAL — `status: "paid"` erases real money owed
**File:** `scripts/bookkeeper.py`, `_invoice_status`, lines 771–785
(esp. 777–779).

```python
open_balance = comp["balance"] if status != "draft" else Decimal("0")
if status == "paid" or comp["balance"] <= 0:
    open_balance = Decimal("0")
```

**Reproduced:** a ledger invoice totalling ৳5,000 with `amount_paid: 1000`
and `status: "paid"` reports `open invoices: 0 | owed to you (বাকি): 0`.
৳4,000 the client still owes simply vanishes from every report — no
warning, exit 0. The status string overrides the arithmetic.
**Fix:** derive "paid" from the balance, never from the string alone:
`open_balance = max(balance, 0)` unless status is draft; if
`status == "paid"` and `balance > 0`, treat it as a data error — warn
loudly and count the balance. A money report must never let a label
delete money.

### 2. CRITICAL — multi-currency ledgers silently produce a meaningless total
**Files:** `scripts/bookkeeper.py` lines 836–841 (`overdue`), 927–932
(`cashflow`).

**Reproduced:** a ledger with one ৳5,000 invoice and one $100 invoice:
- `overdue` prints `owed to you (বাকি): 5,100` — a bare number with **no
  currency symbol**. 5,100 of what? Taka plus dollars is not a number.
- `cashflow` is worse: it prints `invoiced this month: $5,100` and
  `owed to you (বাকি): $5,100` — the **last invoice's symbol wins**
  (line 927: `symbol = st["comp"]["symbol"] or symbol`), silently
  labelling a mixed sum as dollars.

The `overdue` symbol-stripping (line 841) was the §11 fix for QA note A
— it fixed the cosmetic case and papered over the real one.
**Fix:** refuse to sum across currencies, or split every total per
currency (`৳5,000 + $100`, separate lines). Never print a bare or
wrongly-labelled sum. The skill's own docs promise multi-currency is
"not in v1" — but "not supported" must mean "refuses", not "adds them
up wrong".

### 3. HIGH — three crash vectors: full Python traceback, exit 1
The "6 invalid inputs exit 2" claim holds only for the six inputs QA
tried. These three crash:

**(a) Non-dict row in the invoice ledger** — `cmd_overdue`, line 826:
```python
print(f"warning: skipping {inv.get('invoice_number', '?')}: " ...)
```
A ledger containing `"oops"` (a string) instead of an object raises
`AttributeError: 'str' object has no attribute 'get'` → traceback,
exit 1. A hand-edited JSON ledger with one typo'd row kills the whole
overdue report.

**(b) Non-dict row in the expense ledger** — `cmd_expense_list`,
line 739 (`to_money(e.get("amount", 0), ...)`): same `AttributeError`,
traceback, exit 1.

**(c) Absurdly large amount (≥ ~1e26)** — `to_money`, lines 258–269:
`Decimal.quantize` raises `decimal.InvalidOperation`, which is **not**
a `ValueError` subclass, so none of the `except ValueError` guards catch
it. Reproduced: invoice with `unit_price: 1e30` → traceback at
`validate_invoice` (line 624 path); `expense list` on a ledger with
`amount: 1e30` → traceback at line 739; `expense add` onto such a ledger
→ traceback at line 714 (the total sum). `main` (lines 1073–1075) catches
only `ValueError` and `BrokenPipeError`. (1e20 works; the cliff is the
28-digit default Decimal context.)

**Fix:** catch `InvalidOperation` inside `to_money` and return a named
error; guard every ledger-row access with `isinstance(row, dict)` and
skip-or-fail with a named error, never a traceback. Add these three
inputs to the invalid-input test set (there is currently no test file
at all — gap 18).

### 4. HIGH — final-notice deadline can be a date in the past
**File:** `scripts/bookkeeper.py`, `draft_reminder`, line 799:
```python
deadline = due + _dt.timedelta(days=37) if stage == "final" else next_touch
```

**Reproduced:** invoice due 2026-10-01 (41 days overdue as of
2026-11-11) gets a final notice saying *"If payment is not received by
2026-11-07…"* — four days **before** the report date. The owner would
send a demand whose deadline already passed; the client can read the
date. SKILL.md promises "The final notice gives a deadline 7 days out"
— true only for invoices 30–37 days overdue, false for every older one
(the exact invoices most likely to reach final notice).
**Fix:** `deadline = max(due + 37 days, as_of + 7 days)`.

### 5. HIGH — invalid ledger rows silently dropped from money totals, exit 0
**Files:** `scripts/bookkeeper.py`, `cmd_overdue` ~lines 822–828,
`cmd_cashflow` ~line 924.

**Reproduced:** a 2-invoice ledger where one has `due_date:
"not-a-date"` and totals ৳5,000: `overdue` reports owed ৳1,000 with
only a stderr warning and **exit 0**; `cashflow` drops the same invoice
with **no warning at all** (`if validate_invoice(inv): continue` —
silent). A money report that quietly omits money is worse than one
that refuses to run.
**Fix:** both commands must print a loud summary (`⚠ 1 invoice skipped:
…`) and cashflow must warn like overdue does; consider exit 2 when any
row is skipped, or at minimum a non-zero exit when the skipped rows
carry money.

### 6. HIGH — banker's rounding on money (and quantities treated as money)
**File:** `scripts/bookkeeper.py`, `to_money`, lines 258–269:
`amount.quantize(Decimal("0.01"))` — no rounding argument, so the
default `ROUND_HALF_EVEN` (banker's rounding) applies.

**Reproduced:** `unit_price: 2.345` → subtotal **৳2.34** (half-up would
be ৳2.35); `receipt --amount-paid 4500.005` → paid **৳4,500**
(half-up: ৳4,500.01). A shop owner hand-checking with a calculator will
find 1-paisa diffs and lose trust — money convention is half-up, not
banker's. The same quantize is applied to **quantities**: `qty: 1.005`
→ `1.00`, so a bulk quantity silently loses 0.5% (line 414 quantizes
line totals from the already-rounded qty).
**Fix:** `quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)` for all
money; do **not** quantize quantities to 2 dp at all (keep up to 3–4 dp
or exact), and document the rounding rule in SKILL.md.

### 7. HIGH — "tax applied per line" is false; the code taxes the aggregate
**Files:** `SKILL.md` lines 88–89 ("tax is applied **per line on the
discounted amount**, the way Wave / Xero / FreshBooks do it") and line
104; `scripts/bookkeeper.py` docstring lines 402–404 (same claim);
`compute_invoice` lines 421–430 (the reality).

The code computes discount on the subtotal, then **one** tax on the
aggregate taxable amount. **Reproduced:** 3 lines of ৳0.35 at 15% VAT
→ tax **৳0.16**; true per-line tax is ৳0.05 × 3 = **৳0.15**. The
difference is 1 paisa here and grows with line count; the docs' flagship
"we copy Wave/Xero exactly" claim is wrong in the one place it matters.
**Fix:** either implement per-line tax (tax per discounted line, rounded
per line, then summed — and show it), or correct SKILL.md, the docstring
and MEASUREMENTS.md to say "tax on the discounted subtotal" and stop
claiming parity with Wave/Xero on this point.

### 8. HIGH — the `demo` receipt is a receipt for nothing
**Files:** `scripts/bookkeeper.py`, `cmd_demo` ~lines 985–990;
`render_invoice_html` line 495; `render_receipt_html` lines 599–610.

The demo builds its receipt from the sample invoice **without setting
`amount_paid`**, so `comp["amount_paid"] == 0` and `doc_type ==
"receipt"`, and line 495 (`if comp["amount_paid"] > 0 or doc_type ==
"invoice"`) hides the paid/balance rows entirely. **Reproduced**
(`demo --outdir /tmp/audit/demo`): `receipt-en.html` says
"Payment received: 2026-11-05", shows Total due ৳5,175, and states
**no amount paid and no balance at all**. The demo is the first thing a
new user runs — its receipt is a nonsense document, and MEASUREMENTS.md
§6 never inspects the demo receipt's contents (it only lists the
`[ok]` lines). The shipped `samples/receipt-sample.html` (built via the
CLI with `--amount-paid 4500`) is correct, which is why QA missed this.
**Fix:** the demo receipt must use the documented partial payment
(৳4,500 paid 2026-11-05, বাকি ৳675); and a receipt with `amount_paid
== 0` should refuse or warn instead of printing a payment
confirmation for ৳0.

### 9. MEDIUM — draft invoices counted as "invoiced" in cash flow
**File:** `scripts/bookkeeper.py`, `cmd_cashflow` lines 927–932.

**Reproduced:** a ledger containing only draft INV-008 (৳7,300) reports
`invoiced this month: ৳7,300` **and** `owed to you (বাকি): ৳0` in the
*same report* — an invoice that was never sent counts as invoiced but
not as owed. The sample's headline "invoiced ৳27,700" = 5,400 + 15,000 +
**7,300 draft**. `samples/README.md` admits the draft is included in
passing; SKILL.md's cash-flow section never says so, while its overdue
section proudly says drafts are excluded from "owed". One report, two
different draft rules.
**Fix:** exclude drafts from "invoiced" (or add an explicit `drafts
not yet sent: ৳7,300` line so the number is honest).

### 10. MEDIUM — paid money with no `paid_date` is invisible in cash flow
**File:** `scripts/bookkeeper.py`, `cmd_cashflow` lines 931–932:
received is counted only when `paid_date` falls in the month.

**Reproduced:** an invoice with `status: "paid"`, `amount_paid: 5000`
and **no `paid_date`** reports `money in (paid): ৳0` in **every**
month, while "owed" is correctly ৳0 — the ৳5,000 exists nowhere in the
cash-flow view. Nothing in `validate_invoice` requires `paid_date`
when `amount_paid > 0`.
**Fix:** warn (or error) when `amount_paid > 0` and `paid_date` is
missing; or count such payments in the issue month flagged as
"paid date unknown".

### 11. MEDIUM — `--month` is a raw prefix match, not a validated `YYYY-MM`
**Files:** `scripts/bookkeeper.py` line 728 (`expense list`), lines
929–935 (`cashflow`): `str(date).startswith(month)`.

**Reproduced:** `--month 2026-1` matches **both** October and November:
`expense list` returns all 12 rows totalling ৳22,870 labelled
"2026-1"; `cashflow --month 2026-1` reports invoiced ৳60,450,
expenses ৳22,870, net −৳18,370 — two months silently merged under a
meaningless label. A one-character typo (`2026-1` for `2026-11`)
produces confidently wrong numbers, exit 0.
**Fix:** validate `--month` against `^\d{4}-\d{2}$` (and a real
calendar month) and exit 2 otherwise, in both commands.

### 12. MEDIUM — reminder drafts state wrong day counts
**File:** `scripts/bookkeeper.py`, `DRAFTS_EN` lines ~131–164.

The 7-day and 14-day templates hard-code the stage number instead of
the actual overdue days. **Reproduced from the shipped samples:**
INV-2026-004 is **8 days** overdue, its draft says *"is now 7 days
overdue"*; INV-2026-003 is **16 days** overdue, its draft says *"14
days overdue"*. A client who checks the due date sees a wrong fact in a
message from the business. (The final-notice body has the same shape:
*"remains unpaid after 30 days"* for a 35-day invoice is true but
imprecise; the deadline defect is gap 4.)
**Fix:** interpolate the real `days_overdue` into every draft subject
and body.

### 13. MEDIUM — Bengali subject lines say the opposite of what they mean
**Files:** `scripts/bookkeeper.py`, `DRAFTS_BN` lines ~166–196;
`LABELS_BN` lines ~198–222; `render_invoice_html` footer.

Three separate Bengali problems, all visible on the shipped outputs:

1. **"৭ দিন বাকি" means "7 days remaining"** — the 7-day, 14-day and
   final-notice subjects read `ইনভয়েস #… — ৳6,200, ৭ দিন বাকি` /
   `১৪ দিন বাকি` / `৩০ দিনের বেশি বাকি`. To a Bengali reader, বাকি
   here parses as *time left to pay* — the exact opposite of "7 days
   past due". It should be `৭ দিন পেরিয়ে গেছে` / `৭ দিন দেরি হয়েছে`.
   MEASUREMENTS.md §9 already admits "Bengali wording was not reviewed
   by a native Bengali business owner" — this is the concrete cost of
   that gap. Note the research notes (§8.3) supplied correct wording
   ("এখনো পাইনি", "দেওয়ার কথা ছিল") and the code partly follows it in
   the *bodies* but not the *subjects*.
2. **"নগদ" twice, two meanings** — the BN payment line reads
   `বিকাশ, নগদ, রকেট, ব্যাংক ট্রান্সফার, নগদ টাকা`: "নগদ" (Nagad the
   mobile-banking service) and "নগদ টাকা" (cash) side by side. In
   English it is unambiguous (Nagad vs Cash); in Bengali it is
   confusing. Fix: label Nagad distinctly (e.g. `নগদ (মোবাইল ব্যাংকিং)`)
   or reorder.
3. **The disclaimer footer on the Bengali invoice is English-only.**
   The most important text on the document — "not legal/tax/financial
   advice" — is unreadable to the non-English-reading shop owner the
   Bengali template is for, even though SKILL.md claims "every field
   label in Bengali". Fix: a Bengali disclaimer translation in the BN
   template. Smaller nits in the same file: `মোট (উপ-মোট)` is a
   transliteration, not natural Bengali (use `মোট` / `উপমোট`); dates
   print as ISO `2026-11-02` on a Bengali invoice; the pre-due draft's
   `কোনো সাহায্য লাগলে জানাবেন` ("let me know if you need any help")
   is odd inside a payment reminder.

### 14. MEDIUM — quantities print as "3.00"
**File:** `scripts/bookkeeper.py`, `render_invoice_html` ~lines 469–474:
```python
qty=(f"{line['qty']:,}" if line['qty'] == line['qty'].to_integral_value()
     else f"{line['qty']}"),
```
`Decimal('3.00')` formats with `:,` as `3.00` — the exponent is
preserved. **Reproduced in all three shipped outputs:**
`samples/invoice-sample-en.html`, `invoice-sample-bn.html` and the
Markdown output all show `3.00` ceiling fans (`পরিমাণ: 3.00`). A
professional invoice never shows "3.00" for a count of 3.
**Fix:** strip trailing zeros (`normalize()` / format with `f` and
rstrip) for integral quantities; keep decimals only when real.

### 15. MEDIUM — duplicate invoice numbers accepted silently
**Files:** `scripts/bookkeeper.py`, `cmd_overdue` / `cmd_cashflow`
(no duplicate check anywhere).

**Reproduced:** two ledger entries both numbered `DUP-1` (৳5,000 and
৳7,000, different due dates) are both counted — owed ৳12,000, two
reminder drafts for the same number — with no warning. SKILL.md itself
says "Never skip or reuse a number — a gap or duplicate looks like
missing income or an invented expense at tax time", and then lists
duplicate rejection under "what v0.1.0 still does not cover". But
silently *double-counting* a duplicate is worse than merely not
rejecting it: the overdue total is wrong and the owner is never told.
**Fix:** warn (ideally exit 2) on duplicate `invoice_number` in ledger
commands. Note the samples themselves set a bad example: `INV-2026-001`
exists in **three** places with **two different totals** — ৳5,175 with
VAT in `samples/invoice-input.json`, ৳4,500 with no tax at all in
`samples/invoices.json` (same number, same client, same items), and
৳4,500 in the BN input. A user diffing the samples will conclude the
skill cannot keep its own numbers straight.

### 16. LOW — no date-sanity validation
**File:** `scripts/bookkeeper.py`, `validate_invoice` lines 308–379.

**Reproduced, all accepted with exit 0:** an invoice with `due_date`
*before* `issue_date` (2026-11-20 issued, due 2026-11-01); a receipt
with `--paid-date 2026-01-01` against an invoice issued 2026-11-02;
an invoice with `amount_paid` above the total (balance `৳-500`) via the
`invoice` command with **no warning** (the `receipt` command at least
warns on overpayment, lines ~671–675 — the `invoice` command does not).
**Fix:** `due_date >= issue_date`, `paid_date >= issue_date`, and warn
on overpayment in both commands (a receipt should never show
"Balance due: ৳-825").

### 17. LOW — dead config fields; research-promised fields missing
**File:** `scripts/bookkeeper.py`, `apply_config` lines 381–398.

`apply_config` reads only `currency`, `currency_symbol`,
`payment_methods`, `payment_details`, `tax_label`. It never reads
`numbering_prefix` or `default_terms` (both present in `config/bd.json`
and `config/us.json`), and `currency` is copied onto the invoice but
never used anywhere — only `currency_symbol` is rendered. So the
"country preset" is mostly inert: a user editing `numbering_prefix`
or `default_terms` changes nothing, silently. Separately, research
notes §3.1 field 9 requires the seller's **tax registration number
(BIN)** on a VAT invoice, and §3.1 extras name a client **PO number**
and early-payment discount — none has a field in the input, template,
or config. A VAT-registered Bangladeshi business cannot issue a
compliant Mushak-6.3-style invoice from this skill.
**Fix:** implement the config fields the files advertise (or delete
them), and add optional `tax_id` / `po_number` fields to the invoice
model and template.

### 18. LOW — no tests, no `verify` command, no print/visual check
**Missing:** there is no test file and no `verify` command anywhere in
the skill, although research notes §7.2.6 explicitly prescribes
"small verifiable scripts with tests … a `verify` command" as what
separates this from the 40★ trade skill. MEASUREMENTS.md §9 honestly
admits: "No browser/print test. The HTML was parsed, not rendered in a
browser or printed to PDF … untested on a machine without that font."
The README also ships **no screenshots and no 30-second demo GIF**,
although research §7.2.1/§7.2.4 calls the Bengali invoice screenshot
"the most shareable asset this skill has" and the README's star case
rests on it. A skill whose main organic-star mechanism is "the thing a
user screenshots and shares" has never been screenshotted by its own
builders.
**Fix:** add a `tests/` + `verify` command covering gaps 1–7 and
11–16; render the HTML in a real browser and print-to-PDF once;
add the EN + BN invoice screenshots and a demo GIF to the README.

### 19. LOW — quote rendering contradicts the lifecycle
**Files:** `scripts/bookkeeper.py`, `render_invoice_md` ~lines 638–642
(always appends Amount paid + Balance due, even for quotes);
`render_invoice_html` labels the number "Invoice number" on a quote.

**Reproduced:** the 10%-discount quote (12,000 → 10,800) in Markdown
shows `**Amount paid:** ৳0` / `**Balance due (বাকি):** ৳900` — a quote
is a proposal, nothing is owed yet; showing a balance due is wrong.
The HTML quote hides those rows (line 495) but labels its number
"Invoice number: T-001" under an `<h1>Quotation</h1>`. The two
renderers disagree with each other.
**Fix:** quotes must never show paid/balance rows in either format, and
the number label must read "Quote number" for quotes.

### 20. LOW — small inconsistencies that erode trust
- **Minus-sign placement, three ways:** cashflow prints `৳-4,100`
  (`fmt_money`, lines 272–278, puts the symbol before the minus);
  SKILL.md and MEASUREMENTS.md write `−৳4,100`; the discount line
  prints `-৳100`. Pick one (minus before symbol, the Bengali/English
  convention) and use it everywhere.
- **Stale "next touch" labels:** a 90-day-overdue invoice prints
  `next touch: now (scheduled 2026-09-19)` — "now" with a two-month-old
  date. The JSON `next_touch` carries the same stale past date with no
  flag. Label overdue touches as "send now (was due …)" instead.
- **No status lifecycle:** `status: "overdue"` is an accepted value
  (line ~373) but nothing ever computes or sets it — the overdue report
  does not update the ledger, so status and reality drift (see gap 1).
  Either compute status from dates/balance or drop the field.
- **File-size drift in the brief:** `bookkeeper.py` is 1,080 lines,
  not 1,075 as briefed; trivial, but MEASUREMENTS.md §10.2 also quotes
  51,079 B while the shipped file is 51,449 B (the §11 fix) — the
  measurements file should state its own byte count post-fix.
- **Receipt string surgery:** `render_receipt_html` (lines 599–610)
  builds a receipt by `str.replace` on the rendered invoice HTML. It
  works today, but it is fragile (it silently does nothing if the
  target line ever changes) and it is why gap 8's missing paid rows
  went unnoticed. Render the receipt from its own template.

---

## What is missing vs the research (ranked by value to a real user)

Research notes §9.1's eight must-haves: 6 delivered, 2 partial.
§9.2's nice-to-haves: 1 of 6 delivered (receipt). Ranked:

1. **Money you owe / payables (must-have #5, only 3/4 delivered).**
   Research: cash flow = money in, money out, money owed **to you**,
   **money you owe**. The skill prints "not tracked in v0.1.0" and
   stops. A shop owner who buys materials on credit sees a flattering
   net cash number that ignores the supplier bill coming due. Highest-
   value missing piece after the correctness fixes.
2. **Per-line tax (must-have #6).** Claimed, not implemented — gap 7.
3. **Tax registration number / BIN (research §3.1 field 9).** Without
   it a VAT invoice is not a valid tax invoice in Bangladesh — gap 17.
4. **Duplicate-number rejection (research §3.1 field 2, §3.2).**
   Admitted missing; currently silently double-counts — gap 15.
5. **Partial-payment tracking across multiple payments.** SKILL.md
   admits `amount_paid` is a single field and a second payment
   overwrites the first. For a skill whose centre of gravity is chasing
   বাকি, losing payment history is a real hole: keep a `payments: []`
   list (date + amount) and derive `amount_paid`.
6. **Recurring invoices + late-fee calculation (§9.2).** Both honestly
   deferred; late fees matter because the 14-day/final drafts already
   *mention* a late fee the skill cannot compute — the draft promises
   a number the tool cannot produce.
7. **Client list with per-client totals / "who owes me most" (§9.2).**
   Cheap to build on the existing ledger scan; high value for the
   daily "who do I chase first" question.
8. **Monthly summary export for the accountant (§9.2) + `verify`
   command (§7.2.6).** Both deferred; the export is one CSV away from
   the existing expense export.
9. **Multi-currency with FX notes (§9.2).** Listed as a nice-to-have,
   but the current behaviour (gap 2) makes this a defect first and a
   feature second: refuse mixed ledgers until FX exists.

Also unfulfilled from the research: the 21-day reminder touch (§4.1
consensus table has 7 touches; the skill ships 6 stages and jumps
14 → 30 days) — minor, defensible, but the SKILL.md "5-stage
consensus" wording should say which source's 5 and why the 21-day
touch was dropped.

---

## Per-piece grades (bar: token-guard v1.0.0, skill-auditor v0.2.0)

| Piece | Grade | Why, and what would make it excellent |
|---|---|---|
| `scripts/bookkeeper.py` | **C+** | Clean structure, good Decimal intent, HTML escaping correct, validation mostly strict. But: 3 traceback vectors, status-erases-money, mixed-currency sums, banker's rounding, aggregate-not-per-line tax, demo receipt for ৳0, no tests. Excellent = gaps 1–7, 11, 15–16 fixed + a test suite + `verify`. |
| `SKILL.md` (17,105 B) | **B** | Best honesty sections of the three skills; clear workflow; good "what it is not". But nearly **2× the bar's length** (token-guard 10,242 B; skill-auditor 9,185 B) with repetition (pain stats restated in SKILL.md + README + MEASUREMENTS), and it states a false tax claim ("per line", lines 88–89). Excellent = cut ~30% (move stats to README/MEASUREMENTS only), fix the tax claim, add the rounding rule and the draft-in-cashflow disclosure. |
| `README.md` (9,363 B) | **B+** | Clean quick-start, honest limits, real measured numbers. But no screenshots/GIF (research §7.2.4 calls the Bengali invoice screenshot the most shareable asset), no print verification, and it repeats SKILL.md's stats verbatim. Excellent = EN + BN invoice screenshots, 30-s demo GIF, one-line honest disclosure that drafts are counted in "invoiced". |
| `samples/` (11 files) | **B** | Hand-verified totals all check out; shipped outputs byte-reproducible from fresh runs (verified: `overdue-sample.json`, `expenses-sample.csv`, both invoice HTMLs identical); `samples/README.md` hand-checks are accurate. But INV-2026-001 has two different totals across files (gap 15); EN/BN "same job" invoices differ (৳5,175 vs ৳4,500, same number); shipped HTML shows `3.00` quantities (gap 14). Excellent = one consistent sample business ledger, EN/BN parity, fixed quantities. |
| `MEASUREMENTS.md` (38,758 B) | **A−** | The strongest document in the skill: real runs, hand-checks, an honest §9 gaps section, a real QA pass that admitted a MINOR FAIL and fixed it with a recorded sha256 (verified: shipped file matches the §11 hash exactly). But §6 never inspects the demo receipt (gap 8), the §3 quote was only made accurate by a post-hoc fix, and it does not cover any of gaps 1–7, 11–16. Excellent = extend the QA table with the adversarial cases in this review and re-run after fixes. |
| `research-notes.md` (380 lines) | **A** | Deep, sourced, honest limits (§10), correct corrections to the dossier (Bengali apps exist; lane is wider than implied). The build — not the research — is where the shortfall is. |
| `skill.yaml` / `config/` | **B** | `skill.yaml` is clean and accurate. Configs are honest about rates (`tax_rate_percent: null`) but carry dead fields the script never reads (gap 17). |

## On the "25/25 QA" claim

Accurate for its scope, and the scope was genuinely independent — the QA
tester re-ran everything fresh, admitted a MINOR FAIL (note A) and a nit
(note B), and the coordinator's fix is verifiable (sha256 matches §11).
But the QA table's 25 checks are all happy-path or documented-input
checks. None of them: fed a non-dict ledger row, fed a 1e30 amount,
mixed currencies, marked an invoice "paid" with a partial payment,
asked for a final notice on a >37-day-overdue invoice, ran `demo` and
read the receipt it produced, or passed `--month 2026-1`. A QA pass
that only tests what the builder already documented will always pass.
The next QA pass should start from this review's gap list.

## What this review did not do

- No fixes applied, no files edited, nothing pushed (per task).
- No browser/print rendering of the HTML (not possible from this
  session) — margins, Bengali font fallback on a machine without
  Noto Sans Bengali, and print-to-PDF output remain unverified, as
  MEASUREMENTS.md §9 already states.
- No live re-verification of the research's external claims (star
  counts, VAT rate, late-payment statistics) — those were taken as
  cited; only the skill's own numbers and behaviour were tested.
