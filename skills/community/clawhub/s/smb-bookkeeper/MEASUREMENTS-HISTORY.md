# SMB Invoice + Bookkeeping — Measurement History (v0.1.0 → v0.2.0)

Detail for `MEASUREMENTS.md`: the superseded v0.1.0 runs, the two
independent QA passes, the 20-gap adversarial table, and the fix
rounds, all from 2026-11-11 unless dated otherwise. Current numbers
live in `MEASUREMENTS.md`; where this file disagrees with it, this
file is history.

## v0.1.0 as first shipped (2026-11-11)

Sample invoice was `INV-2026-001`: English subtotal ৳4,500
(3 × ৳1,500), VAT 15% ৳675, total/balance ৳5,175. The Bengali sample
was the same job with no tax, total ৳4,500 — later judged a defect
(gap 15) because EN and BN should match. Markdown format produced the
same English totals. Receipt: ৳4,500 paid 2026-11-05 against ৳5,175,
বাকি ৳675, a partial payment on purpose.

Overdue as of 2026-11-11 already gave the current totals: 6 open,
owed ৳48,650; 4 overdue, ৳28,250; buckets 1-30 days: 3, 31-60: 1,
current: 2. Differences from v0.2.0: the final-notice subject said
"30+ days overdue" with deadline 2026-11-13 (due + 37 days) instead
of the real 35 days and 2026-11-18; past next-touches printed
`now (scheduled …)` instead of `send now (was due …)` / `today`;
Bengali subjects said "দিন বাকি" (days remaining) for overdue
invoices. Two bugs were caught and fixed during the v0.1.0 re-run
itself: a pre-due next-touch in the past printed as if future, and
an invoice due on the report date labelled "(not yet due)" instead
of "(due today)".

Expenses were already final: 12 rows, total ৳22,870 (October
৳14,270, November ৳8,600; Materials ৳16,650, Rent ৳3,000, Transport
৳950, Tools ৳950, Labour ৳800, Meals ৳320, Mobile/internet ৳200).
Rows: 2026-10-02 Materials 1,800 copper wire; 10-04 Transport 350;
10-06 Materials 4,200 circuit breakers; 10-09 Tools 950; 10-12
Mobile/internet 200; 10-15 Materials 3,600 LED panels; 10-18 Labour
800; 10-22 Transport 600; 10-25 Materials 1,450; 10-28 Meals 320;
11-03 Materials 5,600 ceiling fans; 11-06 Rent 3,000. Add on a
throwaway copy: 13 rows, ৳24,070. CSV export: 13 lines (header +
12), saved as `samples/expenses-sample.csv`.

Cash flow November 2026 said invoiced ৳27,700 — that wrongly
included the ৳7,300 draft INV-2026-008 (gap 9); v0.2.0 says ৳20,400
with drafts listed separately. Money in ৳4,500, out ৳8,600, net
printed `৳-4,100` (minus after the symbol; now `−৳4,100`), owed
৳48,650, payables not tracked. October: invoiced ৳32,750, in ৳0,
out ৳14,270, net −৳14,270. Money in is counted by `paid_date`
(INV-2026-001 paid 2026-11-04), not issue date.

Demo ran in 0.072 s, wrote only into `--outdir`, left `samples/`
untouched — but nobody inspected the demo receipt (gap 8).

Edge cases verified in v0.1.0 and still true: empty ledgers exit 0
with honest zeros; zero-item invoice total ৳0 with a warning, exit
0; 10% discount quote ৳12,000 → ৳10,800 with `<h1>Quotation</h1>`;
overdue boundaries 1/0/−1/7/30 days map to nudge/due-today/pre-due/
7-day/final (30 days is final, not 14-day); tax-inclusive ৳1,150
extracts ৳150 VAT (1,150 × 15 ÷ 115, formula from ArthiKalap,
updated 25 Jul 2026), total unchanged; invalid inputs exit 2 with
named errors and nothing written (missing `due_date`, tax rate over
100, negative expense amount, unknown category — the error lists
Materials, Transport, Tools, Mobile/internet, Meals, Rent, Labour,
Packaging, Other — wrong date format, malformed JSON, missing
file).

