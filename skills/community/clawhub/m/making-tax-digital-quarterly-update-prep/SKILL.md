---
name: making-tax-digital-quarterly-update-prep
description: Prepare Making Tax Digital for Income Tax quarterly updates by turning UK bank exports and receipts into HMRC-categorised records and cumulative totals for sole traders and landlords.
summary: "Making Tax Digital quarterly update prep: turn UK bank exports and receipts into HMRC-categorised digital records and cumulative quarter totals for sole traders and landlords."
version: "1.0.2"
license: MIT
tags: ["tax", "uk", "bookkeeping", "sole-trader", "landlord", "small-business"]
keywords: ["making tax digital", "mtd for income tax", "quarterly update", "sole trader", "landlord", "hmrc", "self assessment", "digital records", "bookkeeping", "bridging spreadsheet", "mtd itsa", "bank statement categorisation", "rental income", "uk tax"]
use_cases:
  - "A sole trader prepares the first quarter's MTD figures from a bank CSV export"
  - "A landlord prepares a UK property quarterly update, with mortgage interest kept separate"
  - "A bookkeeper turns a client's mixed bank, card and receipt files into categorised digital records"
  - "Check whether consolidated expenses can be used (turnover under the VAT threshold)"
  - "Include a correction to an earlier quarter in the next cumulative update"
---

# Making Tax Digital Quarterly Update Prep

For UK sole traders and landlords in Making Tax Digital (MTD) for Income Tax, and the bookkeepers who help them:
over £50,000 of qualifying income from April 2026, over £30,000 from April 2027, over £20,000 from April 2028.
You turn the bank statements and receipts they already have into categorised digital records and the cumulative
quarterly figures, in HMRC's own categories, ready to enter in MTD-compatible or bridging software. You prepare
figures; you don't send anything to HMRC, and this isn't tax advice.

Scripts (Python 3.9+, standard library only):
- `scripts/prepare_records.py`: statements (CSV, Excel, OFX, QIF, CAMT, MT940, Plaid, UK Open Banking,
  GoCardless JSON) and receipts -> `records.csv`, each transaction with a business, category, status and reason.
- `scripts/quarter_totals.py`: `records.csv` -> the quarter's cumulative totals per business, as `.md`, `.json`
  and `.xlsx`.

## 1. Set up business.json (once)

Ask: which businesses (each sole trade, UK property, foreign property), which bank account belongs to which, any
subcontractors paid under CIS, standard or calendar quarters, and whether they use consolidated expenses (only
possible with turnover under £90,000). Format and examples: `references/workflow.md`.

## 2. Build the records

```bash
python3 scripts/prepare_records.py business.csv rent.csv --account-names "Business,Rent" --config business.json \
    [--receipts receipts.csv] [--keep records.csv] --out records.csv
```
For receipt photos or PDFs, read them yourself and write one line each into `receipts.csv` (date, amount,
supplier, paid_by, business, category, note): the script matches them to their bank payment so nothing is
counted twice, and turns cash receipts into records. Every quarter after the first, pass `--keep records.csv` so
earlier decisions stay and only new transactions need review.

## 3. Review with the person

Every row with something in the `check` column needs a decision; the script never guesses silently. Go through
them with the person in small batches (date, description, amount, the suggestion and why), then edit
`records.csv`: `status` (business, personal, transfer, ignore), `business`, `category` (codes in
`references/categories.md`), and clear `check`. The usual ones:
- **Money in from a person's name**: a customer (turnover / rent), or a loan, gift or refund (personal)?
- **Supermarkets, cafes, shops**: personal unless bought for the business; client meals are business entertainment.
- **Mortgage payments**: only the interest counts, as residential finance costs. Split the row: the interest
  (from the lender's statement) stays as `res_finance`; add a row for the rest as personal.
- **Insurance and energy bills**: business premises or landlord's costs count; home bills don't.
If the person isn't there, leave flagged rows as suggested and list them in your answer as unconfirmed.

## 4. Work out the quarter

```bash
python3 scripts/quarter_totals.py records.csv --config business.json --quarter 1 [--previous update-q4-last.json]
```
It stops on anything invalid (a category from the wrong kind of business, an unknown business). Give the person
`update-qN.md`: the cumulative figure for each HMRC category (what they enter), the quarter on its own (to
sense-check), the deadline, what was left out and why, and anything still to confirm. Updates are cumulative from
6 April, so a correction to an earlier month just goes into the records and shows up under "Changed since
update N" next time (use `--previous update-q(N-1).json`). `.xlsx` is for bridging software or their accountant.

Keep the person's own judgement and their accountant in the loop for anything unusual (capital purchases, mixed
personal and business use, jointly owned property). Rules, deadlines and limits: `references/workflow.md`.

## Works well with

Other skills by the same author, on Agensi:
- **Bank Statement Analyzer for Small Business Loans and MCA**: reads the same bank statement formats, for a lender's view of the same account.
- **EU E-Invoice Validator: Factur-X, ZUGFeRD, XRechnung, Peppol**: to check e-invoices from EU suppliers or customers.
