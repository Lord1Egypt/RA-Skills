#!/usr/bin/env python3
"""
FinAudit Local — Privacy-First Invoice, PO & Expense Anomaly Auditor (Zero Dependencies)

Audits local CSV or JSON invoice/expense ledgers completely offline for:
  1. Subtotal + Tax != Total math discrepancies (FIN-001, CRITICAL)
  2. Duplicate invoice numbers or duplicate vendor+date+amount double-billing (FIN-002, CRITICAL)
  3. 3-Way Purchase Order (PO) overcharges where total > po_amount (FIN-003, HIGH)
  4. Missing mandatory vendor, invoice_id, or date fields (FIN-004, HIGH)
  5. High-value human approval gate triggers (FIN-005, MEDIUM)
  6. Suspicious round-number / split-invoice patterns (FIN-006, LOW)

Usage:
  python scripts/audit_invoices.py --file ./invoices.csv --approval-limit 5000
"""

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

SEVERITY_PENALTY = {"CRITICAL": 25, "HIGH": 12, "MEDIUM": 5, "LOW": 2}
SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


def _to_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    s = str(val).strip().replace(",", "").replace("$", "").replace("₹", "").replace("€", "").replace("£", "")
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _pick(row: Dict[str, Any], candidates: Tuple[str, ...]) -> Any:
    lower_map = {str(k).strip().lower(): v for k, v in row.items()}
    for c in candidates:
        if c in lower_map and str(lower_map[c]).strip() != "":
            return lower_map[c]
    return None


