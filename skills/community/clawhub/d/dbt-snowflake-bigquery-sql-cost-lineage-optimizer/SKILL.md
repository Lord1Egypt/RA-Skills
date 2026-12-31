---
name: dbt-snowflake-bigquery-sql-cost-lineage-optimizer
description: Zero-dependency offline dbt, Snowflake, and BigQuery SQL cost, partition-pruning, and DAG lineage optimizer using exact Decimal math. Parses dbt ref()/source() lineage into Mermaid graphs, audits models against 6 warehouse FinOps rules (DBT-001 to DBT-006), estimates monthly/annual USD savings, and outputs Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# dbt, Snowflake & BigQuery SQL Cost & Lineage Optimizer

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ Data Engineering and Cloud Warehouse FinOps engine for dbt, Snowflake, and Google BigQuery teams. Uses exact `decimal.Decimal` arithmetic to model per-model monthly/annual query spend, extract `{{ ref() }}` and `{{ source() }}` DAG lineage with Mermaid diagrams, and audit models against 6 deterministic warehouse efficiency rules (`DBT-001` to `DBT-006`) without connecting to production warehouses or reading credentials.

## Capabilities
1. **Exact `Decimal` BigQuery & Snowflake Spend Modeling:** Computes daily, 30-day monthly, and 365-day annualized query costs per model (`$/TB` for BigQuery or `$/credit` for Snowflake) and estimates exact incremental + pruning USD savings.
2. **Automatic dbt DAG Lineage & Mermaid Diagram Export:** Extracts `{{ ref('...') }}` and `{{ source('...', '...') }}` dependencies from model SQL, detects circular DAG cycles, and generates a `flowchart LR` Mermaid lineage graph.
3. **6 Deterministic Warehouse FinOps Rules (`DBT-001` to `DBT-006`):**
   - `DBT-001` (**CRITICAL**, `-25` pts): `SELECT *` on high-scan/high-frequency model or circular `ref()` DAG dependency.
   - `DBT-002` (**HIGH**, `-15` pts): Full-refresh `table` materialization on large model (`>= 100 GB` scan or `>= 1.0` credits/run) that should be `incremental`.
   - `DBT-003` (**HIGH**, `-15` pts): Unpartitioned and unclustered large table (`>= 50 GB` scan).
   - `DBT-004` (**MEDIUM**, `-10` pts): SQL anti-patterns (`CROSS JOIN`, `ORDER BY` in intermediate model, or `LIKE '%...'`).
   - `DBT-005` (**MEDIUM**, `-10` pts): Missing dbt schema tests (`not_null`/`unique`) or documentation on production models.
   - `DBT-006` (**LOW**, `-5` pts): Orphan materialized table with zero downstream consumers incurring wasted compute.
4. **Dual Executive Exports:** Generates `dbt_cost_audit.md` (including Mermaid lineage diagram) and `dbt_cost_audit.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample dbt Warehouse Project JSON
```bash
python3 app.py --init-sample dbt_project_audit.json
```

### Audit Models & Generate FinOps + Lineage Report
```bash
python3 app.py --input dbt_project_audit.json --output-md dbt_cost_audit.md --output-json dbt_cost_audit.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `decimal`, `json`, `pathlib`, `re`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never accesses warehouse credentials, profiles, environment variables, or files outside the explicitly supplied paths.
