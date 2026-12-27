# SMB Invoice + Bookkeeping (`smb-bookkeeper`)

**One messy message → invoice, expense log, and the next reminder draft.
No account, no subscription, no lock-in — your money, in files you own.**

`smb-bookkeeper` is a small, free, local-first skill for non-technical
small businesses: it turns one small JSON input into a printable
invoice, quote or receipt; logs expenses to a plain ledger; lists who
owes you money and drafts the next payment reminder in plain English
or simple Bengali; and shows this month's money in, money out and
money owed on one screen. No API key, nothing sent anywhere, nothing
billed by the tool itself.

- **Invoice / quote / receipt** — one input, one data model, clean
  printable HTML or Markdown, with the fields every invoice needs.
- **Expense log** — date, category, amount, note; JSON ledger plus a
  CSV export that opens in any spreadsheet.
- **Overdue tracker + reminders** — age buckets and the next reminder
  draft at the right stage (pre-due → due date → 7 / 14 / 30 days).
  Drafts only — the skill never sends anything. You send it.
- **Cash-flow view** — invoiced, received, spent, net, and owed to
  you (বাকি) for one month. Draft invoices are listed separately, not
  counted as invoiced.
- **Simple Bengali, first-class** — full Bengali invoice template
  (Bengali-digit dates, Bengali disclaimer), Bengali reminder drafts
  in formal আপনি, বাকি as a named concept, bKash / Nagad / Rocket
  payment lines.
- **Tax is a setting, never a hard-coded rate** — a named tax + a rate
  you type in, default 0% / no tax. Money rounds half-up; tax is
  computed per line; paid-ness comes from the balance, never the
  status string; money is never summed across currencies.

> **Version 0.2.0.** Rebuilt from the v0.1.0 adversarial review
> (20 gaps — all fixed or recorded in `MEASUREMENTS.md` §11) and the
> deep-research corrections (`research-notes-v2.md` §1). What changed
> is in `CHANGELOG.md`. All numbers below are real runs on the
> bundled sample data, measured 2026-11-11. Nothing here is a real
> client result: every business and client in the samples is fictional
> and labelled SAMPLE.

## What it looks like

![English invoice — 3 ceiling fan fittings, ৳4,500 + 15% VAT = ৳5,175](docs/invoice-en.png)

![Bengali invoice — the same job, the same amounts, in Bengali](docs/invoice-bn.png)

![Demo — English invoice, Bengali invoice, receipt (6 seconds, loops)](docs/demo.gif)

Rendered in headless Chromium from the shipped sample HTML (see
`MEASUREMENTS.md` §11.6). Print-to-PDF versions: `docs/invoice-en.pdf`,
`docs/invoice-bn.pdf`.

## Why this exists

About **55% of B2B invoices in North America are paid late** (Atradius
trade-credit research, via Crestmont Capital, updated 2026), **64% of
small businesses get paid late** (Nickel, updated ~Oct 2026), and
**82% of small business failures are attributable to cash-flow
problems** (US Chamber of Commerce, via Crestmont, 2026). US small
businesses waited an average **29.3 days to be paid in Q2 2026, ~9
days past the due date** (Xero Small Business Insights, via Foundrly,
Aug 2026). The chance of collecting falls fast — over 95% in the
first 30 days with proactive follow-up, 20–30% beyond 120 days
(Crestmont, 2026). The invoice is the easy part. The chasing is the
product.

And everywhere else, the chase is paywalled or unavailable. Automatic
payment reminders are Pro-only at Wave ($19/mo) and Invoice Ninja
($14/mo) (vendor pricing pages, Nov 2026); Wave cannot send invoices
or reminders outside the US and Canada at all (Wave support, updated
8 Sep 2026); Zoho Invoice's free tier caps at 500 invoices/year and
deletes idle data after 180 days (zoho.com/invoice/pricing, read
2026-11-11); the free Bangladeshi apps cap, charge, and hold the
owner's data (Bakir Khata free = 10 customers, Premium from BDT
500/year — bakirkhata.com/en, read 2026-11-11; HishabPati lost a
paying user's entire history — Google Play review, Jul 2025). This
skill drafts the chase for free, in files the owner owns, with no cap
and no geography.

Free invoicing as SaaS is already solved (Wave and Zoho Invoice give
away at $0 almost everything this skill generates, and they collect the
money too). This skill does not compete with them on features. It is
for the owner who finds their setup intimidating, wants no account and
no monthly fee, wants the work done in the chat from one message, and
wants the বাকি chased in plain language — English or Bengali.

## Quick start

Requires Python ≥ 3.9, standard library only. No install step.

