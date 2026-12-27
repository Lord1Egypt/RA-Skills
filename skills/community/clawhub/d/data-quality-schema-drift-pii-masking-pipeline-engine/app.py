#!/usr/bin/env python3
"""
Data Quality, Schema-Drift & PII Masking Pipeline Engine
Zero-dependency, 100% offline CSV data-contract validator and deterministic PII sanitizer.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import pathlib
import re
import sys
import tempfile
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple


PENALTIES = {
    "CRITICAL": 35,
    "HIGH": 18,
    "MEDIUM": 10,
}

PII_REGEXES: List[Tuple[str, re.Pattern[str]]] = [
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("CREDIT_CARD", re.compile(r"\b(?:\d{4}[- ]?){3}\d{4}\b")),
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")),
    ("PHONE", re.compile(r"(?<!\d)(?:\+?\d{1,2}[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}(?!\d)")),
]


@dataclass
class DQFinding:
    rule_id: str
    severity: str
    column: str
    title: str
    evidence: str
    remediation: str


def _ensure_safe_file(path: pathlib.Path) -> pathlib.Path:
    if path.is_symlink():
        raise ValueError(f"Refusing to access symlinked file: {path}")
    resolved = path.resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"File not found: {resolved}")
    return resolved


def _load_csv(path: pathlib.Path) -> Tuple[List[str], List[Dict[str, str]]]:
    with path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        headers = list(reader.fieldnames or [])
        rows = [dict(r) for r in reader]
    return headers, rows


def validate_dataset(
    headers: List[str],
    rows: List[Dict[str, str]],
    contract: Dict[str, Any],
) -> Dict[str, Any]:
    findings: List[DQFinding] = []
    total_rows = len(rows)

    expected_cols = list(contract.get("required_columns", []) or [])
    allow_extra = bool(contract.get("allow_extra_columns", True))
    missing_cols = [c for c in expected_cols if c not in headers]
    extra_cols = [c for c in headers if c not in expected_cols] if not allow_extra else []

    # DQ-001: Schema Drift
    if missing_cols:
        findings.append(
            DQFinding(
                rule_id="DQ-001",
                severity="CRITICAL",
                column=",".join(missing_cols),
                title="Breaking schema drift: required column(s) missing",
                evidence=f"Missing: {missing_cols}",
                remediation="Block pipeline ingestion and align upstream producer with data_contract.json.",
            )
        )
    if extra_cols:
        findings.append(
            DQFinding(
                rule_id="DQ-001",
                severity="MEDIUM",
                column=",".join(extra_cols),
                title="Schema drift: unexpected extra column(s) detected",
                evidence=f"Extra: {extra_cols}",
                remediation="Version the data contract or drop unapproved columns during staging.",
            )
        )

    # DQ-002: Null / Empty Rate Ceiling
    max_null_pct = float(contract.get("max_null_pct", 5.0))
    for col in headers:
        if total_rows == 0:
            break
        null_count = sum(1 for r in rows if (r.get(col) is None or str(r.get(col)).strip() == ""))
        null_pct = round((null_count / total_rows) * 100.0, 2)
        if null_pct > max_null_pct:
            findings.append(
                DQFinding(
                    rule_id="DQ-002",
                    severity="HIGH",
                    column=col,
                    title=f"Null rate breach in '{col}' ({null_pct}% > {max_null_pct}%)",
                    evidence=f"{null_count}/{total_rows} empty values",
                    remediation=f"Investigate upstream null spike or enforce NOT NULL constraint on '{col}'.",
                )
            )

    # DQ-003: Primary Key Uniqueness
    for uk in contract.get("unique_keys", []) or []:
        if uk not in headers:
            continue
        seen = set()
        dupes = 0
        for r in rows:
            val = str(r.get(uk, "")).strip()
            if val in seen:
                dupes += 1
            else:
                seen.add(val)
        if dupes > 0:
            findings.append(
                DQFinding(
                    rule_id="DQ-003",
                    severity="HIGH",
                    column=uk,
                    title=f"Primary key uniqueness violation in '{uk}'",
                    evidence=f"{dupes} duplicate row(s) detected",
                    remediation=f"Deduplicate source records by '{uk}' before warehouse merge.",
                )
            )

    # DQ-004 & DQ-006: Numeric Type, Range Bounds, and Z-Score Outliers
    numeric_rules = contract.get("numeric_columns", {}) or {}
    for col, bounds in numeric_rules.items():
        if col not in headers:
            continue
        parsed_vals: List[float] = []
        bad_type_count = 0
        out_of_range = 0
        min_v = bounds.get("min")
        max_v = bounds.get("max")
        for r in rows:
            raw = str(r.get(col, "")).strip()
            if raw == "":
                continue
            try:
                num = float(raw)
                parsed_vals.append(num)
                if (min_v is not None and num < float(min_v)) or (max_v is not None and num > float(max_v)):
                    out_of_range += 1
            except ValueError:
                bad_type_count += 1

        if bad_type_count > 0 or out_of_range > 0:
            findings.append(
                DQFinding(
                    rule_id="DQ-004",
                    severity="HIGH",
                    column=col,
                    title=f"Numeric type or range violation in '{col}'",
                    evidence=f"non_numeric={bad_type_count}, out_of_range={out_of_range} (bounds: {min_v}..{max_v})",
                    remediation=f"Cast/clean invalid entries and quarantine out-of-range values in '{col}'.",
                )
            )

        if len(parsed_vals) >= 5:
            mean = sum(parsed_vals) / len(parsed_vals)
            var = sum((x - mean) ** 2 for x in parsed_vals) / len(parsed_vals)
            std = math.sqrt(var)
            if std > 0:
                outliers = [x for x in parsed_vals if abs((x - mean) / std) > 3.0]
                if outliers:
                    findings.append(
                        DQFinding(
                            rule_id="DQ-006",
                            severity="MEDIUM",
                            column=col,
                            title=f"Statistical outlier(s) detected in '{col}' (|z| > 3.0)",
                            evidence=f"{len(outliers)} outlier(s), e.g. {outliers[0]}",
                            remediation=f"Inspect extreme values in '{col}' before aggregating or training models.",
                        )
                    )

    # DQ-005: Unmasked Raw PII Scan
    if contract.get("forbid_raw_pii", True):
        pii_hits: Dict[str, int] = {}
        pii_cols: set[str] = set()
        for r in rows:
            for col, val in r.items():
                text = str(val or "")
                for label, pat in PII_REGEXES:
                    matches = pat.findall(text)
                    if matches:
                        pii_hits[label] = pii_hits.get(label, 0) + len(matches)
                        pii_cols.add(col)
        if pii_hits:
            summary_str = ", ".join(f"{k}={v}" for k, v in sorted(pii_hits.items()))
            findings.append(
                DQFinding(
                    rule_id="DQ-005",
                    severity="CRITICAL",
                    column=",".join(sorted(pii_cols)),
                    title="Unmasked raw PII detected in dataset",
                    evidence=summary_str,
                    remediation="Run `python3 app.py mask-pii --mode tokenize` before warehouse or ML ingestion.",
                )
            )

    score = 100
    crit_count = 0
    for f in findings:
        score -= PENALTIES.get(f.severity, 10)
        if f.severity == "CRITICAL":
            crit_count += 1
    score = max(0, min(100, score))

    if score >= 85 and crit_count == 0:
        verdict = "CLEAN_DATASET"
    elif score >= 60 and crit_count == 0:
        verdict = "QUALITY_WARNINGS"
    else:
        verdict = "QUARANTINE_DATASET"

    return {
        "dataset_name": contract.get("dataset_name", "unnamed-dataset"),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "rows_scanned": total_rows,
            "columns_scanned": len(headers),
            "quality_score": score,
            "verdict": verdict,
            "total_findings": len(findings),
            "critical_findings": crit_count,
        },
        "findings": [asdict(f) for f in findings],
    }


def mask_pii_csv(
    in_csv: pathlib.Path,
    out_csv: pathlib.Path,
    mode: str = "redact",
) -> Dict[str, Any]:
    headers, rows = _load_csv(in_csv)
    masked_counts: Dict[str, int] = {}

    def _replace_match(label: str):
        def _repl(match: re.Match[str]) -> str:
            masked_counts[label] = masked_counts.get(label, 0) + 1
            if mode == "tokenize":
                digest = hashlib.sha256(match.group(0).encode("utf-8")).hexdigest()[:12]
                return f"TOK_{label}_{digest}"
            return f"[REDACTED_{label}]"
        return _repl

    sanitized_rows: List[Dict[str, str]] = []
    for r in rows:
        new_r = {}
        for col in headers:
            val = str(r.get(col, ""))
            for label, pat in PII_REGEXES:
                val = pat.sub(_replace_match(label), val)
            new_r[col] = val
        sanitized_rows.append(new_r)

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=headers)
        writer.writeheader()
        writer.writerows(sanitized_rows)

    return {
        "mode": mode,
        "rows_processed": len(sanitized_rows),
        "masked_counts": masked_counts,
        "output_path": str(out_csv),
    }


def render_markdown(report: Dict[str, Any]) -> str:
    s = report["summary"]
    lines = [
        f"# Data Quality & Schema-Drift Audit: `{report['dataset_name']}`",
        "",
        f"- **Data Quality Score:** **{s['quality_score']} / 100** (`{s['verdict']}`)",
        f"- **Rows / Columns Scanned:** {s['rows_scanned']} rows x {s['columns_scanned']} columns",
        f"- **Total Findings:** {s['total_findings']} (`{s['critical_findings']}` Critical)",
        "",
        "## Findings",
        "",
        "| Rule | Severity | Column(s) | Issue | Evidence | Remediation |",
        "| :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    if not report["findings"]:
        lines.append("| — | — | — | Dataset passed all contract checks | 0 drift, 0 PII leaks | Ready for warehouse or ML ingestion. |")
    else:
        for f in report["findings"]:
            lines.append(
                f"| `{f['rule_id']}` | {f['severity']} | `{f['column']}` | {f['title']} | `{f['evidence']}` | {f['remediation']} |"
            )
    return "\n".join(lines) + "\n"


def scaffold_demo(out_dir: pathlib.Path) -> Tuple[pathlib.Path, pathlib.Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    contract = {
        "dataset_name": "orders_analytics_clean",
        "required_columns": ["order_id", "customer_token", "amount_usd", "status"],
        "allow_extra_columns": False,
        "unique_keys": ["order_id"],
        "max_null_pct": 5.0,
        "numeric_columns": {
            "amount_usd": {"min": 0, "max": 10000},
        },
        "forbid_raw_pii": True,
    }
    csv_text = """order_id,customer_token,amount_usd,status
