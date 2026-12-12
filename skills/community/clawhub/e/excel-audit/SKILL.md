---
name: excel-audit
description: Pure-stdlib Excel (.xlsx) and CSV close-workbook auditing, cross-sheet subledger-to-GL reconciliation, AU-C 240 GL journal entry anomaly & Benford's Law testing, draft JE balance checks, and AU-C 530 Monetary Unit Sampling (MUS) via LocalCPA Core MCP/CLI.
---

# Excel & GL Audit Skill (Pure-Stdlib `.xlsx`, AU-C 240 & AU-C 530)

> **Note:** `LocalCPA` (`localcpa`) is open-source Python software (Apache-2.0, zero third-party core dependencies) — **not** a CPA firm or independent auditor.

Use this skill when auditing Excel (`.xlsx`) or CSV close workbooks, reconciling subledgers to trial balances, running AICPA AU-C 240 Journal Entry Testing (JET) / Benford's Law scans, checking draft journal entries, or sizing/evaluating AU-C 530 Monetary Unit Samples (MUS). Runs on `--profile core` — lightweight, read-only friendly, and free of bookkeeping bloat.

## Non-Negotiable Guardrails

1. **`IRC § 7216` Privacy Boundary:**
   - **Internal finance / self-audit:** LocalCPA parses `.xlsx` and `.csv` locally with pure Python stdlib (`zipfile`, `xml.etree.ElementTree`, `decimal.Decimal`) and zero cloud egress. Use a local LLM (Ollama / `llama.cpp`) if workbooks contain sensitive payroll, PII, or unannounced financials.
   - **Paid tax preparer / CPA firm auditing client files:** Under `Treas. Reg. § 301.7216-1(b)(5)`, sending identifiable client Tax Return Information to any cloud LLM requires standalone written taxpayer consent (`Rev. Proc. 2013-14`). Use local `127.0.0.1` models for zero-consent compliance.
2. **Zero Mental Math:** Never sum spreadsheet columns, compute tie-out variances, run Benford distributions, or calculate MUS intervals in prose. Always call LocalCPA exact-`Decimal` tools.
3. **Draft-Only & Path-Confined by Default:**
   - Core MCP blocks direct ledger writes (`ledger_post`, `ledger_reverse`, etc.) unless `--allow-direct-post` is set; all audit tools in this skill are strictly read-only.
   - `workbook_*` tools reject files `>25 MiB`, zip bombs, and XML `<!DOCTYPE`/`<!ENTITY` payloads, and strictly confine `path` / `right_path` inside `LOCAL_CPA_HOME` (`~/.local-cpa` by default, or pass `--data-dir <folder>` when starting MCP).

---

## Core Audit Tools (`--profile core` or `--profile full`)

### 1. Inspect an `.xlsx` or `.csv` Close Workbook
- **MCP:** `workbook_inspect(path="close_2026.xlsx", preview_rows=10)`
- Returns sheet inventory, row counts, headers, detected numeric columns, exact `Decimal` column sums, and preview rows (reads cached `<v>` formula values, `sharedStrings`, and `inlineStr` safely).

### 2. Query, Filter & Group-By Exact Subtotals
- **MCP:** `workbook_query(path="close_2026.xlsx", sheet="AP_Subledger", filters={"Status": "Open"}, contains={"Vendor": "Apex"}, group_by=["Account"], sum_columns=["Amount"], limit=100)`
- Performs case-insensitive exact/substring filtering and exact `Decimal` grouped subtotals without floating-point drift.

### 3. Reconcile Two Sheets or Two Workbooks (Subledger ↔ GL / Bank ↔ Book)
- **MCP:** `workbook_reconcile(path="close_2026.xlsx", left_sheet="AR_Aging", right_sheet="Trial_Balance", left_key="Account", right_key="Account_Code", left_amount="Balance", right_amount="Ending_Balance", right_path=...)`
  *(Omit `right_path` for two tabs in one `.xlsx`; pass `right_path` to compare across two `.xlsx`/`.csv` files, using `"CSV"` as the sheet name for `.csv` files.)*
- Returns `left_total`, `right_total`, `variance`, `reconciled`, `matched_keys_count`, `left_only`, `right_only`, and `amount_mismatches`. Never explain away a non-zero variance.

### 4. AU-C 240 GL Journal Entry Anomaly & Benford's Law Scan
- **MCP:** `audit_gl_anomalies(csv_text=..., round_dollar_threshold=1000, max_exceptions=200)` (or omit `csv_text` and pass confined `db_path` to scan a LocalCPA SQLite ledger read-only).
- **CLI:** `localcpa audit gl --csv-file gl_export.csv --round-threshold 1000`
- Flags unbalanced entries, weekend entry dates & posting timestamps, round-thousand lines, duplicate postings, invalid dates/parse errors, and per-entry Benford's Law first-digit deviations.

### 5. Verify Draft Journal Entries (`Dr == Cr`)
- **MCP:** `check_je(lines=[{"side": "DR", "account": "Allowance for Credit Losses", "amount": 1250.00}, {"side": "CR", "account": "Accounts Receivable", "amount": 1250.00}])`
- **CLI:** `localcpa calc run check_je --json '{"lines": [{"side": "DR", "account": "Cash", "amount": 500}, {"side": "CR", "account": "Revenue", "amount": 500}]}'`

### 6. AU-C 530 Monetary Unit Sampling (MUS)
- **MCP:** `calc_audit_sample(book_value=1000000, tolerable_misstatement=50000, confidence_level=95, expected_misstatement=0, findings=[{"book_value": 10000, "audit_value": 8500}])`
- **CLI:** `localcpa calc run calc_audit_sample --json '{"book_value": 1000000, "tolerable_misstatement": 50000, "confidence_level": 95}'`
- Computes exact sample size, sampling interval, projected misstatement, and Upper Misstatement Limit (UML), flagging understatements and rejecting non-positive finding book values.

### 7. Recommended Audit Execution Order
1. Run `workbook_inspect` first to confirm exact sheet names, headers, and numeric columns before querying.
2. Reconcile subledgers to trial balance with `workbook_reconcile` and investigate every `left_only`, `right_only`, or `amount_mismatches` row.
3. Run `audit_gl_anomalies` for AU-C 240 fraud/override red flags, `calc_audit_sample` for AU-C 530 substantive testing, and `check_je` on every proposed AJE.

---

## Install & Run LocalCPA

```bash
# Install LocalCPA agent skills via skills.sh:
npx skills add mfzeidan/localcpa

# Or install the Claude Code plugin (70-tool stdio MCP server + skills):
/plugin install localcpa --marketplace mfzeidan/localcpa

# Run lightweight Core MCP server (45 tools, zero bookkeeping bloat):
uvx localcpa mcp --profile core --data-dir ~/AuditWorkpapers
# Or run all 70 tools:
uvx localcpa mcp --profile full
```
