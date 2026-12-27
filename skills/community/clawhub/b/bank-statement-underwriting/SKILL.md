---
name: bank-statement-underwriting
description: Analyse small-business bank statements for lending, with true revenue, balances, returned items, existing debt and stacked advances, concentration, tampering checks and a memo.
summary: "Turn small-business bank statement exports into lender metrics, red flags and an underwriting memo, with true revenue, existing debt, stacked advances and a tampering check."
version: "1.2.2"
license: MIT
tags: ["lending", "underwriting", "small-business", "banking", "credit-analysis", "fintech"]
keywords: ["bank statement analysis", "small business lending", "merchant cash advance", "MCA stacking", "true revenue", "NSF", "average daily balance", "debt service coverage", "underwriting memo", "revenue based financing", "Plaid", "CAMT.053", "MT940", "Open Banking", "asset report"]
use_cases:
  - "Work out a small business's true monthly revenue from bank statements, excluding transfers, loans and owner money"
  - "Find existing daily or weekly advance repayments and spot stacking before you fund"
  - "Check whether a proposed payment is affordable, with holdback and coverage"
  - "Catch statements whose running balances don't add up"
  - "Draft an underwriting memo with red flags, questions and conditions"
---

# Bank Statement Underwriting

For small-business lenders, merchant cash advance and revenue-based finance underwriters, loan brokers,
credit analysts and accountants preparing a client for a loan. From the business's bank statement exports you
produce lender metrics computed exactly by scripts, the transactions you had to judge (with reasons), red flags
and an underwriting memo. You support the credit decision; you never approve or decline.

Scripts (standard-library Python 3.8+):
- `scripts/parse_statements.py`: reads one export per account: CSV, tab- or semicolon-separated text, Excel
  .xlsx, OFX/QFX or QIF; through `scripts/bank_formats.py` also ISO 20022 CAMT.053/052/054, SWIFT MT940/MT942,
  and transaction JSON from Plaid (transactions/get, transactions/sync, Cash Flow, Asset Report), FDX-style APIs,
  UK Open Banking (v3.1 and v4) and Berlin Group / GoCardless; headers in English, German, French, Spanish, Italian or Dutch; US, UK, ISO, month-name or
  Excel dates; signed or debit/credit amounts with comma or dot decimals; newest-first or oldest-first; wrapped
  descriptions joined. It checks that running balances add up.
- `scripts/underwrite.py`: classifies every transaction, pairs transfers between the business's own accounts,
  finds recurring debits (daily or weekly advance repayments, loans), computes monthly metrics, and queues
  anything ambiguous for you to decide.
- `scripts/report.py`: red flags and the metrics tables for the memo (only once every review item is decided).

## 1. Get the statements

Ask for every business account for at least the last 3 (ideally 6) full months. Best, in order: CAMT.053 or MT940
(each statement's opening and closing balances let the parser prove no entry is missing or altered); a Plaid Asset
Report (checked against Plaid's daily balance history); CSV or Excel with a balance column; other API JSON; OFX or QIF
(no running balance, so the tampering check can't run). With Plaid data, its categories fill in where the rules
find nothing; a specific Plaid category (loan disbursement, loan payment, gambling) also overrides a generic rule
such as "ACH CREDIT". Pending transactions are left out. Plaid amounts are reversed (Plaid shows money out as
positive). If you only have
PDFs, extract each transaction table to CSV yourself (date, description, amount or debit/credit, balance), one
file per account, keeping every row: the balance check depends on it. Ask for the requested amount and proposed
payment if known.

## 2. Parse

```bash
python3 scripts/parse_statements.py operating.csv savings.csv --account-names "Operating,Savings" --out transactions.json
```

Read its summary. Confirm the date order if it says "ambiguous" (re-run with `--date-format dmy` or `mdy`).
Classification rules also know common German, French, Spanish, Italian and Dutch banking words; for other
languages, expect more items in the review queue. Balance breaks are a high-severity finding: report them, and don't treat the figures as reliable until explained.

## 3. First pass

```bash
python3 scripts/underwrite.py transactions.json --proposed-payment 450 --frequency daily
```

It prints the review queue: credits it can't place, possible loan proceeds, unpaired transfers, large round-number
credits, large unknown debits and recurring debit groups that might be debt.

## 4. Decide every review item

Use `references/categories.md`. Write `decisions.json`:
```json
{"transactions": {"t00071": {"category": "loan_proceeds", "reason": "ACH from Rapid Funding LLC; fixed daily debits start two days later"},
                  "t00228": {"category": "non_revenue_in", "reason": "round $7,500 'DEPOSIT' with no payer; excluded pending explanation"}},
 "recurring": {"g0": {"debt": true, "lender": "First Community Bank", "type": "term loan", "reason": "fixed monthly loan payment"}}}
```
When unsure whether a credit is revenue, exclude it and add it to your questions. Then:

```bash
python3 scripts/underwrite.py transactions.json --decisions decisions.json --proposed-payment 450 --frequency daily --strict
python3 scripts/report.py underwriting.json --out metrics.md
```

`--strict` must print `COMPLETE` (every queued item decided, valid categories, reasons given) before `report.py`
will run. Also look over `category_totals` and the largest transactions in `underwriting.json` for anything the
rules put in the wrong place, and add decisions for those too.

## 5. Write the memo

Follow `references/memo-template.md` and `references/red-flags.md`. Every number comes from `underwriting.json`
or `metrics.md`; never estimate or round in your head. Explain each red flag in plain words for this applicant,
list what was excluded from revenue and why, and end with questions for the applicant, documents to request and
possible conditions. Say what wasn't checked (e.g. accounts not provided, identity, credit bureau data,
authenticity beyond the balance check).

## Works well with

Other skills by the same author, on Agensi:
- **Fannie Mae 1084 Self-Employed Income Calculator**: for self-employed mortgage borrowers: income from the tax returns.
- **Making Tax Digital Quarterly Prep: Sole Traders, Landlords**: reads the same statements to prepare UK quarterly tax updates.
- **Synthetic Banking Transactions with Labelled Fraud and AML**: to test it on realistic made-up statements.
