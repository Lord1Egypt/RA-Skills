---
name: cicd-dora-metrics-deployment-frequency-lead-time-analyzer
description: Zero-dependency offline CI/CD DORA Metrics analyzer using exact Decimal math. Computes Deployment Frequency, Lead Time for Changes, Change Failure Rate (CFR), and Mean Time to Recovery (MTTR), benchmarks teams into Elite/High/Medium/Low tiers, and audits 6 delivery bottlenecks (DORA-001 to DORA-006) with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# CI/CD DORA Metrics, Deploy Frequency & Lead-Time Analyzer

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ Engineering Productivity and DORA Metrics engine using exact `decimal.Decimal` arithmetic. Evaluates deployment logs to compute the 4 core Google DORA metrics (Deployment Frequency, Lead Time for Changes, Change Failure Rate, and MTTR), assigns Elite/High/Medium/Low performance tiers, and audits 6 software delivery bottlenecks (`DORA-001` to `DORA-006`).

## Capabilities
1. **Exact `Decimal` 4 DORA Metrics & Tier Benchmarking:** Computes deploys/day, deploys/week, median & p95 lead time (hours), Change Failure Rate (`%`), and MTTR (hours) with automatic `ELITE`, `HIGH`, `MEDIUM`, or `LOW` classification.
2. **6 Deterministic Delivery Governance Rules (`DORA-001` to `DORA-006`):**
   - `DORA-001` (**CRITICAL**, `-25` pts): High Change Failure Rate (`CFR > 15.00%`).
   - `DORA-002` (**HIGH**, `-15` pts): Slow Mean Time to Recovery (`MTTR > 24.00h`).
   - `DORA-003` (**HIGH**, `-15` pts): Bottlenecked Lead Time for Changes (`median > 168.00h` / 1 week).
   - `DORA-004` (**MEDIUM**, `-10` pts): Low Deployment Frequency (`< 1.00` deploy/week).
   - `DORA-005` (**MEDIUM**, `-10` pts): Oversized PR Batch Size (`avg > 500` lines changed per deploy).
   - `DORA-006` (**LOW**, `-5` pts): Slow CI Pipeline (`avg > 20` min) or missing automated rollback coverage (`< 50%`).
3. **Executive Reports:** Exports `dora_metrics_report.md` and `dora_metrics_report.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample DORA Deployment Log JSON
```bash
python3 app.py --init-sample dora_deploys.json
```

### Analyze DORA Metrics & Export Reports
```bash
python3 app.py --input dora_deploys.json --output-md dora_metrics_report.md --output-json dora_metrics_report.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `decimal`, `json`, `math`, `pathlib`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never accesses GitHub tokens, CI secrets, environment variables, or files outside the explicitly supplied paths.
