---
name: finaudit-invoice-anomaly-auditor
description: Privacy-first local invoice, PO, and expense anomaly auditor — checks CSV/JSON ledgers offline for math errors, duplicate billing, PO overcharges, and high-value approval gates.
---

# FinAudit Local — Invoice, PO & Expense Anomaly Auditor

Protect your business from double payments, vendor overbilling, and invoice math errors — **100% locally** without uploading sensitive financial data to third-party servers.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Audit a local `.csv` or `.json` invoice, vendor bill, or expense sheet before releasing payouts.
- Detect **duplicate invoice IDs or double-billing**, **`subtotal + tax != total` math discrepancies**, and **3-way PO overcharges**.
- Generate a clean **CFO Exception Report** with `flagged_financial_exposure`, `audit_health_score (0–100)`, and vendor spend breakdown.

---

## Step 1: Run the Deterministic Local Ledger Audit

Always execute the bundled zero-dependency Python auditor first (never eyeball financial spreadsheets manually):

```bash
python scripts/audit_invoices.py --file ./invoices.csv --approval-limit 5000
```

Supported input formats: `.csv` and `.json` (automatically maps common column names like `invoice_id`/`bill_no`, `vendor`/`supplier`, `subtotal`/`amount`, `tax`/`vat`/`gst`, `total`, `po_amount`).

---

## Step 2: Present the CFO Exception Report

Structure the output cleanly for finance leads and founders:
1. **Executive Summary:** Total Invoices Audited, Total Ledger Value, **Flagged Financial Exposure**, Audit Health Score (`XX/100`), and Verdict (`CLEAN_FOR_PAYMENT` / `HOLD_FOR_REVIEW` / `REJECT_ANOMALIES`).
2. **Critical & High Anomalies Table:** `Severity | Rule | Invoice # | Vendor | Amount | Issue | Recommended Action`.
3. **Top Vendor Spend Breakdown:** Summarized from `top_vendors`.
4. **Vendor Dispute Drafts (On Request):** Draft polite, firm credit-note / clarification emails for any `FIN-001` (math mismatch), `FIN-002` (duplicate), or `FIN-003` (PO overcharge) finding.

---

## Mandatory Financial Safety Rule

- Never auto-approve or initiate bank transfers without human review. Always recommend holding payment on any `CRITICAL` or `HIGH` finding until the vendor issues a corrected invoice or credit note.