Trust checks, still true: no network code (`urllib`, `requests`,
`socket`, `http.client`, `subprocess`, `os.system`, `eval(`, `exec(`
all absent); stdlib imports only; no credentials in `scripts/`,
`config/`, `samples/`, `skill.yaml`; sample names carry "— SAMPLE",
phone `01XXX-XXXXXX`, email `rahim.electric.sample@example.com`.
Two GitHub API searches on 2026-11-11 (`bangla+invoice+skill`,
`bengali+bookkeeping+skill`) both returned `total_count: 0`, the
basis of the hedged first-Bengali-skill claim.

v0.1.0 honest gaps then open: no browser/print test (closed in
v0.2.0 by the headless-Chromium render), no real-user test, reminder
drafts not deliverability-tested, Bengali wording not reviewed by a
native business owner. The last three remain open.

## Independent QA pass #1 — v0.1.0 (2026-11-11)

Tester did not build the skill; every check re-run fresh on Python
3.12.3, outputs to `/tmp/qa/`, no source modified, `samples/`
hash-verified unchanged before and after (`sha256sum -c`, 11 files,
twice). Result: 24 PASS, 0 functional failures, 1 minor cosmetic
fail, 1 nit. The 25 checks covered skill.yaml parsing (version then
0.1.0), EN/BN invoices, receipt, overdue (6/৳48,650, 4/৳28,250, one
draft per stage EN+BN), both cash-flow months, expenses and CSV,
demo isolation, empty ledgers, zero-item, quote, boundaries,
tax-inclusive, 6 invalid inputs, both bug fixes above, no network,
no credentials, no hard-coded tax rate (`grep -n '15'` no match;
both configs `tax_rate_percent: null`), HTML parsing, sample
labelling, byte-for-byte reproducibility of shipped samples, and
`--help` exit 0 on all subcommands. `--help` was checked for exit 0
only, not flag accuracy.

- Note A (minor fail): the overdue text summary printed
  `owed to you (বাকি): 48,650` and `overdue total: 28,250` without
  the ৳ symbol that the measurements quoted and every other line
  showed. Verified at byte level; totals themselves correct.
- Note B (nit): `(1 days overdue)` instead of `(1 day overdue)`.

Coordinator fix, same day: the summary then used the ledger's
currency symbol when every open invoice shares one (mixed-currency
ledgers print no symbol); singular "1 day overdue". Script sha256
became `8c367d79caa4f924aa8fb3be04b5fae5b42a7bbf12276595b04fa7ce58f2c104`.
Cash flow and demo re-run identical; QA verdict after fix 25/25.

## v0.2.0 rebuild against the adversarial review (2026-11-11)

Rebuilt against `review-notes-v2.md` (20 ranked gaps) and
`research-notes-v2.md` §1 corrections C1–C11. At that point nothing
was pushed, no repo existed, and board task #30 / Todo #3 were not
done. File sizes then: `scripts/bookkeeper.py` 79,011 B / 1,625
lines, sha256
`500ef635d609bccdf39000113b83e93b680c958bc51d8821b173a71024aa3b14`
(v0.1.0 shipped 51,449 B / 1,080 lines); `SKILL.md` 23,853 B (grew
from 17,105 B because mandated corrections added money rules,
VAT/threshold/BIN text, OpenAccountants credit, exit-2 policy and
verify; restated-stats repetition cut, Chaser detail moved to
README/research notes); `README.md` 14,056 B; `CHANGELOG.md` 8,176 B
new; `tests/test_bookkeeper.py` 30,329 B / 614 lines, 45 tests;
`tests/adversarial-recheck.py` 12,396 B / 255 lines, 33 checks;
`samples/invoice-input.json` 1,669 B (now INV-2026-009 with `tax_id`
+ `po_number`); `samples/invoice-input-bn.json` 2,697 B (same VAT,
Nagad disambiguated); `samples/overdue-sample.json` 4,865 B (new
keys: derived `status`, `next_touch_overdue`, `currency`,
`*_by_currency`, `skipped`, `duplicates`, `data_warnings`); `docs/`
6 files (3 PNG, 2 PDF, `demo.gif`).

