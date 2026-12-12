#!/usr/bin/env python3
"""Zero-dependency QBO / OFX & 3-column CSV balance tie-out and FITID duplicate verifier.

Verifies:
1. Deterministic integer-cent math: Opening Balance +/- Net Transactions = Closing Balance ($0.00 discrepancy)
2. Unique FITID duplicate detection (and INTU.BID presence) in .qbo / .ofx files
3. QuickBooks Online 3-column CSV hygiene checks (UTF-8, no `$` signs, no `0` in blank debit/credit cells, sign direction)

License: MIT (StatementUnpack — https://statementunpack.com/)
"""

from __future__ import annotations

import argparse
import csv
from decimal import Decimal, InvalidOperation
import pathlib
import re
import sys


def to_cents(val: str) -> int:
    cleaned = val.strip().replace(",", "").replace("$", "")
    if cleaned.startswith("(") and cleaned.endswith(")"):
        cleaned = "-" + cleaned[1:-1]
    try:
        dec = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid numeric amount: {val!r}") from exc
    return int((dec * 100).quantize(Decimal("1")))


def fmt_dollars(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    abs_c = abs(cents)
    return f"{sign}${abs_c // 100:,}.{abs_c % 100:02d}"


def verify_qbo_ofx(path: pathlib.Path, opening_str: str | None = None) -> dict:
    raw = path.read_text(encoding="utf-8", errors="replace")
    tx_blocks = re.findall(r"<STMTTRN>(.*?)</STMTTRN>", raw, re.S | re.I)
    if not tx_blocks:
        # Handle SGML without closing </STMTTRN> tags
        tx_blocks = re.split(r"<STMTTRN>", raw, flags=re.I)[1:]

    amounts: list[int] = []
    fitids: list[str] = []
    dup_fitids: set[str] = set()
    seen: set[str] = set()

    for block in tx_blocks:
        amt_m = re.search(r"<TRNAMT>\s*([^\s<]+)", block, re.I)
        fit_m = re.search(r"<FITID>\s*([^\r\n<]+)", block, re.I)
        if amt_m:
            amounts.append(to_cents(amt_m.group(1)))
        if fit_m:
            fid = fit_m.group(1).strip()
            fitids.append(fid)
            if fid in seen:
                dup_fitids.add(fid)
            seen.add(fid)

    intu_m = re.search(r"<INTU\.BID>\s*([^\s<]+)", raw, re.I)
    bal_m = re.search(r"<LEDGERBAL>.*?<BALAMT>\s*([^\s<]+)", raw, re.S | re.I)
    ledger_closing = to_cents(bal_m.group(1)) if bal_m else None
    net_cents = sum(amounts)

    reconciled = None
    diff_cents = None
    opening_cents = to_cents(opening_str) if opening_str is not None else None
    if opening_cents is not None and ledger_closing is not None:
        expected_closing = opening_cents + net_cents
        diff_cents = expected_closing - ledger_closing
        reconciled = diff_cents == 0

    return {
        "file": str(path),
        "format": path.suffix.lower().lstrip("."),
        "transactions": len(amounts),
        "unique_fitids": len(seen),
        "duplicate_fitids": sorted(dup_fitids),
        "missing_fitids": max(0, len(amounts) - len(fitids)),
        "intu_bid": intu_m.group(1).strip() if intu_m else None,
        "net_cents": net_cents,
        "net_formatted": fmt_dollars(net_cents),
        "opening_cents": opening_cents,
        "ledger_closing_cents": ledger_closing,
        "ledger_closing_formatted": fmt_dollars(ledger_closing) if ledger_closing is not None else None,
        "diff_cents": diff_cents,
        "reconciled": reconciled,
    }


def verify_csv(path: pathlib.Path, opening_str: str | None = None, closing_str: str | None = None) -> dict:
    warnings: list[str] = []
    amounts: list[int] = []
    rows = 0

    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        headers = [h.strip() for h in (reader.fieldnames or [])]
        low_map = {h.lower(): h for h in headers}

        has_amount = "amount" in low_map
        has_debit_credit = "debit" in low_map and "credit" in low_map
        if not (has_amount or has_debit_credit):
            raise ValueError(f"Expected 'Amount' or 'Debit'+'Credit' columns, got {headers}")

        for idx, row in enumerate(reader, start=2):
            rows += 1
            if has_amount:
                raw_amt = (row.get(low_map["amount"]) or "").strip()
                if "$" in raw_amt:
                    warnings.append(f"Row {idx}: contains '$' symbol (strip before QBO CSV upload)")
                if raw_amt:
                    amounts.append(to_cents(raw_amt))
            else:
                d_val = (row.get(low_map["debit"]) or "").strip()
                c_val = (row.get(low_map["credit"]) or "").strip()
                if d_val in ("0", "0.00") or c_val in ("0", "0.00"):
                    warnings.append(f"Row {idx}: literal 0 in blank Debit/Credit cell can trigger QBO upload failure")
                d_c = to_cents(d_val) if d_val else 0
                c_c = to_cents(c_val) if c_val else 0
                amounts.append(c_c - abs(d_c))

    net_cents = sum(amounts)
    opening_cents = to_cents(opening_str) if opening_str is not None else None
    closing_cents = to_cents(closing_str) if closing_str is not None else None
    diff_cents = None
    reconciled = None
    if opening_cents is not None and closing_cents is not None:
        diff_cents = (opening_cents + net_cents) - closing_cents
        reconciled = diff_cents == 0

    return {
        "file": str(path),
        "format": "csv",
        "headers": headers,
        "transactions": rows,
        "net_cents": net_cents,
        "net_formatted": fmt_dollars(net_cents),
        "opening_cents": opening_cents,
        "closing_cents": closing_cents,
        "diff_cents": diff_cents,
        "reconciled": reconciled,
        "warnings": warnings[:10],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify Opening +/- Net = Closing ($0.00) and FITID uniqueness before importing into QuickBooks/Xero."
    )
    parser.add_argument("file", type=pathlib.Path, help="Path to .qbo, .ofx, or .csv statement file")
    parser.add_argument("--opening", help="Printed statement opening balance (e.g. 1250.00)")
    parser.add_argument("--closing", help="Printed statement closing balance (required for CSV tie-out)")
    args = parser.parse_args(argv)

    ext = args.file.suffix.lower()
    if ext in (".qbo", ".ofx", ".qfx"):
        res = verify_qbo_ofx(args.file, opening_str=args.opening)
    elif ext == ".csv":
        res = verify_csv(args.file, opening_str=args.opening, closing_str=args.closing)
    else:
        print(f"Unsupported extension: {ext}", file=sys.stderr)
        return 2

    import json
    print(json.dumps(res, indent=2))
    if res.get("duplicate_fitids"):
        return 1
    if res.get("reconciled") is False:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
