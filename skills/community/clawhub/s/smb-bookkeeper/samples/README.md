# Samples — SAMPLE DATA ONLY

Every file here is **fictional sample data, clearly labelled SAMPLE**.
The business ("Rahim Electric Works, Pabna") and all eight clients are
invented. Phone numbers are placeholders (`01XXX-XXXXXX`) and the email
is an `example.com` address. Nothing here is a real client result.

## Files

| File | What it is |
|---|---|
| `invoice-input.json` | One invoice as input: 3 ceiling fan fittings for Karim Traders, ৳4,500 + 15% VAT = ৳5,175, due 2026-11-20. The 15% VAT in this file is a **user-set rate typed into the sample input** — the skill never hard-codes a tax rate. Number INV-2026-009 is the next number after the ledger (INV-2026-001…008), so this file and the ledger never claim the same invoice twice. |
| `invoice-input-bn.json` | The same job in Bengali — same number (INV-2026-009), same amounts (৳5,175 with VAT). A bill's two language versions never show different totals. |
| `invoice-sample-en.html` | The generated English invoice from `invoice-input.json` (subtotal ৳4,500 + VAT ৳675 = total ৳5,175). |
| `invoice-sample-bn.html` | The generated Bengali invoice from `invoice-input-bn.json` (total ৳5,175, same VAT). |
| `receipt-sample.html` | Receipt for `invoice-input.json` with ৳4,500 paid on 2026-11-05. This is a **partial payment**: total ৳5,175, paid ৳4,500, বাকি ৳675 still owed. That is the intended demonstration — the receipt shows the remaining balance, it is not an error. |
| `invoices.json` | Ledger of 8 sample invoices in mixed states: 1 paid (late, paid 2026-11-04), 4 overdue (35 / 16 / 8 / 2 days), 1 due today, 1 due in 2 days, 1 draft. All dates are relative to the report date 2026-11-11 used in `MEASUREMENTS.md`. |
| `expenses.json` | Ledger of 12 sample expenses, Oct–Nov 2026, total ৳22,870 (October ৳14,270, November ৳8,600). |
| `expenses-sample.csv` | The CSV export of `expenses.json` — opens in any spreadsheet. |
| `overdue-sample.json` | Machine-readable overdue report for `invoices.json` as of 2026-11-11 (6 open, ৳48,650 owed to you, 4 overdue, ৳28,250 overdue). |

Rendered screenshots and print-to-PDF of the two invoices and the
receipt live in `../docs/` (rendered 2026-11-11 in headless Chromium;
see `MEASUREMENTS.md` §11.6).

## Reproduce every generated file

```bash
python3 scripts/bookkeeper.py invoice --input samples/invoice-input.json --out samples/invoice-sample-en.html --config config/bd.json
python3 scripts/bookkeeper.py invoice --input samples/invoice-input-bn.json --out samples/invoice-sample-bn.html --config config/bd.json --lang bn
python3 scripts/bookkeeper.py receipt --input samples/invoice-input.json --out samples/receipt-sample.html --paid-date 2026-11-05 --amount-paid 4500
python3 scripts/bookkeeper.py overdue --invoices samples/invoices.json --as-of 2026-11-11 --json > samples/overdue-sample.json
python3 scripts/bookkeeper.py expense export --ledger samples/expenses.json --out samples/expenses-sample.csv
```

## How the numbers check out (hand-verified, 2026-11-11)

- Invoices: INV-001 ৳4,500 paid; INV-002 ৳8,500; INV-003 ৳6,200; INV-004 ৳3,750; INV-005 ৳9,800; INV-006 ৳5,400; INV-007 ৳15,000; INV-008 ৳7,300 (draft, not counted as owed).
- Owed to you (বাকি): 8,500 + 6,200 + 3,750 + 9,800 + 5,400 + 15,000 = **৳48,650**. Overdue (4 invoices): 8,500 + 6,200 + 3,750 + 9,800 = **৳28,250**.
- November cash flow: invoiced ৳20,400 (INV-006 + INV-007 — the ৳7,300 draft INV-008 is **not** counted as invoiced; it is listed separately as "drafts not yet sent"), received ৳4,500 (INV-001 paid 2026-11-04), expenses ৳8,600, net **−৳4,100**.
- The standalone invoice inputs (INV-2026-009, ৳5,175) are a separate, later job for the same client — they are not in the 8-invoice ledger, so no number is claimed twice with two different totals.
