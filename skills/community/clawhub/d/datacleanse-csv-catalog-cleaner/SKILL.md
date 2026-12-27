---
name: datacleanse-csv-catalog-cleaner
description: Local-first CSV & Shopify/e-commerce catalog cleaner — strips whitespace/BOM, removes duplicate rows, flags duplicate SKUs, normalizes currency prices, validates emails, and exports an import-ready CSV.
---

# DataCleanse Pro — Messy CSV & Shopify Catalog Cleaner

Clean broken supplier spreadsheets, Shopify product catalogs, and CRM exports **100% locally** before importing them into production databases or storefronts.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Audit a messy `.csv` file for **duplicate rows, duplicate SKUs/IDs, invalid prices, malformed emails, and missing required fields** (`0–100 Data Quality Score`).
- Automatically scrub whitespace/BOM characters, normalize currency strings (`"$1,299.50"` → `"1299.50"`), deduplicate rows, and export a clean import-ready CSV.

---

## Step 1: Audit & Clean the Local CSV

Always run the bundled zero-dependency Python cleaner first:

```bash
python scripts/clean_csv.py \
  --file ./raw_catalog.csv \
  --out ./clean_catalog.csv \
  --required-cols "sku,title,price"
```

*(Omit `--out` to run a read-only dry-run audit first.)*

---

## Step 2: Present the Data Quality Report

1. **Summary Metrics:** Rows In vs Rows Out, Exact Duplicates Removed, Prices Normalized, Duplicate SKUs, Invalid Prices/Emails, and `data_quality_score (0–100)`.
2. **Quarantined Issues Table:** Exact row numbers and fixes for any `HIGH` severity items (`CSV-002`, `CSV-003`, `CSV-004`).
3. **Import Verification:** Confirm the exported `--out` file is clean and ready for Shopify, Postgres, Airtable, or HubSpot import.