```bash
# The 60-second demo (sample data only — never touches samples/)
python3 scripts/bookkeeper.py demo --outdir out/demo

# One invoice: 3 fan fittings, Karim Traders, ৳4,500 + 15% VAT = ৳5,175, due 2026-11-20
python3 scripts/bookkeeper.py invoice --input samples/invoice-input.json --out out/invoice.html --config config/bd.json

# The same job in Bengali — same number, same amounts
python3 scripts/bookkeeper.py invoice --input samples/invoice-input-bn.json --out out/invoice-bn.html --config config/bd.json --lang bn

# A receipt for a payment received
python3 scripts/bookkeeper.py receipt --input samples/invoice-input.json --out out/receipt.html --paid-date 2026-11-05 --amount-paid 4500

# Log an expense, list the month, export to CSV
python3 scripts/bookkeeper.py expense add --ledger expenses.json --date 2026-11-11 --category Materials --amount 1200 --note "copper wire, 20 m"
python3 scripts/bookkeeper.py expense list --ledger samples/expenses.json --month 2026-11
python3 scripts/bookkeeper.py expense export --ledger samples/expenses.json --out expenses.csv

# Who owes me, and what do I write next?
python3 scripts/bookkeeper.py overdue --invoices samples/invoices.json --as-of 2026-11-11
python3 scripts/bookkeeper.py overdue --invoices samples/invoices.json --as-of 2026-11-11 --lang bn --json

# This month's cash flow
python3 scripts/bookkeeper.py cashflow --invoices samples/invoices.json --expenses samples/expenses.json --month 2026-11 --as-of 2026-11-11

# Run the test suite (45 tests — must pass before any version ships)
python3 scripts/bookkeeper.py verify
```

## Measured results (real runs, 2026-11-11)

Sample business: "Rahim Electric Works, Pabna" — fictional. 8 sample
invoices, 12 sample expenses. Report date 2026-11-11. Full command
outputs in `MEASUREMENTS.md`.

### Invoice generation

```text
invoice INV-2026-009 -> samples/invoice-sample-en.html
  subtotal ৳4,500
  VAT (15.00%): ৳675          <- user-set rate in the sample input, not hard-coded
  total ৳5,175  paid ৳0  balance due (বাকি) ৳5,175

invoice INV-2026-009 -> samples/invoice-sample-bn.html   (--lang bn, same VAT)
  subtotal ৳4,500
  ভ্যাট (15.00%): ৳675
  total ৳5,175  paid ৳0  balance due (বাকি) ৳5,175

receipt for INV-2026-009 -> samples/receipt-sample.html
  total ৳5,175  paid ৳4,500  balance due (বাকি) ৳675   (partial payment — intended)
```

INV-2026-009 is the next number after the 8-invoice ledger
(INV-2026-001…008), so the inputs and the ledger never claim the
same invoice twice with two different totals. The Bengali invoice is
the same job with the same amounts — a bill's two language versions
never show different totals.

### Overdue + reminders

```text
overdue report — as of 2026-11-11
open invoices: 6  |  owed to you (বাকি): ৳48,650
overdue invoices: 4  |  overdue total: ৳28,250
by age: 1-30 days overdue: 3, 31-60 days overdue: 1, current: 2

INV-2026-002 — Mitu Boutique — ৳8,500 — 35 days overdue — Stage 6 final notice
INV-2026-003 — Shanto Pharmacy — ৳6,200 — 16 days overdue — Stage 5 (14-day)
INV-2026-004 — Ayesha Tailors — ৳3,750 — 8 days overdue — Stage 4 (7-day)
INV-2026-005 — Hasan Hardware — ৳9,800 — 2 days overdue — Stage 3 friendly nudge
INV-2026-006 — Nusrat Bakery — ৳5,400 — due today — Stage 2
INV-2026-007 — Tanvir Electronics — ৳15,000 — due in 2 days — Stage 1 pre-due
```

Every stage drafts the reminder in English and in Bengali, with the
real days overdue (8 days, 16 days — never the stage number) and the
next touch date. The final notice's deadline is always at least 7
days out from today. Drafts only — nothing is ever sent.

### Cash flow — November 2026

```text
invoiced this month:   ৳20,400
drafts not yet sent:   ৳7,300 (not counted as invoiced)
money in (paid):       ৳4,500
money out (expenses):  ৳8,600
net cash this month:   −৳4,100
owed to you (বাকি):    ৳48,650
```

The negative month is the honest story of the sample: one late payment
arrived, three weeks of work is still unpaid. (v0.1.0 reported
"invoiced ৳27,700" — that counted the ৳7,300 draft as invoiced while
reporting ৳0 owed for it. v0.2.0 excludes drafts from "invoiced" and
lists them separately.)

### Expenses

12 sample expenses, total **৳22,870** (October ৳14,270, November
৳8,600). Biggest category: Materials ৳16,650. CSV export verified —
13 lines (header + 12 rows), opens in any spreadsheet.

### Speed

Every command runs in **≈0.07–0.09 s** (Python 3.12.3, this VM,
measured with `time`). It is a local calculator, not a service.

## Honest limits

