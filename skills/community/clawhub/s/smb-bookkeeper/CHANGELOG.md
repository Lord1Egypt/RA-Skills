# Changelog — smb-bookkeeper

## v0.2.0 — data re-verified 2026-11-28 (no code change)

- Vendor pricing re-verified: Wave Pro $19/mo and Invoice Ninja Pro
  $14/mo unchanged (multiple Nov 2026 sources, checked 2026-11-28).
  GitHub star count: openaccountants 513 (was 501), updated in
  SKILL.md, README.md and MEASUREMENTS.md.
- Tests re-run 2026-11-28: 45/45 green. No version bump.

## v0.2.0 — data re-verified 2026-11-21 (no code change)

- Vendor pricing re-verified: Wave Pro $19/mo and Invoice Ninja Pro
  $14/mo unchanged (multiple Nov 2026 sources). GitHub star count:
  openaccountants 501 (was 495), updated in SKILL.md, README.md and
  MEASUREMENTS.md.
- Tests re-run 2026-11-21: 45/45 green. No version bump.

## v0.2.0 — data re-verified 2026-11-17 (no code change)

- Vendor pricing re-verified: Wave Pro $19/mo and Invoice Ninja Pro
  $14/mo unchanged. GitHub star count: openaccountants 495 (was
  484), updated in SKILL.md, README.md and MEASUREMENTS.md.
- Tests re-run 2026-11-17: 45/45 green. No version bump.

## v0.2.0 — 2026-11-11

Rebuilt from the v0.1.0 adversarial review (`review-notes-v2.md`, 20
ranked gaps) and the deep-research corrections (`research-notes-v2.md`
§1, C1–C11). Every gap is fixed unless noted; the full per-gap
verdicts and the adversarial re-check (33/33 checks + 45/45 tests) are
in `MEASUREMENTS.md` §11.

### Correctness (the mandatory fixes)

- **Paid-ness comes from the balance, never the status string** (gap
  1). An invoice marked `status: "paid"` with ৳4,000 still owed now
  reports ৳4,000 owed, warns loudly, and the command exits 2.
- **Multi-currency ledgers never merge totals** (gap 2). `overdue`
  and `cashflow` report per-currency totals (৳5,000 + $100) and refuse
  a merged total and a merged net; JSON scalars are `null` when mixed,
  with `*_by_currency` maps instead.
- **The three traceback crashes are gone** (gap 3). Non-dict ledger
  rows (invoice and expense ledgers) are skipped loudly with exit 2,
  never an `AttributeError`; absurdly large amounts (≥ ~1e26) raise a
  named error (exit 2), never `decimal.InvalidOperation` — `to_money`
  and every money quantize now catch it.
- **Final-notice deadline is never in the past** (gap 4):
  `max(due + 37 days, as-of + 7 days)`.
- **Invalid ledger rows never silently vanish** (gap 5). Both ledger
  commands print a loud skip summary (stderr + stdout) and exit 2;
  `cashflow` warns like `overdue` does.
- **Money rounds half-up** (gap 6): `ROUND_HALF_UP` on all money.
  Quantities are kept exact, never rounded as money (qty 1.005 stays
  1.005; only the line total rounds).
- **Tax is now really per line** (gap 7). Discount and tax are computed
  and rounded per discounted line, then summed — 3 lines of ৳0.35 at
  15% tax ৳0.15, not ৳0.16. The docs' "per line" claim is now true.

### Documents and drafts

- **Demo receipt fixed** (gap 8): it now shows the documented partial
  payment (৳4,500 paid 2026-11-05, বাকি ৳675). A receipt with an
  amount of 0 is refused. Receipts render from their own template —
  the v0.1.0 string surgery is gone.
- **Draft invoices are not "invoiced"** (gap 9): cash flow excludes
  them from "invoiced this month" and lists them on their own line
  ("drafts not yet sent: ৳7,300"). November invoiced is ৳20,400, not
  ৳27,700.
