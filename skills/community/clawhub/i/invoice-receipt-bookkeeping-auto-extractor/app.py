#!/usr/bin/env python3
"""
Invoice, Receipt & Bookkeeping Auto-Extractor
Author: Mohammad Nazir / Vexora AI
License: MIT / Zero-Cost Standard Library Python 3.10+ ($0.00)
"""

import argparse
import csv
import json
import os
import re
import sys
import tempfile
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional

GL_RULES = [
    ("Cloud & Infrastructure", ["aws", "amazon web services", "google cloud", "azure", "cloud", "server", "hosting", "heroku", "cloudflare", "digitalocean", "github"]),
    ("Software & Subscriptions", ["saas", "software", "license", "subscription", "openai", "slack", "notion", "zoom", "atlassian", "figma"]),
    ("Professional Services", ["legal", "consulting", "accounting", "audit", "contractor", "advisory", "attorney"]),
    ("Advertising & Marketing", ["google ads", "meta ads", "facebook ads", "marketing", "campaign", "hubspot", "mailchimp", "seo"]),
    ("Travel & Entertainment", ["flight", "airline", "hotel", "marriott", "uber", "lyft", "airbnb", "meal", "travel", "restaurant"]),
    ("Office Supplies & Equipment", ["laptop", "monitor", "staples", "dell", "apple store", "best buy", "keyboard", "office supplies"]),
    ("Utilities & Rent", ["electricity", "water", "rent", "lease", "wework", "telecom", "internet", "vodafone", "comcast"]),
]


class InvoiceExtractor:
    """Extracts structured financial data from raw invoice/receipt text using exact Decimal arithmetic."""

    @staticmethod
    def _parse_decimal(value_str: Optional[str]) -> Decimal:
        if not value_str:
            return Decimal("0.00")
        cleaned = re.sub(r"[^\d.-]", "", value_str.replace(",", ""))
        try:
            return Decimal(cleaned).quantize(Decimal("0.01"))
        except (InvalidOperation, ValueError):
            return Decimal("0.00")

    @staticmethod
    def _classify_gl(text: str) -> str:
        lower = text.lower()
        for category, keywords in GL_RULES:
            if any(k in lower for k in keywords):
                return category
        return "General & Administrative"

    @classmethod
    def extract_text(cls, text: str, source_name: str = "<inline>") -> Dict[str, Any]:
        # Vendor
        vendor_match = re.search(
            r"(?:vendor|from|merchant|supplier|company)[:\s]+([^\n\r]+)", text, re.IGNORECASE
        )
        if vendor_match:
            vendor = vendor_match.group(1).strip()
        else:
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            vendor = lines[0] if lines else "Unknown Vendor"

        # Invoice / Receipt Number
        inv_match = re.search(
            r"(?:invoice\s*(?:#|no\.?|number)|receipt\s*(?:#|no\.?)|inv\s*#)[:\s]*([A-Za-z0-9\-_/]+)",
            text,
            re.IGNORECASE,
        )
        invoice_number = inv_match.group(1).strip() if inv_match else "INV-UNKNOWN"

        # Dates
        dates = re.findall(r"\b\d{4}[-/]\d{2}[-/]\d{2}\b|\b\d{2}[-/]\d{2}[-/]\d{4}\b", text)
        invoice_date = dates[0].replace("/", "-") if len(dates) >= 1 else "1970-01-01"
        due_date = dates[1].replace("/", "-") if len(dates) >= 2 else invoice_date

        # Currency
        curr_match = re.search(r"(\bUSD\b|\bEUR\b|\bGBP\b|\bINR\b|\bAED\b|\$|€|£|₹)", text)
        curr_raw = curr_match.group(1) if curr_match else "USD"
        curr_map = {"$": "USD", "€": "EUR", "£": "GBP", "₹": "INR"}
        currency = curr_map.get(curr_raw, curr_raw.upper())

        # Monetary fields (negative lookbehind prevents 'Subtotal' from matching 'Total')
        subtotal_match = re.search(
            r"(?:subtotal|sub-total|net\s*amount)[:\s]*([\$€£₹]?\s*[\d,]+(?:\.\d{1,2})?)",
            text,
            re.IGNORECASE,
        )
        tax_match = re.search(
            r"(?:sales\s*tax|tax|vat|gst)(?:\s*\([^)]+\))?[:\s]*([\$€£₹]?\s*[\d,]+(?:\.\d{1,2})?)",
            text,
            re.IGNORECASE,
        )
        total_match = re.search(
            r"(?<!sub)(?<!sub-)\b(?:grand\s*total|balance\s*due|amount\s*due|total)\b[:\s]*([\$€£₹]?\s*[\d,]+(?:\.\d{1,2})?)",
            text,
            re.IGNORECASE,
        )

        subtotal = cls._parse_decimal(subtotal_match.group(1) if subtotal_match else None)
        tax_amount = cls._parse_decimal(tax_match.group(1) if tax_match else None)
        total = cls._parse_decimal(total_match.group(1) if total_match else None)

        if subtotal == Decimal("0.00") and total != Decimal("0.00"):
            subtotal = (total - tax_amount).quantize(Decimal("0.01"))
        if total == Decimal("0.00") and subtotal != Decimal("0.00"):
            total = (subtotal + tax_amount).quantize(Decimal("0.01"))

        gl_category = cls._classify_gl(text)

        anomaly_flags: List[str] = []
        calc_total = (subtotal + tax_amount).quantize(Decimal("0.01"))
        math_verified = abs(calc_total - total) <= Decimal("0.01")

        if not math_verified:
            anomaly_flags.append("MATH_MISMATCH")
        if invoice_date == "1970-01-01":
            anomaly_flags.append("MISSING_DATE")
        if subtotal > Decimal("0.00") and (tax_amount / subtotal) > Decimal("0.30"):
            anomaly_flags.append("HIGH_TAX_RATE")

        return {
            "source": source_name,
            "vendor": vendor,
            "invoice_number": invoice_number,
            "invoice_date": invoice_date,
            "due_date": due_date,
            "currency": currency,
            "subtotal": str(subtotal),
            "tax_amount": str(tax_amount),
            "total": str(total),
            "gl_category": gl_category,
            "math_verified": math_verified,
            "anomaly_flags": anomaly_flags,
        }