- **Not legal, tax, or financial advice.** Tax rates, registration
  thresholds, and invoice requirements differ by country and change
  over time. Set your own tax rate; confirm the rules with your local
  tax authority (in Bangladesh: nbr.gov.bd) or a qualified accountant.
  Bangladesh's VAT registration thresholds are deliberately **not**
  hard-coded anywhere in this skill. Three Oct–Nov 2026 guides
  converge on compulsory registration above Tk 50 lakh and enlistment
  for Tk 30–50 lakh at 4% turnover tax — but NBR verification was not
  achieved (NBR homepage carries no threshold text; vat.gov.bd was
  unreachable 2026-11-11), so those figures are reported as
  converging secondary sources, not verified fact. VAT returns are
  **monthly again** (due within 15 days) after an ordinance gazetted
  14 Oct 2026 restored them — ignore guides that still say quarterly.
  The BIN is **13 digits** (NBR homepage service listing, 2026-11-11).
  For record-keeping rules, see OpenAccountants' `bd-bookkeeping`
  skill (openaccountants/openaccountants, 513★, updated 2026-11-28) —
  an English reference guide, not an invoice generator.
- **No payment collection.** No payment links, no card processing.
- **No double-entry accounting, reconciliation, payroll, or
  inventory** — that is QuickBooks / Xero territory.
- **No auto-sending.** Reminders are drafts. You send them.
- **No multi-currency conversion.** A mixed-currency ledger reports
  per-currency totals and refuses a merged total or net.
- **Star potential, honestly:** the highest-starred finance-adjacent
  skill on GitHub is 105★ (Swedish compliance, verified 2026-11-11);
  the invoice-lane leader is 40★; the closest direct competitor is
  22★ and actively maintained. Realistic outcome: hundreds to
  low-thousands of stars — the safest lane, not the biggest bet.
  (Invoice Ninja's own open-source repo is 10,567★ — the upstream
  project, not a Claude skill.)
- **The Bengali claim, honestly:** Bengali invoicing apps already
  exist and are mature (Bakir Khata, HishabPati, HishabEasy and
  others), and a Bangladesh bookkeeping **reference** skill already
  exists (OpenAccountants' `bd-bookkeeping`, 513★, updated 2026-11-28 — English reference material, no invoice generation).
  This skill's claim is narrower and verified: the first
  **Bengali-language skill that actually generates invoices, runs a
  বাকি ledger, and drafts the payment chase** — two GitHub API
  searches for Bengali/Bangla skill terms on 2026-11-11 returned 0
  repos, and the reference skill does none of the three things.
  Absence of evidence is not proof, and the skill says so.

## What's in this repo

- `SKILL.md` — the skill (v0.2.0, MIT): workflow, money rules, tax
  rules, Bengali support, honesty rules, and what it does not cover.
- `skill.yaml` — skill identity (name, title, description, category,
  version 0.2.0).
- `scripts/bookkeeper.py` — the working tool: `invoice`, `receipt`,
  `expense add/list/export`, `overdue`, `cashflow`, `demo`, `verify`.
  Stdlib only, Python ≥ 3.9, no network.
- `tests/test_bookkeeper.py` — the bundled test suite (45 tests:
  happy paths + every adversarial input from the v0.2.0 review).
  Run with `python3 scripts/bookkeeper.py verify`.
- `samples/` — clearly labelled SAMPLE data: 2 invoice inputs (EN +
  BN, same job, same amounts), 3 generated outputs (EN invoice, BN
  invoice, receipt), an 8-invoice ledger, a 12-expense ledger + CSV
  export, a machine-readable overdue report, and `README.md` with
  hand-verified totals.
- `config/` — country presets: `bd.json` (Bangladesh) and `us.json`
  (United States). Labels, payment methods, default terms, numbering
  prefix, and an (empty) tax-ID slot — the tax rate is `null` in
  both, on purpose.
- `docs/` — rendered screenshots + print-to-PDF of the two sample
  invoices and the receipt (headless Chromium, 2026-11-11) and a
  6-second demo GIF.
- `MEASUREMENTS.md` — the full measured record: every command above,
  reproduced with outputs, plus edge cases (empty ledger, zero items,
  overdue boundary, tax-inclusive math, invalid input), the v0.1.0
  QA pass, and the v0.2.0 rebuild + adversarial re-check (§11).
- `CHANGELOG.md` — what changed in v0.2.0 vs v0.1.0.
- `research-notes.md` — the first deep-research notes (2026-11-11).
- `research-notes-v2.md` — the second, deeper research pass
  (2026-11-11): corrections C1–C11, the retail daily-close workflow,
  Bengali app landscape, and the differentiators.
- `review-notes-v2.md` — the adversarial review of v0.1.0 (20 ranked
  gaps) that v0.2.0 was built to close.
- `LICENSE` (MIT).

## License

MIT. See `LICENSE`.
