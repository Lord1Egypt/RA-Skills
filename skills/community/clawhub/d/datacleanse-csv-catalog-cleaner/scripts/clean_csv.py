#!/usr/bin/env python3
"""
DataCleanse Pro — Local-First Messy CSV & E-Commerce Catalog Cleaner (Zero Dependencies)

Profiles, validates, and optionally cleans messy local .csv files (Shopify catalogs,
supplier feeds, CRM exports) offline:
  - Strips BOM, extra whitespace, and invisible control characters
  - Removes exact duplicate rows & flags duplicate SKU / ID / Email keys
  - Normalizes price/currency strings ("$1,299.50" -> "1299.50") and flags negative/invalid numbers
  - Validates email columns and flags missing required fields
  - Exports a clean import-ready CSV when --out is provided

Usage:
  python scripts/clean_csv.py --file ./raw_catalog.csv --out ./clean_catalog.csv --required-cols "sku,title,price"
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Set

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PRICE_COL_HINTS = ("price", "cost", "amount", "mrp", "compare_at_price", "total")
KEY_COL_HINTS = ("sku", "variant_sku", "product_id", "id")


def _clean_cell(val: Any) -> str:
    if val is None:
        return ""
    s = str(val).replace("\ufeff", "").replace("\r", " ").replace("\n", " ")
    return re.sub(r"\s{2,}", " ", s).strip()


def _normalize_price(val: str) -> tuple[str, bool]:
    raw = re.sub(r"[$€£₹,\s]", "", val)
    if not raw:
        return "", False
    try:
        num = float(raw)
        if num < 0:
            return val, False
        return f"{num:.2f}", True
    except ValueError:
        return val, False


def clean_csv_file(
    input_path: str,
    output_path: str = "",
    required_cols_str: str = "",
) -> Dict[str, Any]:
    fp = Path(input_path).resolve()
    if not fp.exists():
        raise FileNotFoundError(f"CSV file not found: {fp}")

    required_cols = [c.strip().lower() for c in required_cols_str.split(",") if c.strip()]

    with fp.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if not reader.fieldnames:
            raise ValueError("CSV file has no header row.")
        raw_headers = list(reader.fieldnames)
        clean_headers = [_clean_cell(h) for h in raw_headers]
        raw_rows = list(reader)

    header_low_map = {h.lower(): h for h in clean_headers}
    missing_schema_cols = [c for c in required_cols if c not in header_low_map]

    seen_rows: Set[tuple] = set()
    seen_keys: Dict[str, int] = {}
    cleaned_rows: List[Dict[str, str]] = []
    issues: List[Dict[str, Any]] = []

    exact_dupes_removed = 0
    duplicate_keys = 0
    prices_normalized = 0
    invalid_prices = 0
    invalid_emails = 0
    missing_req_rows = 0

    for idx, r in enumerate(raw_rows, start=2):
        row = {clean_headers[i]: _clean_cell(r.get(raw_headers[i], "")) for i in range(len(raw_headers))}
        row_tuple = tuple(row[h] for h in clean_headers)

        # 1. Exact duplicate row removal
        if row_tuple in seen_rows:
            exact_dupes_removed += 1
            issues.append({"row": idx, "rule": "CSV-001", "severity": "MEDIUM", "issue": "Exact duplicate row removed."})
            continue
        seen_rows.add(row_tuple)

        row_has_error = False

        # 2. Required columns check
        for req in required_cols:
            actual_col = header_low_map.get(req)
            if actual_col and not row.get(actual_col):
                missing_req_rows += 1
                row_has_error = True
                issues.append({"row": idx, "rule": "CSV-002", "severity": "HIGH", "issue": f"Missing required value in column '{actual_col}'."})

        # 3. Per-column normalization & validation
        for h in clean_headers:
            h_low = h.lower()
            val = row[h]
            if not val:
                continue

            if h_low in KEY_COL_HINTS:
                key_id = f"{h_low}:{val.lower()}"
                if key_id in seen_keys:
                    duplicate_keys += 1
                    row_has_error = True
                    issues.append({"row": idx, "rule": "CSV-003", "severity": "HIGH", "issue": f"Duplicate key '{val}' in '{h}' (first seen row {seen_keys[key_id]})."})
                else:
                    seen_keys[key_id] = idx

            if any(p in h_low for p in PRICE_COL_HINTS):
                norm, ok = _normalize_price(val)
                if ok:
                    if norm != val:
                        prices_normalized += 1
                        row[h] = norm
                else:
                    invalid_prices += 1
                    row_has_error = True
                    issues.append({"row": idx, "rule": "CSV-004", "severity": "HIGH", "issue": f"Invalid or negative price '{val}' in column '{h}'."})

            if "email" in h_low and not EMAIL_RE.match(val):
                invalid_emails += 1
                row_has_error = True
                issues.append({"row": idx, "rule": "CSV-005", "severity": "MEDIUM", "issue": f"Invalid email format '{val}' in column '{h}'."})

        cleaned_rows.append(row)

    written_to = ""
    if output_path:
        out_fp = Path(output_path).resolve()
        out_fp.parent.mkdir(parents=True, exist_ok=True)
        with out_fp.open("w", encoding="utf-8", newline="") as ofh:
            writer = csv.DictWriter(ofh, fieldnames=clean_headers)
            writer.writeheader()
            writer.writerows(cleaned_rows)
        written_to = str(out_fp)

    total_rows = max(1, len(raw_rows))
    error_count = len(missing_schema_cols) * 3 + duplicate_keys + invalid_prices + missing_req_rows
    penalty = min(100, int(round((error_count / total_rows) * 100)) + exact_dupes_removed * 3 + invalid_emails * 4)
    score = max(0, 100 - penalty)
    verdict = "CLEAN_READY_TO_IMPORT" if (score >= 88 and error_count == 0) else ("CLEANED_WITH_WARNINGS" if score >= 60 else "HIGH_DATA_ERRORS")

    return {
        "input_file": str(fp),
        "output_file": written_to or "(dry-run — pass --out clean.csv to export)",
        "columns": clean_headers,
        "missing_required_columns": missing_schema_cols,
        "rows_in": len(raw_rows),
        "rows_out": len(cleaned_rows),
        "exact_duplicates_removed": exact_dupes_removed,
        "duplicate_sku_or_id_count": duplicate_keys,
        "prices_normalized": prices_normalized,
        "invalid_prices": invalid_prices,
        "invalid_emails": invalid_emails,
        "missing_required_values": missing_req_rows,
        "data_quality_score": score,
        "verdict": verdict,
        "issues_sample": issues[:40],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="DataCleanse Pro — Messy CSV & E-Commerce Catalog Cleaner")
    parser.add_argument("--file", required=True, help="Path to input .csv file")
    parser.add_argument("--out", default="", help="Optional output path for cleaned .csv")
    parser.add_argument("--required-cols", default="", help="Comma-separated required columns (e.g. 'sku,title,price')")
    args = parser.parse_args()

    try:
        report = clean_csv_file(args.file, output_path=args.out, required_cols_str=args.required_cols)
    except Exception as exc:
        print(json.dumps({"error": str(exc)}, indent=2))
        return 2

    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
