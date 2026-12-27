# Invoice, Receipt & Bookkeeping Auto-Extractor

A **100% zero-dependency** Accounts Payable (AP) & bookkeeping automation skill (`SKILL.md`) and Python 3.10+ CLI (`app.py`) built by **Mohammad Nazir / Vexora AI** (`$0.00` operating cost).

Extract structured invoice/receipt fields with exact `Decimal` arithmetic (zero float rounding bugs), auto-classify expenses into Chart of Accounts General Ledger categories, verify `Subtotal + Tax == Total`, catch duplicate invoices & math mismatches, and export QuickBooks / Xero / Zoho Books CSV ledgers.

## Quick Start

```bash
# 1. Run all 5 built-in verification tests
python app.py self-test

# 2. Extract a single invoice and export QuickBooks CSV
python app.py extract ./invoice.txt --json --csv quickbooks.csv --format quickbooks

# 3. Extract from inline receipt text
python app.py extract --text "Vendor: AWS\nInvoice #: INV-101\nDate: 2026-03-01\nSubtotal: $100.00\nTax: $10.00\nTotal: $110.00" --json

# 4. Batch-reconcile a folder of invoices & detect duplicates
python app.py reconcile ./monthly_invoices/ --json --csv xero_bills.csv --format xero
```

## Features
- **Exact `Decimal` Arithmetic:** Zero floating-point precision loss.
- **Multi-Currency Support:** `USD`, `EUR`, `GBP`, `INR`, `AED` (`$`, `€`, `£`, `₹`).
- **Automated Anomaly Auditing:** `MATH_MISMATCH`, `DUPLICATE_INVOICE`, `MISSING_DATE`, `HIGH_TAX_RATE`.
- **Direct Accounting Exports:** QuickBooks / Standard CSV and Xero Bills Import CSV.

## License
MIT — Free forever (`$0.00` operating cost, Python 3.10+ stdlib only).