- **Paid money with no `paid_date` is warned about** (gap 10) and the
  command exits 2 — cash flow cannot tell which month it arrived in.
- **`--month` is validated** (gap 11): `2026-1` is rejected; only a
  real `YYYY-MM` is accepted.
- **Reminder drafts state the real day counts** (gap 12): an 8-day
  invoice is told "8 days overdue", a 16-day one "16 days overdue".
- **Bengali wording fixed** (gap 13): subjects say "দিন পেরিয়ে
  গেছে" (days have passed), never "দিন বাকি" (days remaining); Nagad
  the wallet is "নগদ (মোবাইল ব্যাংকিং)", distinct from "নগদ টাকা"
  (cash); the disclaimer footer is in Bengali on Bengali documents;
  "মোট (উপ-মোট)" is now "উপমোট"; dates print in Bengali digits.
- **Quantities print plainly** (gap 14): 3, never 3.00.
- **Duplicate invoice numbers warn loudly and exit 2** (gap 15),
  in both ledger commands. The samples were fixed too: the standalone
  inputs are now INV-2026-009 (the next number after the ledger's
  001…008), and the Bengali invoice carries the same VAT as the
  English one — one invoice, one number, one total, in both languages.
- **Date sanity** (gap 16): a due date before the issue date and a
  payment before the issue date are errors (exit 2); overpaying a
  document warns on both document commands.
- **Config fields now live** (gap 17): `default_terms` fills the
  Terms line, `numbering_prefix` is checked against the invoice
  number (warning), `tax_id` fills the invoice's tax-ID line, and
  the `currency` code is used in the JSON reports. New optional
  invoice fields: `tax_id` (seller's tax registration number — in
  Bangladesh the 13-digit BIN) and `po_number` (client PO).
- **Quotes never show paid/balance** (gap 19), in HTML or Markdown,
  and the number is labelled "Quote number".
- **Small inconsistencies** (gap 20): negative money prints the
  minus first (−৳4,100) everywhere; a stale next touch says "send
  now (was due …)"; the overdue JSON carries the derived status
  (`paid` / `overdue` / `sent` / `draft`, derived from balance and
  dates, never read from a stored label) and a `next_touch_overdue`
  flag.

### Tests, verification, rendering (gap 18)

- New `tests/test_bookkeeper.py`: 45 stdlib-unittest tests (happy
  paths + every adversarial input from the review), runnable with
  `python3 scripts/bookkeeper.py verify`. Plus
  `tests/adversarial-recheck.py`: an independent 33-check sweep that
  replays the reviewer's own inputs as subprocess runs.
- The sample HTML was rendered in headless Chromium and printed to
  PDF once (2026-11-11): screenshots and PDFs in `docs/`, plus a
  6-second demo GIF. The render check caught two more defects (the
  Bengali tax label duplicated the tax name; the quote console summary
  still stated a balance due) and both were fixed.
- `MEASUREMENTS.md` §11 records the rebuild: fresh runs, the
  adversarial re-check, new file sizes and sha256.

### Research corrections applied (research-notes-v2.md §1)

- **C1 — claim narrowed.** "First Bengali/Bangladesh skill" is dead:
  OpenAccountants' `bd-bookkeeping` (484★) exists. The surviving
  claim is "the first Bengali-language skill that actually generates
  invoices, runs a বাকি ledger, and drafts the payment chase" — and
  the reference skill is credited in the README and SKILL.md.
- **C2 — VAT returns are monthly again** (ordinance gazetted 14 Oct
  2026); the old "quarterly" line is corrected wherever it appeared.
- **C3 — thresholds are converging secondary sources only** (Tk 50
  lakh / Tk 30–50 lakh at 4%), explicitly not NBR-verified
  (vat.gov.bd was unreachable; the NBR homepage carries no threshold
  text). Never hard-coded.
