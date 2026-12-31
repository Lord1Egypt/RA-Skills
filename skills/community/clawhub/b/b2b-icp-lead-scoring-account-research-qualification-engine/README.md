# B2B ICP Lead-Scoring & Account Qualification Engine

A **zero-dependency, 100% offline** Python 3.10+ RevOps qualification engine that scores B2B target accounts (`0-100`) using exact `decimal.Decimal` math across firmographics, technographics, buying-committee personas, and active buying signals.

## Key Features
- **4-Pillar ICP Fit + Intent Scoring (0-100):** Transparent scoring across Firmographics (40 pts), Technographics (20 pts), Buying-Committee Personas (20 pts), and Intent Signals (20 pts).
- **Exact `Decimal` Pipeline Modeling:** Computes qualified and probability-weighted ACV by tier (`Tier 1 AE Fast-Track`, `Tier 2 SDR Outbound`, `Tier 3 Nurture`, `Disqualified`).
- **6 RevOps Hygiene Rules (`ICP-001` to `ICP-006`):** Catches duplicate domains, free webmail contacts, single-threaded Tier 1 deals, stale high-intent accounts, missing firmographics, and sub-threshold ACV.
- **Account Research Briefs & CRM CSV Export:** Generates signal-driven outreach hooks, SLA routing instructions, Markdown/JSON reports, and CRM-ready CSV files.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter ICP batch JSON
python3 app.py --init-sample icp_batch.json

# 3. Score accounts and export reports
python3 app.py --input icp_batch.json --output-md icp_report.md --output-json icp_report.json --output-csv icp_scored_leads.csv
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
