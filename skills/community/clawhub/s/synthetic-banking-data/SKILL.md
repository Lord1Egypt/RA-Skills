---
name: synthetic-banking-data
description: Generate a realistic synthetic retail bank (customers, accounts, transactions) with labelled fraud and money-laundering patterns, calibrated to a real sample, exported as PaySim or AMLworld.
summary: "Generate a realistic synthetic bank with labelled fraud and money-laundering patterns, calibrated to your data and exported in PaySim, AMLworld or AMLSim layouts."
version: "1.2.2"
license: MIT
tags: ["synthetic-data", "banking", "fraud-detection", "machine-learning", "test-data"]
keywords: ["synthetic transactions", "fraud dataset", "banking test data", "card testing", "account takeover", "money mule", "privacy-safe data", "fraud model training", "AML", "money laundering", "PaySim", "AMLworld", "AMLSim", "SDMetrics"]
use_cases:
  - "Build and test a fraud-detection pipeline without touching real customer data"
  - "Create realistic banking test data for QA, demos and vendor onboarding"
  - "Calibrate synthetic transactions to your own sample's spending profile"
  - "Benchmark fraud rules against six labelled fraud patterns"
  - "Share a privacy-safe dataset with fintech partners or researchers"
---

# Synthetic Banking Data

Create privacy-safe banking data for fraud-detection development, QA and demos, analytics prototypes
and vendor or fintech onboarding: no real customer is in it. One script generates customers, accounts
and timestamped transactions with realistic spending patterns (salary, rent and subscriptions on
schedule; category mixes by customer segment; time-of-day; travel abroad; new devices) and injects six
labelled fraud patterns. Optional extras add labelled money-laundering patterns and write the data in the layouts
that existing fraud and AML code reads (PaySim, IBM AMLworld, IBM AMLSim).

Scripts: `scripts/gen_bank.py` (needs `pip install numpy pandas`; `pyarrow` for Parquet output);
`scripts/aml_patterns.py` and `scripts/export_schema.py` (standard library); `scripts/quality_report.py` (numpy and
pandas; uses SDMetrics if installed).

## 1. Clarify the need (briefly)

- Purpose: fraud model training/testing, QA test data, analytics demo, data-sharing pilot.
- Size: customers (1,000 ≈ 230k transactions per 90 days, ~7 s), period (`--days`), start date.
- Fraud share: `--fraud-rate` = share of customers with one fraud case (default 0.02; fraud transactions
  are then ≈ 0.1 % of rows, which is realistic). Raise it for balanced training experiments, and say so.
- Country code for "home" (`--country`, default US); foreign activity is coded `XX`.
- Calibration: if the user has a real or reference sample, use `--calibrate` (below).
- Anti-money-laundering work (transaction monitoring, AML models, graph models): add laundering cases (below).
- Where the data is going: if their code or benchmark expects PaySim, AMLworld or AMLSim files, export to that.

Don't ask about everything; use defaults and state them.

## 2. Generate

```bash
python3 scripts/gen_bank.py --customers 2000 --days 90 --fraud-rate 0.02 --seed 7 --out synthetic_bank
```

Outputs in `--out`: `customers.csv`, `accounts.csv`, `transactions.csv`, `fraud_cases.csv`,
`manifest.json` (counts, fraud by type, seed, timing). Columns are in `references/schema.md`.
The same seed gives the same data.

### Calibrating to real data
```bash
python3 scripts/gen_bank.py --customers 2000 --calibrate real_sample.csv --out calibrated_bank
```
The sample needs an amount (one signed column, or money in / money out columns) and a category column, plus
optional timestamp, customer id, channel and debit/credit indicator. It can be CSV, tab- or semicolon-separated
text (UTF-8 or Windows-1252), Excel, Parquet or JSON Lines; amounts like `$1,234.56`, `1.234,56`, `(12.50)` or
`12.50 DR` and indicators like DR/CR are understood, and common column names (Transaction Amount, Merchant
Category, Betrag, DR/CR, Money Out...) are recognised. Rename other columns to `amount` and `category` first. The script learns only aggregates: category mix, amount distribution per category
(log-normal), hour-of-day, channel mix and transactions per customer per day. No rows or identifiers are
copied. Scheduled rows (salary, rent, subscriptions) stay on schedule. Categories with fewer than 20 rows
in the sample are ignored. Calibration replaces the segment-specific mixes with the sample's overall mix.

### Money-laundering patterns
```bash
python3 scripts/aml_patterns.py synthetic_bank --cases 40 --structuring 0.4 --seed 7
```
Adds the eight patterns used by IBM's AMLSim and AMLworld (fan_out, fan_in, cycle, scatter_gather, gather_scatter,
bipartite, stack, random), moving money through the bank's own checking accounts (the mules a model must find)
with entry and exit at other banks. Intermediaries keep 1-3% and pass the rest on within hours or days; with
`--structuring`, fan-in and fan-out cases start with cash deposits under 10,000. Every row is labelled
(`is_laundering`, `aml_pattern`, `aml_case_id`), each case is in `aml_cases.csv`, and transfers between the bank's
accounts appear on both sides. Patterns are explained in `references/fraud-typologies.md`.

### Export for existing tools
```bash
python3 scripts/export_schema.py synthetic_bank --schema paysim --out paysim/       # Kaggle PaySim layout
python3 scripts/export_schema.py synthetic_bank --schema amlworld --out amlworld/   # IBM AMLworld + patterns.txt
python3 scripts/export_schema.py synthetic_bank --schema amlsim --out amlsim/       # IBM AMLSim output files
```
The AMLworld file runs unchanged through IBM's Multi-GNN `format_kaggle_files.py`, and the AMLSim files use the
column names in AMLSim's own schema. PaySim's `isFraud` is set for fraud and laundering rows alike.

## 3. Check it

- Read `manifest.json` and report counts, fraud transactions by type and generation time.
- If calibrated, score it: `python3 scripts/quality_report.py real_sample.csv synthetic_bank/transactions.csv`.
  It reports SDMetrics' QualityReport score when SDMetrics is installed (the same number SDV users quote),
  otherwise the same column-shape metrics computed directly, per column (amount, category, channel, direction,
  hour; scheduled rows excluded), plus how often synthetic rows exactly repeat real ones against the chance
  level. In testing, calibration lifted the score from 87% to 99% on a sample with a different spending mix.
  If the `synthetic-data-auditor` skill is available, audit with it too. Fix and regenerate if a column scores low.
- Spot-check a few fraud cases from `fraud_cases.csv` against `references/fraud-typologies.md`.

## 4. Deliver

Give the folder, the manifest summary, the schema, and these caveats:
- Synthetic patterns are stylised; models trained only on this data must be validated on real data
  before production use.
- Fraud labels are ground truth by construction. Real labels are noisier and delayed.
- No balances are tracked (transactions are not constrained by available funds).

To extend (new typology, new segment, other country), edit the `TYPOLOGIES`, `SEGMENTS` or `CATS`
tables at the top of the script; they're plain dictionaries.

## Works well with

Other skills by the same author, on Agensi:
- **Test Data De-identifier: Mask PII in CSV, JSON and Excel**: to mask real customer data instead of generating new data.
- **Synthetic Data Auditor/Quality Tester**: to score how close the synthetic data is to the real thing.
- **Bank Statement Analyzer for Small Business Loans and MCA**: to analyse the generated statements as a lender would.