Money-math hand-checks: per-line tax 3 × ৳0.35 at 15% = ৳0.15
(aggregate would be ৳0.16); half-up rounding 2.345 → 2.35 and
4500.005 → 4500.01; qty 1.005 at ৳100 = ৳100.50, quantity kept
exact; two-line 10% discount + 15% tax: subtotal ৳2,000, discount
৳200, tax ৳270, total ৳2,070; tax-inclusive ৳1,150 → ৳150 VAT.

Two passes: `verify` (45 unittest tests, 0.1 s) and
`tests/adversarial-recheck.py` (33 subprocess checks replaying the
reviewer's exact inputs: "paid" invoice with ৳1,000 of ৳5,000 paid;
৳5,000 + $100 ledger; `"oops"` rows; 1e30 amounts; 41-day-overdue
final notice; `due_date: "not-a-date"`; 2.345; qty 1.005; 3 × 0.35
at 15%; demo receipt; draft-only cash flow; paid without paid date;
`--month 2026-1`; 8/16-day drafts; Bengali subjects; "3.00"; DUP-1
duplicates; due before issue; config fields; quote; minus-sign and
stale-touch labels). All passed, no traceback anywhere. The first
sweep exposed a test-fixture bug (three fixtures had due before
issue; the new date-sanity rule correctly rejected them — fixtures
fixed, not the rule) and the render check exposed two defects
(Bengali tax label duplicated the tax name; quote console summary
still stated a balance due), both fixed and re-verified.

Per-gap verdicts, all FIXED:

| Gap | Evidence |
|---|---|
| 1 paid-erases-money | "paid" + ৳1,000/৳5,000 → owed ৳4,000, loud warning, exit 2 |
| 2 mixed currency | overdue prints "৳5,000 + $100", no "5,100"; JSON `open_total` null + `open_total_by_currency`; cashflow refuses a merged net |
| 3a non-dict invoice row | exit 2, no traceback, "row 1 is not an object" |
| 3b non-dict expense row | exit 2, no traceback; valid rows still totalled |
| 3c 1e30 amount | invoice, expense list, expense add all exit 2, no traceback |
| 4 final deadline in past | 41-day-overdue final notice deadline 2026-11-18 (as-of + 7), not 2026-11-07 |
| 5 silent drops | overdue + cashflow loud skip summary (stderr + stdout), exit 2 |
| 6 banker's rounding | 2.345 → 2.35; 4500.005 → 4500.01; qty 1.005 exact |
| 7 aggregate tax | 3 × 0.35 @15% → tax 0.15 per-line |
| 8 demo receipt | shows payment date, paid ৳4,500, বাকি ৳675; zero-amount receipt refused exit 2 |
| 9 drafts in cash flow | Nov invoiced ৳20,400 + "drafts not yet sent: ৳7,300" |
| 10 paid, no paid_date | loud warning, exit 2; money in stays ৳0 that month |
| 11 `--month 2026-1` | exit 2 in expense list and cashflow, "expected YYYY-MM" |
| 12 wrong day counts | subjects/bodies say 8 / 16 days, ৮ / ১৬ দিন পেরিয়ে গেছে |
| 13 Bengali subjects | "দিন পেরিয়ে গেছে" everywhere, no "দিন বাকি"; BN disclaimer; উপমোট; Bengali-digit dates; Nagad disambiguated |
| 14 "3.00" quantities | HTML + Markdown print "3" |
| 15 duplicates | DUP-1 warning + exit 2; sample inputs INV-2026-009 outside ledger 001…008, EN/BN same VAT |
| 16 date sanity | due < issue and paid < issue exit 2; overpayment warns on both document commands |
| 17 dead config fields | `default_terms` → Terms line; `numbering_prefix` checked with warning; `tax_id` + `po_number` render; `currency` used in JSON |
| 18 tests / verify / render | 45-test suite + verify + 33-check re-check + Chromium render + PDF + GIF |
| 19 quote lifecycle | HTML + Markdown hide paid/balance; "Quote number"; console states no balance due |
| 20 small inconsistencies | −৳4,100 everywhere; "send now (was due …)"; derived `status` in JSON |

