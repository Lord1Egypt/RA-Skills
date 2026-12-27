# Data Quality, Schema-Drift & PII Masking Pipeline Engine

A zero-dependency, 100% offline CSV data-contract validator and deterministic PII sanitization pipeline. Catch breaking schema drift, null-rate spikes, duplicate primary keys, numeric range violations, statistical outliers, and unmasked raw PII—then redact or SHA-256 tokenize PII locally before warehouse or ML ingestion.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a starter data contract and sample CSV
python3 app.py init-demo --out ./dq_workspace

# 3. Validate dataset against contract
python3 app.py validate --data ./dq_workspace/sample_records.csv --contract ./dq_workspace/data_contract.json --md ./dq_workspace/dq_report.md

# 4. Tokenize raw PII before ML/analytics ingestion
python3 app.py mask-pii --data ./raw.csv --out ./sanitized.csv --mode tokenize
```