- **C4 — BIN is 13 digits**, not 11 (NBR homepage service listing,
  2026-11-11).
- **C5–C8 — competitor facts:** Zoho Invoice free = 500 invoices/yr
  (the "1,000/yr" figure is wrong); Zoho's free plan has no client or
  revenue cap (the 5-client/<$20K claim conflates Zoho Books Free);
  Invoice Ninja free = 5 clients, unlimited invoices, and automatic
  reminders are Pro-only; Wave Pro $19/mo, Invoice Ninja Pro $14/mo,
  FreshBooks Lite $23/mo — all confirmed against Nov 2026 checks.
- **C9 — lane unchanged:** 122 repos, leader 40★. Invoice Ninja's
  upstream repo (10,567★) is noted as the project, not a skill.
- **C10 — Bakir Khata:** free plan = 10 customers; Premium from BDT
  500/year; 4.4★, 15K+ reviews (Google Play).
- **C11 — Xero Q2 2026:** US small businesses waited 29.3 days on
  average to be paid, ~9 days past due.

### Deferred (with reasons — see MEASUREMENTS.md §11.7)

- **Payables (money you owe)** — the highest-value missing piece
  (research §9.1 must-have #5). Needs a supplier-credit model; out
  of the v0.1.0→v0.2.0 correctness scope.
- **Multi-payment tracking** (`payments: []` list) — same reason;
  `amount_paid` stays a single field, documented honestly.
- **Recurring invoices, late-fee calculation, accountant export,
  per-client totals, multi-currency FX** — honestly deferred, listed
  in SKILL.md.
- **Native Bengali business-owner review** of the wording — still
  open; the review's concrete findings are fixed, but no native
  read-through has happened.
- **The 21-day reminder touch** — folded into the 14→30 gap by
  design, documented in SKILL.md.

### Fix round — QA test pass #2 findings (2026-11-11, still v0.2.0)

No version bump. Independent QA pass #2 (§12.5) found one minor
fail and three nits; all four are fixed, details in
`MEASUREMENTS.md` §13.

- **Receipt never shows a negative "Balance due".** An overpaid
  document now renders an `Overpaid by ৳X` row (EN "Overpaid by",
  BN "অতিরিক্ত পরিশোধ") instead of `Balance due −৳X` — in both the
  HTML and the Markdown renderer. The loud overpayment warnings on
  both document commands are unchanged.
- **"Empty ledger" sentence corrected in SKILL.md.** Only the
  expense list uses those words; `overdue` and `cashflow` print
  honest zeros. The sentence now says so.
- **MEASUREMENTS.md §9 labelled v0.1.0-era.** Its "No
  browser/print test" bullet is struck through and marked closed in
  v0.2.0 (see §11.6, headless-Chromium render check).
- **`qty: 0` line warns.** An invoice whose lines all have quantity
  0 now prints the same kind of warning as a zero-item invoice;
  mixed quantities do not trigger it.
- **Console summaries fixed too (coordinator follow-up).** The
  `invoice` / `receipt` console summaries printed the same negative
  `balance due (বাকি) −৳X` next to the loud overpayment warning;
  they now print `overpaid by (অতিরিক্ত পরিশোধ) ৳X` instead.
  Verified live on both commands; normal output unchanged.

Re-runs after the fix round: `verify` 45/45, adversarial recheck
33/33, overpayment receipt repro shows "Overpaid by ৳1,000" (EN and
BN), demo 0.081 s, shipped EN/BN invoice and demo receipt samples
still byte-identical on regeneration.

## v0.1.0 — 2026-11-11

First sample: invoice/quote/receipt generation, expense log + CSV
export, overdue tracker with 6-stage English/Bengali reminder drafts,
cash-flow view, demo command, Bangladesh + US configs, 11 sample
files, full measurements, independent QA pass (25/25 after two
cosmetic fixes). Shipped with the defects the v0.2.0 adversarial
review found — see `review-notes-v2.md`.