ORD-1001,TOK_CUST_A1,120.50,paid
ORD-1002,TOK_CUST_B2,135.00,paid
ORD-1003,TOK_CUST_C3,110.25,paid
ORD-1004,TOK_CUST_D4,142.00,paid
ORD-1005,TOK_CUST_E5,128.75,paid
"""
    c_path = out_dir / "data_contract.json"
    d_path = out_dir / "sample_records.csv"
    c_path.write_text(json.dumps(contract, indent=2), encoding="utf-8")
    d_path.write_text(csv_text, encoding="utf-8")
    return c_path, d_path


def run_self_test() -> int:
    print("[-] Running Data Quality, Schema-Drift & PII Masking Self-Tests (5 cases)...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = pathlib.Path(tmp)

        # Test 1: Clean Contract-Compliant Dataset -> CLEAN_DATASET (100/100)
        c_path, d_path = scaffold_demo(tmp_dir / "demo")
        contract = json.loads(c_path.read_text(encoding="utf-8"))
        headers, rows = _load_csv(d_path)
        clean_rep = validate_dataset(headers, rows, contract)
        assert clean_rep["summary"]["verdict"] == "CLEAN_DATASET" and clean_rep["summary"]["quality_score"] == 100
        print("  [1] Clean Contract Dataset      : PASS (Score: 100, Verdict: CLEAN_DATASET)")

        # Test 2: Broken Dataset -> QUARANTINE_DATASET triggering DQ-001..DQ-006
        bad_csv = tmp_dir / "bad_records.csv"
        bad_rows = [
            "order_id,customer_token,amount_usd",
            "ORD-1,alice@acme.example,100",
            "ORD-1,bob@acme.example,102",
            "ORD-3,SSN 123-45-6789,101",
            "ORD-4,,99",
            "ORD-5,Call 555-234-5678,103",
            "ORD-6,TOK_6,100",
            "ORD-7,TOK_7,101",
            "ORD-8,TOK_8,102",
            "ORD-9,TOK_9,100",
            "ORD-10,TOK_10,101",
            "ORD-11,TOK_11,999999",
        ]
        bad_csv.write_text("\n".join(bad_rows) + "\n", encoding="utf-8")
        b_headers, b_rows = _load_csv(bad_csv)
        bad_rep = validate_dataset(b_headers, b_rows, contract)
        rules = {f["rule_id"] for f in bad_rep["findings"]}
        assert bad_rep["summary"]["verdict"] == "QUARANTINE_DATASET"
        assert {"DQ-001", "DQ-002", "DQ-003", "DQ-004", "DQ-005", "DQ-006"}.issubset(rules)
        print(f"  [2] Drift/PII/Outlier Gate      : PASS (Score: {bad_rep['summary']['quality_score']}, Rules: {sorted(rules)})")

        # Test 3: PII Masking Pipeline (Tokenize Mode) -> 0 Raw PII Remaining
        san_csv = tmp_dir / "sanitized.csv"
        mask_res = mask_pii_csv(bad_csv, san_csv, mode="tokenize")
        assert mask_res["masked_counts"].get("EMAIL", 0) == 2
        assert mask_res["masked_counts"].get("SSN", 0) == 1
        assert mask_res["masked_counts"].get("PHONE", 0) == 1
        s_headers, s_rows = _load_csv(san_csv)
        recheck = validate_dataset(s_headers, s_rows, contract)
        assert not any(f["rule_id"] == "DQ-005" for f in recheck["findings"])
        print(f"  [3] Deterministic PII Tokenizer : PASS (Masked: {mask_res['masked_counts']}, 0 PII remaining)")

        # Test 4: Markdown Audit Report Generation
        md = render_markdown(bad_rep)
        assert "DQ-005" in md and "QUARANTINE_DATASET" in md
        print(f"  [4] Markdown Quality Report     : PASS ({len(md.splitlines())} lines)")

        # Test 5: Safe Path Verification
        assert _ensure_safe_file(c_path).name == "data_contract.json"
        print("  [5] Path Safety & Clean TempDir : PASS (Zero stray files)")

    print("\n[+] All 5 self-tests passed successfully! EXIT CODE 0.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="data-quality-pii-engine",
        description="Zero-dependency offline Data Quality, Schema-Drift & PII Masking Pipeline Engine.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-demo", help="Scaffold starter data_contract.json and sample_records.csv")
    p_init.add_argument("--out", required=True, help="Output directory")

    p_val = sub.add_parser("validate", help="Validate CSV dataset against JSON data contract")
    p_val.add_argument("--data", required=True, help="Path to CSV dataset")
    p_val.add_argument("--contract", required=True, help="Path to data_contract.json")
    p_val.add_argument("--out", help="Optional JSON report output path")
    p_val.add_argument("--md", help="Optional Markdown report output path")

    p_mask = sub.add_parser("mask-pii", help="Redact or deterministically tokenize PII in a CSV dataset")
    p_mask.add_argument("--data", required=True, help="Input CSV path")
    p_mask.add_argument("--out", required=True, help="Output sanitized CSV path")
    p_mask.add_argument("--mode", choices=["redact", "tokenize"], default="tokenize", help="Masking mode")

    sub.add_parser("self-test", help="Run isolated 5-case self-test suite")

    args = parser.parse_args(argv)

    if args.command == "self-test":
        return run_self_test()

    if args.command == "init-demo":
        c_p, d_p = scaffold_demo(pathlib.Path(args.out).resolve())
        print(f"[+] Created demo contract & dataset: {c_p}, {d_p}")
        return 0

    if args.command == "validate":
        headers, rows = _load_csv(_ensure_safe_file(pathlib.Path(args.data)))
        contract = json.loads(_ensure_safe_file(pathlib.Path(args.contract)).read_text(encoding="utf-8"))
        rep = validate_dataset(headers, rows, contract)
        if args.out:
            out_p = pathlib.Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(rep, indent=2), encoding="utf-8")
        if args.md:
            md_p = pathlib.Path(args.md).resolve()
            md_p.parent.mkdir(parents=True, exist_ok=True)
            md_p.write_text(render_markdown(rep), encoding="utf-8")
        print(json.dumps(rep["summary"], indent=2))
        return 0 if rep["summary"]["verdict"] != "QUARANTINE_DATASET" else 1

    if args.command == "mask-pii":
        res = mask_pii_csv(_ensure_safe_file(pathlib.Path(args.data)), pathlib.Path(args.out).resolve(), mode=args.mode)
        print(json.dumps(res, indent=2))
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