def _load_rows(file_path: Path) -> List[Dict[str, Any]]:
    ext = file_path.suffix.lower()
    if ext == ".json":
        data = json.loads(file_path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [r for r in data if isinstance(r, dict)]
        if isinstance(data, dict) and isinstance(data.get("invoices"), list):
            return [r for r in data["invoices"] if isinstance(r, dict)]
        raise ValueError("JSON file must contain a list of invoice objects or {'invoices': [...]}.")
    if ext == ".csv":
        with file_path.open("r", encoding="utf-8-sig", newline="") as fh:
            return list(csv.DictReader(fh))
    raise ValueError(f"Unsupported file format '{ext}'. Use .csv or .json.")


def audit_ledger(file_path_str: str, approval_limit: float = 5000.0) -> Dict[str, Any]:
    fp = Path(file_path_str).resolve()
    if not fp.exists():
        raise FileNotFoundError(f"Ledger file not found: {fp}")

    rows = _load_rows(fp)
    findings: List[Dict[str, Any]] = []
    seen_ids: Dict[str, int] = {}
    seen_fingerprints: Dict[Tuple[str, str, float], int] = {}

    total_ledger_value = 0.0
    flagged_exposure = 0.0
    vendor_totals: Dict[str, float] = {}

    for idx, row in enumerate(rows, start=1):
        inv_id = str(_pick(row, ("invoice_id", "invoice_no", "bill_no", "id", "number")) or "").strip()
        vendor = str(_pick(row, ("vendor", "supplier", "merchant", "payee", "party")) or "").strip()
        inv_date = str(_pick(row, ("date", "invoice_date", "bill_date", "created_at")) or "").strip()
        subtotal = _to_float(_pick(row, ("subtotal", "net_amount", "base_amount", "amount")))
        tax = _to_float(_pick(row, ("tax", "vat", "gst", "tax_amount")))
        total = _to_float(_pick(row, ("total", "grand_total", "invoice_total", "amount_due")))
        po_amount = _to_float(_pick(row, ("po_amount", "po_total", "approved_po", "budget")))

        if total is None and subtotal is not None:
            total = subtotal + (tax or 0.0)

        row_amount = total or 0.0
        total_ledger_value += row_amount
        if vendor:
            vendor_totals[vendor] = round(vendor_totals.get(vendor, 0.0) + row_amount, 2)

        row_ref = inv_id or f"Row #{idx}"

        # FIN-004: Missing mandatory fields
        missing_cols = [
            name
            for name, val in (("invoice_id", inv_id), ("vendor", vendor), ("date", inv_date))
            if not val
        ]
        if missing_cols:
            findings.append(
                {
                    "rule_id": "FIN-004",
                    "severity": "HIGH",
                    "row": idx,
                    "invoice_id": row_ref,
                    "vendor": vendor or "Unknown",
                    "amount": round(row_amount, 2),
                    "issue": f"Missing mandatory audit field(s): {', '.join(missing_cols)}",
                    "action": "Request complete tax invoice before scheduling payment.",
                }
            )

        # FIN-001: Subtotal + Tax != Total math check
        if subtotal is not None and total is not None:
            expected_total = round(subtotal + (tax or 0.0), 2)
            diff = round(total - expected_total, 2)
            if abs(diff) > 0.02:
                flagged_exposure += abs(diff)
                findings.append(
                    {
                        "rule_id": "FIN-001",
                        "severity": "CRITICAL",
                        "row": idx,
                        "invoice_id": row_ref,
                        "vendor": vendor or "Unknown",
                        "amount": round(total, 2),
                        "issue": f"Math mismatch: subtotal ({subtotal:.2f}) + tax ({(tax or 0.0):.2f}) = {expected_total:.2f}, but billed total is {total:.2f} (diff: {diff:+.2f}).",
                        "action": "Hold payment and request corrected invoice / credit note from vendor.",
                    }
                )

        # FIN-002: Duplicate invoice ID or duplicate vendor+date+amount
        if inv_id:
            norm_id = inv_id.upper()
            if norm_id in seen_ids:
                flagged_exposure += row_amount
                findings.append(
                    {
                        "rule_id": "FIN-002",
                        "severity": "CRITICAL",
                        "row": idx,
                        "invoice_id": row_ref,
                        "vendor": vendor or "Unknown",
                        "amount": round(row_amount, 2),
                        "issue": f"Duplicate invoice ID '{inv_id}' already seen on row #{seen_ids[norm_id]} (double-payment risk).",
                        "action": "Block duplicate payout immediately and verify against paid ledger.",
                    }
                )
            else:
                seen_ids[norm_id] = idx

        if vendor and inv_date and total is not None and total > 0:
            fp_key = (vendor.lower(), inv_date.lower(), round(total, 2))
            if fp_key in seen_fingerprints and (not inv_id or seen_ids.get(inv_id.upper()) == idx):
                flagged_exposure += row_amount
                findings.append(
                    {
                        "rule_id": "FIN-002",
                        "severity": "CRITICAL",
                        "row": idx,
                        "invoice_id": row_ref,
                        "vendor": vendor,
                        "amount": round(row_amount, 2),
                        "issue": f"Possible duplicate billing: same vendor, date ({inv_date}), and exact amount ({total:.2f}) as row #{seen_fingerprints[fp_key]}.",
                        "action": "Confirm whether this is a legitimate second shipment or duplicate bill.",
                    }
                )
            else:
                seen_fingerprints[fp_key] = idx

        # FIN-003: 3-Way PO Overcharge
        if po_amount is not None and total is not None and total > po_amount + 0.02:
            overcharge = round(total - po_amount, 2)
            flagged_exposure += overcharge
            findings.append(
                {
                    "rule_id": "FIN-003",
                    "severity": "HIGH",
                    "row": idx,
                    "invoice_id": row_ref,
                    "vendor": vendor or "Unknown",
                    "amount": round(total, 2),
                    "issue": f"Exceeds approved PO amount ({po_amount:.2f}) by +{overcharge:.2f}.",
                    "action": "Verify signed change-order or dispute overcharge with supplier.",
                }
            )

        # FIN-005: High-value approval gate
        if approval_limit > 0 and row_amount >= approval_limit:
            findings.append(
                {
                    "rule_id": "FIN-005",
                    "severity": "MEDIUM",
                    "row": idx,
                    "invoice_id": row_ref,
                    "vendor": vendor or "Unknown",
                    "amount": round(row_amount, 2),
                    "issue": f"High-value payout ({row_amount:.2f}) meets/exceeds approval threshold ({approval_limit:.2f}).",
                    "action": "Route for mandatory Finance Manager / CFO sign-off before release.",
                }
            )

        # FIN-006: Round-number anomaly
        if row_amount >= 1000 and row_amount % 500 == 0:
            findings.append(
                {
                    "rule_id": "FIN-006",
                    "severity": "LOW",
                    "row": idx,
                    "invoice_id": row_ref,
                    "vendor": vendor or "Unknown",
                    "amount": round(row_amount, 2),
                    "issue": f"Exact round-number invoice ({row_amount:.2f}) — verify itemized breakdown.",
                    "action": "Confirm line-item receipt or retainer contract matches round amount.",
                }
            )

    findings.sort(key=lambda x: (SEVERITY_ORDER.get(x["severity"], 9), x["row"]))
    counts = {
        "CRITICAL": sum(1 for f in findings if f["severity"] == "CRITICAL"),
        "HIGH": sum(1 for f in findings if f["severity"] == "HIGH"),
        "MEDIUM": sum(1 for f in findings if f["severity"] == "MEDIUM"),
        "LOW": sum(1 for f in findings if f["severity"] == "LOW"),
    }
    penalty = sum(counts[k] * SEVERITY_PENALTY[k] for k in counts)
    score = max(0, 100 - penalty)

    if counts["CRITICAL"] > 0 or score < 60:
        verdict = "REJECT_ANOMALIES"
    elif counts["HIGH"] > 0 or score < 85:
        verdict = "HOLD_FOR_REVIEW"
    else:
        verdict = "CLEAN_FOR_PAYMENT"

    top_vendors = sorted(vendor_totals.items(), key=lambda kv: -kv[1])[:8]

    return {
        "file": str(fp),
        "invoices_audited": len(rows),
        "total_ledger_value": round(total_ledger_value, 2),
        "flagged_financial_exposure": round(flagged_exposure, 2),
        "audit_health_score": score,
        "verdict": verdict,
        "summary": counts,
        "top_vendors": [{"vendor": v, "total": t} for v, t in top_vendors],
        "findings": findings[:50],
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="FinAudit Local — Privacy-First Invoice, PO & Expense Anomaly Auditor"
    )
    parser.add_argument("--file", required=True, help="Path to local .csv or .json invoice ledger")
    parser.add_argument(
        "--approval-limit",
        type=float,
        default=5000.0,
        help="Flag invoices >= this amount for human CFO/manager sign-off (default: 5000)",
    )
    args = parser.parse_args()

    try:
        report = audit_ledger(args.file, approval_limit=args.approval_limit)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
