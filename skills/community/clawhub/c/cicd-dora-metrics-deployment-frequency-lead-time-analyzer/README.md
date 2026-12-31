# CI/CD DORA Metrics, Deploy Frequency & Lead-Time Analyzer

A **zero-dependency, 100% offline** Python 3.10+ Google DORA Metrics and engineering delivery analyzer using exact `decimal.Decimal` arithmetic.

## Key Features
- **4 Core DORA Metrics + Tier Classification:** Computes Deployment Frequency, Median/p95 Lead Time for Changes, Change Failure Rate (`%`), and MTTR, benchmarking teams into `ELITE`, `HIGH`, `MEDIUM`, or `LOW` tiers.
- **6 Delivery Bottleneck Rules (`DORA-001` to `DORA-006`):** Catches high CFR, slow incident recovery, week-long lead times, low deploy cadence, oversized PR batches, and slow CI pipelines.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter DORA deployment log JSON
python3 app.py --init-sample dora_deploys.json

# 3. Analyze DORA metrics and export reports
python3 app.py --input dora_deploys.json --output-md dora_metrics_report.md --output-json dora_metrics_report.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