Render check: Playwright's cached `chrome-headless-shell`, local
files only, 800×1150 screenshots + print-to-PDF. `docs/invoice-en.png`
110,597 B clean (qty 3, VAT ৳675, total ৳5,175, Tax ID (BIN), PO
number, Terms: Net 30, disclaimer); `docs/invoice-bn.png` 127,985 B
(Bengali font correct, no tofu, Bengali-digit dates ২০২৬-১১-০২,
উপমোট, "নগদ (মোবাইল ব্যাংকিং)" distinct from "নগদ টাকা", Bengali
disclaimer); `docs/receipt-en.png` 112,233 B; PDFs 53,907 B and
72,726 B, one page each; `docs/demo.gif` 153,431 B, 6 s, 480×690, 3
frames, built with ffmpeg. Fixes from the render: BN tax label
"ভ্যাট / কর — ভ্যাট (15.00%)" became "কর — ভ্যাট (15.00%)"; quote
console summary now prints "(a quote — nothing is owed until the
client accepts it)". Shipped samples byte-reproducible (`cmp`
identical): EN, BN, receipt, overdue JSON, expenses CSV.

The v0.1.0 QA 25 checks re-run on v0.2.0: all pass, with check 6
passing at the changed invoiced number ৳20,400 and check 16
superseded by the "send now (was due …)" label by design.

## Independent QA pass #2 — v0.2.0 (2026-11-11)

Tester built neither the skill nor the rebuild. Hash and file sizes
matched the claims exactly; `verify` 45 tests OK in 0.101 s;
`python3 -m unittest tests.test_bookkeeper` 45 OK (pytest not
installed on the VM; `verify` is the supported runner);
adversarial re-check 33/33. No hard-coded tax (`grep -c "15"` = 0);
stdlib-only imports.

Headline numbers re-verified by hand: overdue 6/৳48,650 and
4/৳28,250; cash flow Nov invoiced ৳20,400, in ৳4,500, out ৳8,600,
net −৳4,100, owed ৳48,650; Oct invoiced ৳32,750; expenses 12 rows
৳22,870; EN invoice ৳4,500 + ৳675 = ৳5,175; per-line tax ৳0.15;
half-up and qty 1.005; demo receipt contents; demo 0.095 s (README
band ≈0.07–0.09 s, within noise); CSV 13 lines byte-identical;
regenerated EN invoice and demo receipt `cmp`-identical. Own
three-currency test (৳5,000 + $100 + €50): overdue prints
per-currency totals with "this skill does not convert money";
cashflow refuses a merged net, exit 0.

Ten gaps drawn at random (`shuf -i 1-20 -n 10`: 9, 1, 6, 19, 20,
16, 11, 18, 17, 3) re-run with the reviewer's exact failing inputs,
all confirmed closed; the other ten were re-exercised in the 33/33
run and headline checks. Notable exact behaviours: gap 1 stderr
"status says 'paid' but ৳4,000 is still owed — counted as owed";
gap 3c `error: amount too large to represent as money:
Decimal('1E+30')` (1e26 also refused); gap 11 `--month 2026-13`
also rejected; gap 17 rendered HTML contains `Terms: Net 30`,
`Tax ID (BIN): 0000000000000` (sample placeholder), `PO number:`;
gap 20 JSON statuses `['overdue','overdue','overdue','overdue',
'sent','sent']`.

Own adversarial inputs: zero-item PASS; quote PASS; three-currency
PASS; overpayment receipt FAIL (minor, Finding 1); `qty: 0` no
warning NIT (Finding 4); negative `unit_price` exit 2 PASS;
malformed JSON exit 2 PASS; `--month 2026-13` exit 2 PASS; empty
ledgers PASS; 1e26 exit 2 PASS. No traceback, no exit-1 crash.

Findings: (1) minor fail — a receipt for ৳6,000 paid on a ৳5,000
invoice warned loudly but still rendered `Balance due (বাকি)
−৳1,000`, contradicting SKILL.md's own rule; arithmetic correct,
render wrong. (2) Doc nit — SKILL.md said empty ledgers print
"empty ledger"; only `expense list` does. (3) Doc nit — the v0.1.0
"no browser/print test" gap read as current against the v0.2.0
render check. (4) Nit — `qty: 0` line, ৳0 total, no warning,
inconsistent with the zero-item warning. Nothing else failed: no
silent money loss, no merged currency, no stale deadline
(`max(due + 37 days, as-of + 7 days)`), duplicates exit 2, Bengali
subjects correct.

