---
name: customer-churn-riREDACTED-SECRET
description: Zero-dependency offline SaaS customer churn-risk scorer, NPS verbatim sentiment analyzer, ARR-at-risk calculator, and win-back playbook engine using exact Decimal math. Audits customer portfolios against 6 Customer Success rules (CS-001 to CS-006) catching imminent renewal risk, usage collapse, sponsor departure, P1 escalations, and failed payments with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Customer Churn-Risk, NPS Sentiment & Win-Back Playbook

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ Customer Success (CS) and Retention Operations engine. Computes exact `decimal.Decimal` portfolio NPS, ARR-at-risk, per-account churn-risk scores (`0-100`), deterministic NPS comment root-cause tags, and tailored executive save / win-back playbooks without exposing sensitive customer revenue or support data to external APIs.

## Capabilities
1. **Exact `Decimal` Portfolio NPS & ARR-at-Risk Modeling:** Calculates Promoter/Passive/Detractor splits, Net Promoter Score (`-100` to `+100`), Total MRR/ARR, Critical Red ARR-at-Risk, Elevated Amber ARR, and Expansion-Ready ARR.
2. **Per-Account Churn-Risk Scoring (0-100):** Combines 30-day usage delta, seat utilization, NPS detractor status, open P1 support tickets, executive sponsor departure, failed payments, and renewal proximity.
3. **Deterministic NPS Sentiment & Root-Cause Tagging:** Automatically classifies verbatim comments into `pricing_value`, `support_sla`, `product_bugs`, `missing_features`, `onboarding_adoption`, or `competitor_switch`.
4. **6 Retention Governance Rules (`CS-001` to `CS-006`):**
   - `CS-001` (**CRITICAL**, `-25` pts): Imminent renewal (`<= 45` days) on a `CRITICAL` churn-risk account.
   - `CS-002` (**HIGH**, `-15` pts): Severe usage collapse (`<= -30%` 30d drop) or low seat utilization (`< 40%`).
   - `CS-003` (**HIGH**, `-15` pts): Executive sponsor departed without re-threading.
   - `CS-004` (**MEDIUM**, `-10` pts): Active P1 support escalation (`>= 2` open P1 tickets).
   - `CS-005` (**MEDIUM**, `-10` pts): Involuntary churn risk (`>= 1` failed payment).
   - `CS-006` (**LOW**, `-5` pts): Overdue QBR (`> 90` days on accounts `>= $1,000` MRR).
5. **Actionable Win-Back & Expansion Playbooks:** Outputs ready-to-run save plans for Red/Amber accounts and upsell motions for Healthy Promoters in `churn_report.md` and `churn_report.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample Customer Portfolio JSON
```bash
python3 app.py --init-sample customers.json
```

### Analyze Churn Risk & Generate Win-Back Playbooks
```bash
python3 app.py --input customers.json --output-md churn_report.md --output-json churn_report.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `decimal`, `json`, `pathlib`, `re`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never inspects environment variables, system credentials, or files outside the explicitly supplied paths.
