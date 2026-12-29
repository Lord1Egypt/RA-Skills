---
name: payouts-to-xero-quickbooks
description: Turn PayPal, Stripe, Shopify Payments and Square exports into Xero and QuickBooks bank-statement files with sales and fees on separate lines, and check each payout against its transactions.
summary: "Turn PayPal, Stripe, Shopify Payments and Square exports into Xero and QuickBooks import files with sales and fees on separate lines, and check every payout against its transactions."
version: "1.0.1"
license: MIT
tags: ["accounting", "small-business", "finance", "ecommerce", "bookkeeping", "data"]
keywords: ["paypal to xero", "stripe to quickbooks", "shopify payouts reconciliation", "paypal fees accounting", "stripe payout reconciliation", "paypal csv import", "square to xero", "payment processor fees", "clearing account", "bank feed csv"]
use_cases:
  - "Import my PayPal sales and fees into Xero"
  - "Reconcile Stripe payouts in QuickBooks"
  - "Match Shopify Payments payouts to my bank deposits"
  - "Find how much I paid in PayPal and Stripe fees this year"
  - "Book a PayPal account with several currencies"
---

# PayPal, Stripe and Shopify payouts to Xero and QuickBooks

Payment processors pay out a net figure: sales minus fees, refunds and chargebacks, sometimes in several
currencies. Booking only the payout loses the fees and the real sales. This skill turns the processor's own export
into statement files that Xero and QuickBooks import, with every sale at its gross amount and every fee on its own
line, so the processor can be reconciled like a bank account. Runs offline with the standard library.

- **Reads**: PayPal Activity Download (CSV or tab, any account country), Stripe balance and payout reconciliation
  exports (old "Created (UTC)" columns and the newer report columns), Shopify Payments transaction exports, Square
  transaction exports, and any CSV with date, gross or amount, fee and net columns.
- **Understands**: sales, refunds (and fees refunded with them), payouts and withdrawals, processor fees, disputes
  and chargebacks, adjustments and reserves, PayPal currency conversions and holds. PayPal memo and pending lines are
  left out because they don't change the balance. Fee signs are worked out per row (PayPal writes fees negative;
  Stripe, Shopify and Square write them positive).
- **Writes**, per processor and currency: `-xero.csv` (Date, Amount, Payee, Description, Reference),
  `-quickbooks.csv` (Date, Description, Amount), `-ledger.csv` (every field, for a spreadsheet) and
  `payouts-report.md`: monthly sales, refunds, fees, disputes and payouts; the running balance check; each payout
  with its transactions and a flag if they don't add up.

Use it when a small business or freelancer sells through PayPal, Stripe, Shopify or Square and needs the sales,
fees and payouts in Xero or QuickBooks, when payouts in the bank don't match the books, or at year end to get
processor fees for the accounts.

## Steps

1. **Get the export** (`references/exports.md`): PayPal Activity, Download, Balance affecting; Stripe Balances,
   Export (itemised); Shopify Payouts, View transactions, Export; Square Transactions, Export.
2. **Convert.**
   `python scripts/payouts.py Download.CSV --out books`
   Options: `--style net` (one net line per transaction instead of gross and fee), `--date-out dmy|mdy` (match the
   Xero organisation or QuickBooks setting), `--date-format dmy` (if the report says US dates were assumed),
   `--from` / `--to-date`, `--currency` (for Square), `--to xero` (only that file).
3. **Read `payouts-report.md`**: monthly totals, balance check, payouts flagged where transactions don't add up,
   payouts in the export's first week flagged because they may hold sales from before it (Shopify and Stripe
   exports only list the transactions in the export), and skipped lines. To avoid those flags, export a week wider
   than the period and use `--from`/`--to-date`.
4. **Explain the bookkeeping** in one or two sentences (`references/exports.md` has the setup): create a bank account
   in Xero or QuickBooks for the processor and each currency, import the file there, code sales to income and fees
   to bank fees, and match each payout to the transfer into the real bank account.

## Rules

- Don't change amounts; the lines must add up to the processor's balance change, and the report shows the total.
- It's bookkeeping preparation, not tax or VAT advice. Sales tax in the gross is left for the accounting program's
  tax rules.
- Customer names and emails are personal data: the ledger file has them because accounting needs them; don't share it
  more widely than the books.

## Files

- `scripts/processor_read.py`: detects the processor, finds columns, reads amounts and dates, sorts transaction kinds.
- `scripts/payouts.py`: statement lines, payouts from payout ids, Xero, QuickBooks and ledger files, the report.
- `references/exports.md`: where each export lives, and the clearing-account setup in Xero and QuickBooks.
- `examples/paypal_shop/`: an invented PayPal export and the files made from it.

## Works well with

Other skills by the same author, on Agensi:
- **Bank Statement Converter: CSV, Excel, OFX, QIF, CAMT, MT940**: the bank side of the same reconciliation.
- **EU E-Invoice Validator: Factur-X, ZUGFeRD, XRechnung, Peppol**: for the invoices behind the sales.