class BatchReconciler:
    """Batch ingestion, duplicate detection, spend aggregation, and CSV ledger export."""

    @staticmethod
    def detect_duplicates(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        seen_inv = set()
        seen_composite = set()
        for rec in records:
            vendor_k = rec.get("vendor", "").strip().lower()
            inv_k = rec.get("invoice_number", "").strip().lower()
            comp_k = (vendor_k, rec.get("invoice_date", ""), rec.get("total", "0.00"))
            inv_pair = (vendor_k, inv_k)

            is_dup = False
            if inv_k != "inv-unknown" and inv_pair in seen_inv:
                is_dup = True
            elif comp_k in seen_composite:
                is_dup = True

            if is_dup:
                if "DUPLICATE_INVOICE" not in rec["anomaly_flags"]:
                    rec["anomaly_flags"].append("DUPLICATE_INVOICE")
            else:
                if inv_k != "inv-unknown":
                    seen_inv.add(inv_pair)
                seen_composite.add(comp_k)
        return records

    @staticmethod
    def summarize_batch(records: List[Dict[str, Any]]) -> Dict[str, Any]:
        by_category: Dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
        by_currency: Dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
        total_tax = Decimal("0.00")
        anomalous = 0

        for rec in records:
            amt = Decimal(rec["total"])
            tax = Decimal(rec["tax_amount"])
            by_category[rec["gl_category"]] += amt
            by_currency[rec["currency"]] += amt
            total_tax += tax
            if rec["anomaly_flags"]:
                anomalous += 1

        return {
            "total_documents": len(records),
            "anomalous_documents": anomalous,
            "clean_documents": len(records) - anomalous,
            "total_tax": str(total_tax.quantize(Decimal("0.01"))),
            "spend_by_category": {k: str(v.quantize(Decimal("0.01"))) for k, v in sorted(by_category.items())},
            "spend_by_currency": {k: str(v.quantize(Decimal("0.01"))) for k, v in sorted(by_currency.items())},
            "records": records,
        }

    @staticmethod
    def export_quickbooks_csv(records: List[Dict[str, Any]], filepath: str) -> None:
        fieldnames = [
            "InvoiceNumber",
            "Vendor",
            "InvoiceDate",
            "DueDate",
            "Currency",
            "Subtotal",
            "TaxAmount",
            "Total",
            "GLCategory",
            "MathVerified",
            "AnomalyFlags",
        ]
        with open(filepath, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for rec in records:
                writer.writerow({
                    "InvoiceNumber": rec["invoice_number"],
                    "Vendor": rec["vendor"],
                    "InvoiceDate": rec["invoice_date"],
                    "DueDate": rec["due_date"],
                    "Currency": rec["currency"],
                    "Subtotal": rec["subtotal"],
                    "TaxAmount": rec["tax_amount"],
                    "Total": rec["total"],
                    "GLCategory": rec["gl_category"],
                    "MathVerified": str(rec["math_verified"]),
                    "AnomalyFlags": ";".join(rec["anomaly_flags"]),
                })

    @staticmethod
    def export_xero_csv(records: List[Dict[str, Any]], filepath: str) -> None:
        fieldnames = [
            "*ContactName",
            "InvoiceNumber",
            "InvoiceDate",
            "DueDate",
            "Description",
            "Quantity",
            "UnitAmount",
            "AccountCode",
            "TaxType",
            "Currency",
        ]
        with open(filepath, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for rec in records:
                writer.writerow({
                    "*ContactName": rec["vendor"],
                    "InvoiceNumber": rec["invoice_number"],
                    "InvoiceDate": rec["invoice_date"],
                    "DueDate": rec["due_date"],
                    "Description": f"Auto-extracted invoice {rec['invoice_number']}",
                    "Quantity": "1",
                    "UnitAmount": rec["subtotal"],
                    "AccountCode": rec["gl_category"],
                    "TaxType": "Tax on Purchases" if Decimal(rec["tax_amount"]) > 0 else "Tax Exempt",
                    "Currency": rec["currency"],
                })


def _load_records_from_path(path: str) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            records.append(InvoiceExtractor.extract_text(f.read(), source_name=os.path.basename(path)))
    elif os.path.isdir(path):
        for fname in sorted(os.listdir(path)):
            if fname.lower().endswith((".txt", ".md", ".eml")):
                fpath = os.path.join(path, fname)
                if os.path.isfile(fpath):
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        records.append(InvoiceExtractor.extract_text(f.read(), source_name=fname))
    else:
        raise FileNotFoundError(f"Input path does not exist: {path}")
    return records


def run_self_tests() -> bool:
    """Run 5 deterministic isolated tests covering Decimal math, VAT/GST, anomalies, duplicates, and CSV export."""
    print("[-] Running Vexora AI Invoice Auto-Extractor Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmpdir:
        # Test 1: Clean USD SaaS/Cloud Invoice
        inv1 = (
            "Vendor: CloudScale AWS Hosting\n"
            "Invoice #: INV-2026-9901\n"
            "Date: 2026-03-30\n"
            "Due Date: 2026-04-30\n"
            "Subtotal: $1,500.00\n"
            "Tax: $150.00\n"
            "Total: $1,650.00\n"
        )
        r1 = InvoiceExtractor.extract_text(inv1, "inv1.txt")
        t1 = (
            r1["vendor"] == "CloudScale AWS Hosting"
            and r1["currency"] == "USD"
            and r1["total"] == "1650.00"
            and r1["gl_category"] == "Cloud & Infrastructure"
            and r1["math_verified"] is True
            and not r1["anomaly_flags"]
        )
        print(f"  [1] Clean USD Cloud Invoice   : {'PASS' if t1 else 'FAIL'} (Total: {r1['total']}, GL: {r1['gl_category']})")

        # Test 2: Multi-Currency EUR VAT Receipt
        inv2 = (
            "Merchant: Berlin Design Consulting GmbH\n"
            "Receipt #: REC-4410\n"
            "Date: 2026-04-02\n"
            "Subtotal: €200.00\n"
            "VAT (19%): €38.00\n"
            "Grand Total: €238.00\n"
        )
        r2 = InvoiceExtractor.extract_text(inv2, "inv2.txt")
        t2 = r2["currency"] == "EUR" and r2["tax_amount"] == "38.00" and r2["total"] == "238.00" and r2["math_verified"] is True
        print(f"  [2] Multi-Currency EUR VAT    : {'PASS' if t2 else 'FAIL'} (Currency: {r2['currency']}, Tax: {r2['tax_amount']})")

        # Test 3: Math-Mismatch Anomaly Flagging
        inv3 = (
            "Vendor: Slack Technologies\n"
            "Invoice #: SLK-778\n"
            "Date: 2026-04-05\n"
            "Subtotal: $100.00\n"
            "Tax: $10.00\n"
            "Total: $125.00\n"
        )
        r3 = InvoiceExtractor.extract_text(inv3, "inv3.txt")
        t3 = r3["math_verified"] is False and "MATH_MISMATCH" in r3["anomaly_flags"]
        print(f"  [3] Math Mismatch Detection   : {'PASS' if t3 else 'FAIL'} (Flags: {r3['anomaly_flags']})")

        # Test 4: Batch Duplicate Invoice Detection
        for name, body in [("a.txt", inv1), ("b_dup.txt", inv1), ("c.txt", inv2)]:
            with open(os.path.join(tmpdir, name), "w", encoding="utf-8") as f:
                f.write(body)
        batch = BatchReconciler.detect_duplicates(_load_records_from_path(tmpdir))
        summary = BatchReconciler.summarize_batch(batch)
        t4 = summary["total_documents"] == 3 and summary["anomalous_documents"] == 1 and any(
            "DUPLICATE_INVOICE" in rec["anomaly_flags"] for rec in batch
        )
        print(f"  [4] Batch Duplicate Detection : {'PASS' if t4 else 'FAIL'} (Docs: {summary['total_documents']}, Anomalies: {summary['anomalous_documents']})")

        # Test 5: QuickBooks & Xero CSV Export Validation
        qb_csv = os.path.join(tmpdir, "qb.csv")
        xero_csv = os.path.join(tmpdir, "xero.csv")
        BatchReconciler.export_quickbooks_csv(batch, qb_csv)
        BatchReconciler.export_xero_csv(batch, xero_csv)
        with open(qb_csv, "r", encoding="utf-8") as f:
            qb_rows = list(csv.DictReader(f))
        with open(xero_csv, "r", encoding="utf-8") as f:
            xero_rows = list(csv.DictReader(f))
        t5 = len(qb_rows) == 3 and len(xero_rows) == 3 and qb_rows[0]["InvoiceNumber"] == "INV-2026-9901"
        print(f"  [5] QuickBooks & Xero CSV     : {'PASS' if t5 else 'FAIL'} (QB rows: {len(qb_rows)}, Xero rows: {len(xero_rows)})")

        return all([t1, t2, t3, t4, t5])


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Invoice, Receipt & Bookkeeping Auto-Extractor (Vexora AI)",
        prog="app.py",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # extract
    p_ext = subparsers.add_parser("extract", help="Extract structured fields from an invoice file, directory, or inline text")
    p_ext.add_argument("path", nargs="?", help="Path to invoice file or directory")
    p_ext.add_argument("--text", type=str, help="Inline raw invoice/receipt text")
    p_ext.add_argument("--json", action="store_true", help="Output structured JSON")
    p_ext.add_argument("--csv", type=str, help="Optional CSV ledger output path")
    p_ext.add_argument("--format", choices=["quickbooks", "xero"], default="quickbooks", help="CSV schema format")

    # reconcile
    p_rec = subparsers.add_parser("reconcile", help="Batch-reconcile a directory of invoices and detect duplicates")
    p_rec.add_argument("path", help="Directory containing .txt/.md/.eml invoices")
    p_rec.add_argument("--json", action="store_true", help="Output full reconciliation summary as JSON")
    p_rec.add_argument("--csv", type=str, help="Optional CSV ledger output path")
    p_rec.add_argument("--format", choices=["quickbooks", "xero"], default="quickbooks", help="CSV schema format")

    # self-test
    subparsers.add_parser("self-test", help="Run built-in 5-case accounting verification suite")

    args = parser.parse_args()

    if args.command == "extract":
        if args.text:
            records = [InvoiceExtractor.extract_text(args.text)]
        elif args.path:
            records = _load_records_from_path(args.path)
        else:
            print("Error: Provide a file/directory path or --text.", file=sys.stderr)
            sys.exit(1)

        records = BatchReconciler.detect_duplicates(records)
        if args.csv:
            if args.format == "xero":
                BatchReconciler.export_xero_csv(records, args.csv)
            else:
                BatchReconciler.export_quickbooks_csv(records, args.csv)

        payload: Any = records[0] if len(records) == 1 else records
        if args.json:
            print(json.dumps(payload, indent=2))
        else:
            for rec in records:
                print(
                    f"[{rec['invoice_number']}] {rec['vendor']} | {rec['currency']} {rec['total']} "
                    f"(Sub: {rec['subtotal']}, Tax: {rec['tax_amount']}) | GL: {rec['gl_category']} | "
                    f"Math OK: {rec['math_verified']} | Flags: {rec['anomaly_flags'] or 'None'}"
                )
        sys.exit(0)

    elif args.command == "reconcile":
        records = BatchReconciler.detect_duplicates(_load_records_from_path(args.path))
        summary = BatchReconciler.summarize_batch(records)
        if args.csv:
            if args.format == "xero":
                BatchReconciler.export_xero_csv(records, args.csv)
            else:
                BatchReconciler.export_quickbooks_csv(records, args.csv)

        if args.json:
            print(json.dumps(summary, indent=2))
        else:
            print(f"Documents: {summary['total_documents']} | Clean: {summary['clean_documents']} | Anomalies: {summary['anomalous_documents']}")
            print(f"Total Tax: {summary['total_tax']} | By Currency: {summary['spend_by_currency']}")
            print(f"By GL Category: {summary['spend_by_category']}")
        sys.exit(0)

    elif args.command == "self-test":
        ok = run_self_tests()
        if ok:
            print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
            sys.exit(0)
        print("\n[-] One or more self-tests failed! EXIT CODE 1.")
        sys.exit(1)

    else:
        parser.print_help()
        sys.exit(0)


if __name__ == "__main__":
    main()
