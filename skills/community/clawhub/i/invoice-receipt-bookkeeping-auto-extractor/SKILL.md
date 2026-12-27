---
name: invoice-receipt-bookkeeping-auto-extractor
description: Enterprise Accounts Payable (AP) and bookkeeping automation skill that extracts structured financial data from raw invoices and receipts using exact Decimal arithmetic, auto-classifies expenses into standard General Ledger categories, verifies subtotal plus tax equals total reconciliation, detects duplicate invoices and mathematical anomalies, and exports clean QuickBooks, Xero, and Zoho Books-ready CSV ledgers.
version: 1.0.1
tags:
  - accounting
  - accounts-payable
  - invoice-extraction
  - bookkeeping
  - decimal-arithmetic
  - gl-classification
  - automation
author: Mohammad Nazir / Vexora AI
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Invoice, Receipt & Bookkeeping Auto-Extractor

## 1. Executive Summary & Purpose
The **Invoice, Receipt & Bookkeeping Auto-Extractor** is a 100% zero-dependency Accounts Payable (AP) and bookkeeping automation skill and Python 3.10+ CLI (`app.py`). It converts raw invoices, receipts, and email billing notifications into validated, audit-ready JSON records and QuickBooks / Xero / Zoho Books CSV ledgers.

To prevent floating-point rounding errors and accounting discrepancies, all monetary calculations strictly use Python `decimal.Decimal` quantized to 2 decimal places (`0.01`).

---

## 2. Accounts Payable Extraction Workflow
1. **Document Ingestion:** Read raw `.txt`, `.md`, or `.eml` invoices from a file, directory batch, or inline `--text`.
2. **Entity & Header Parsing:** Extract `vendor`, `invoice_number`, `invoice_date`, `due_date`, and `currency` (`USD`, `EUR`, `GBP`, `INR`, `AED`).
3. **Exact Decimal Extraction:** Parse `subtotal`, `tax_amount` (Tax/VAT/GST), and `total` as `Decimal('0.01')` values.
4. **GL Auto-Classification:** Classify each expense into standard Chart of Accounts General Ledger categories.
5. **Reconciliation & Anomaly Audit:** Verify `Subtotal + Tax == Total`, detect duplicates across batches, and flag anomalies.
6. **Accounting Export:** Emit structured JSON or QuickBooks / Xero CSV ledgers.

---

## 3. Chart of Accounts GL Classification Table

| General Ledger Category | Inclusion Criteria | Example Vendor Keywords |
| :--- | :--- | :--- |
| **Cloud & Infrastructure** | Compute, storage, CDN, hosting, developer repos. | AWS, Google Cloud, Azure, DigitalOcean, Cloudflare, GitHub |
| **Software & Subscriptions** | SaaS tools, licenses, productivity apps, AI APIs. | Slack, Notion, Zoom, Atlassian, OpenAI, Figma |
| **Professional Services** | Legal, accounting, consulting, contractor invoices. | Deloitte, KPMG, Upwork, LegalZoom, Advisory |
| **Advertising & Marketing** | Paid ads, SEO platforms, email marketing. | Google Ads, Meta Ads, LinkedIn Ads, HubSpot, Mailchimp |
| **Travel & Entertainment** | Flights, hotels, rideshare, client meals. | Delta, Marriott, Uber, Airbnb, Lyft |
| **Office Supplies & Equipment** | Hardware, laptops, furniture, stationery. | Apple Store, Dell, Staples, Best Buy |
| **Utilities & Rent** | Office lease, electricity, telecom, internet. | WeWork, Comcast, Verizon, Vodafone |
| **General & Administrative** | Bank fees, insurance, permits, miscellaneous. | Chase, PayPal, Insurance, Filing Fee |

---

## 4. Decimal Reconciliation & Anomaly Detection Rules
- **`MATH_MISMATCH`:** `abs((Subtotal + Tax) - Total) > Decimal('0.01')` -> sets `math_verified: false`.
- **`DUPLICATE_INVOICE`:** Batch contains repeated `(vendor, invoice_number)` or `(vendor, invoice_date, total)` pairs.
- **`MISSING_DATE`:** No valid `invoice_date` found in document.
- **`HIGH_TAX_RATE`:** `Tax / Subtotal > 0.30` (30%).

---

## 5. Exact CLI Execution Commands
Run the zero-dependency Python 3.10+ CLI (`app.py`):

1. **Extract a single invoice file (human-readable or JSON) and export QuickBooks CSV:**
   `python app.py extract ./invoice_001.txt --json --csv quickbooks_ledger.csv --format quickbooks`

2. **Extract directly from inline receipt text:**
   `python app.py extract --text "Vendor: AWS\nInvoice #: INV-101\nDate: 2026-03-01\nSubtotal: $100.00\nTax: $10.00\nTotal: $110.00" --json`

3. **Batch-reconcile a folder of invoices (detect duplicates, sum spend by GL category, export Xero CSV):**
   `python app.py reconcile ./monthly_invoices/ --json --csv xero_ledger.csv --format xero`

4. **Run the built-in 5-case verification suite:**
   `python app.py self-test`

---

## 6. Accounting CSV Schemas
- **QuickBooks / Standard Ledger (`--format quickbooks`):**
  `InvoiceNumber,Vendor,InvoiceDate,DueDate,Currency,Subtotal,TaxAmount,Total,GLCategory,MathVerified,AnomalyFlags`
- **Xero Bills Import (`--format xero`):**
  `*ContactName,InvoiceNumber,InvoiceDate,DueDate,Description,Quantity,UnitAmount,AccountCode,TaxType,Currency`

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read, Write, Bash(python3 *)`
- **Execution & Privacy Disclosure:** 100% offline local Decimal accounting extractor & CSV ledger exporter.




