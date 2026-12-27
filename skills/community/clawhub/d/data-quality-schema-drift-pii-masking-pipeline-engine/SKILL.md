---
name: data-quality-schema-drift-pii-masking-pipeline-engine
description: Zero-dependency offline data quality, schema-drift validator, and deterministic PII masking pipeline for CSV datasets and ML/analytics ingestion. Validates datasets against JSON data contracts across 6 deterministic rules (DQ-001 to DQ-006) catching schema drift, null-rate spikes, duplicate keys, numeric range errors, unmasked PII, and statistical outliers, and sanitizes datasets with redaction or SHA-256 tokenization.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Data Quality, Schema-Drift & PII Masking Pipeline Engine

A production-grade, 100% offline, zero-dependency data contract validator and PII sanitization CLI for data engineers, analytics teams, and ML engineers. Catches breaking schema drift, null spikes, duplicate primary keys, range anomalies, statistical outliers, and raw PII leaks locally before datasets enter warehouses or LLM fine-tuning pipelines.

## When to Use This Skill

- Before loading third-party or partner CSV exports into Postgres, Snowflake, BigQuery, or DuckDB.
- Before feeding customer support logs or CRM datasets into RAG indexes or ML training pipelines (PII redaction / deterministic SHA-256 tokenization).
- As a deterministic CI/CD data-contract quality gate with zero external SaaS or cloud dependencies.

## Data Quality & Contract Rule Matrix (DQ-001 to DQ-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `DQ-001` | Schema Drift Guard | Critical | Missing required columns or unexpected extra columns vs `data_contract.json`. |
| `DQ-002` | Null / Empty Rate Ceiling | High | Column empty/null percentage exceeds the contract's `max_null_pct`. |
| `DQ-003` | Primary Key Uniqueness | High | Duplicate keys detected in columns listed under `unique_keys`. |
| `DQ-004` | Numeric Type & Range Bounds | High | Non-numeric values or numbers outside `[min, max]` bounds for numeric columns. |
| `DQ-005` | Unmasked Raw PII Scanner | Critical | Detects raw emails, phone numbers, SSNs, or credit card numbers in analytics/ML datasets. |
| `DQ-006` | Statistical Outlier Detector | Medium | Flags numeric values exceeding `3.0` standard deviations (`|z| > 3.0`) on datasets with `>= 5` rows. |

## CLI Usage

### 1. Scaffold a Demo Data Contract & Sample Dataset
```bash
python3 app.py init-demo --out ./dq_workspace
```

### 2. Validate Dataset Against Data Contract (0-100 Score)
```bash
python3 app.py validate \
  --data ./dq_workspace/sample_records.csv \
  --contract ./dq_workspace/data_contract.json \
  --out ./dq_workspace/dq_report.json \
  --md ./dq_workspace/dq_report.md
```

### 3. Sanitize / Mask PII Before ML or Analytics Ingestion
```bash
python3 app.py mask-pii \
  --data ./dq_workspace/raw_customers.csv \
  --out ./dq_workspace/sanitized_customers.csv \
  --mode tokenize
```

### 4. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Local Sanitization:** Sensitive customer CSVs never leave your machine—zero network calls, zero third-party APIs, and zero telemetry.
- **Symlink & Path Safety:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
