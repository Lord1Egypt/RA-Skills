# dbt, Snowflake & BigQuery SQL Cost & Lineage Optimizer

A **zero-dependency, 100% offline** Python 3.10+ Data Engineering FinOps engine using exact `decimal.Decimal` math to audit dbt models, Snowflake credits, BigQuery TB scans, and DAG lineage.

## Key Features
- **Exact `Decimal` Cloud Warehouse Costing:** Computes daily, monthly, and annualized BigQuery (`$/TB`) and Snowflake (`$/credit`) spend per model plus incremental + pruning savings.
- **Automatic dbt `ref()` & `source()` DAG Lineage:** Extracts model dependencies, detects circular DAG cycles via DFS, and generates `flowchart LR` Mermaid diagrams.
- **6 Warehouse FinOps Rules (`DBT-001` to `DBT-006`):** Catches high-cost `SELECT *` scans, full-refresh large tables, missing partitions/clusters, SQL anti-patterns, missing dbt tests/docs, and orphan tables.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter dbt project JSON
python3 app.py --init-sample dbt_project_audit.json

# 3. Audit warehouse costs & lineage and export reports
python3 app.py --input dbt_project_audit.json --output-md dbt_cost_audit.md --output-json dbt_cost_audit.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