Screenshots read visually, not just listed: both invoices clean and
professional; one typographic nit, the Bengali disclaimer footer
sits in a slightly cramped block at the page bottom.

Research-correction spot-check, four claims correct and hedged:
the first-Bengali claim narrowed to generating invoices, running a
বাকি ledger and drafting the chase, with OpenAccountants'
`bd-bookkeeping` (501★ then, updated 2026-11-21) credited by name;
VAT returns monthly again (ordinance gazetted 14 Oct 2026, due
within 15 days; TRW law as at 24 Oct 2026 and entrepreneurs.bd;
superseded quarterly position named); BIN 13 digits (NBR homepage
service listing 2026-11-11, caveat "a label, not a gazette");
Zoho Invoice free tier 500 invoices/year, not 1,000 (zoho.com
pricing read 2026-11-11; Agiled conflation with Zoho Books Free
corrected in research-notes-v2 C5–C6). Not independently re-verified
live in that pass, traced to cited sources: pain statistics (55%
late, 64% late, 82% cash-flow failures, 29.3 days / ~9 days past
due, collection 95% → 20–30% by day 120, Chaser "76% more likely
paid within a week" second-hand via Raoura), competitor prices
(Wave $19/mo, Invoice Ninja $14/mo, Bakir Khata Premium from
BDT 500/year, 500,000+ businesses self-reported), star counts
(105★ / 40★ / 22★ / 501★ / 10,567★), VAT threshold figures
(Tk 50 lakh / Tk 30–50 lakh / 4%, labelled converging secondary
sources, not NBR-verified). HishabPati data-loss claim rests on a
single Google Play review (Jul 2025), cited as such. None presented
as this skill's own measurement; each carries source and date.

Docs read fresh: README excellent, only stale-number risk the demo
speed band; SKILL.md clear, still ~2× the 10,242 B token-guard bar,
length operational not repetition, two inaccurate sentences
(Findings 1–2). Honest-gaps sections present and accurate in README,
measurements and SKILL.md. Verdict: ship-ready as an honest v0.2.0
sample, one small fix round recommended first.

## Fix round — QA pass #2 findings closed (2026-11-11, still v0.2.0)

All four findings fixed, no redesign, no version bump. Script went
79,011 B / 1,625 lines → 80,206 B / 1,649 lines (sha256
`c805cbd381269418b15efc8670b9dcc81153114a2fb1921db947bdb333220307`),
then a coordinator follow-up fixed the same negative-balance wording
in the console summaries of both document commands: final state
81,018 B / 1,663 lines, sha256
`880f61e8dc1f04e5730ce8ce9c97a169b09f668b1e89e578f45506e341617e03`.

1. Overpaid render: shared HTML renderer (and Markdown mirror) then
   showed `Overpaid by ৳1,000` / BN `অতিরিক্ত পরিশোধ ৳1,000` instead
   of a negative balance due whenever balance < 0; covers overpaid
   invoices as well as receipts; warnings untouched. Normal invoice
   still shows `Balance due (বাকি) ৳5,175`. Console summaries print
   `overpaid by (অতিরিক্ত পরিশোধ) ৳825` when negative.
2. SKILL.md empty-ledger sentence corrected to match the code, and
   now notes the zero-quantity warning.
3. The v0.1.0 no-browser-test gap labelled historical and struck
   through, pointing at the render check.
4. `qty: 0` on every line then warned `warning: all line quantities
   are 0 — total is 0`, exit 0; mixed quantities produce no false
   warning.

Re-runs: verify 45/45 (0.119 s), adversarial 33/33, overpayment and
qty-0 repros pass EN+BN, demo 0.081 s with receipt paid ৳4,500 /
বাকি ৳675, shipped samples `cmp`-identical when rendered with
`--config config/bd.json` (which supplies "Terms: Net 30"; a plain
demo run omits it — pre-existing config behaviour, not a
regression). No tests added, so counts compare directly with QA
pass #2.
