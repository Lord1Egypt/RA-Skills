---
name: client-onboarding-milestone-retainer-scope-creep-guard
description: Zero-dependency offline agency client-onboarding, milestone-tracking, and retainer scope-creep guard using exact Decimal math. Tracks retainer burn, effective hourly rate, gross margin, and unbilled out-of-scope leakage, audits engagements against 6 delivery rules (ONB-001 to ONB-006), and auto-drafts client-ready Change Orders with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Client Onboarding, Milestone & Retainer Scope-Creep Guard

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ agency delivery and retainer profitability governor. Uses exact `decimal.Decimal` arithmetic to audit client onboarding readiness, milestone sign-offs, retainer hour utilization, and out-of-scope leakage — automatically drafting client-ready Change Orders (COs) without exposing client contracts or time logs to external APIs.

## Capabilities
1. **Exact `Decimal` Retainer Burn & Profitability Math:** Calculates in-scope hours, unapproved out-of-scope hours, utilization percentage, unbilled scope-creep leakage (`$`), effective hourly realization rate, delivery cost, and actual gross margin (`%`).
2. **Onboarding & Milestone Readiness Tracker:** Computes onboarding checklist completion (`%`), flags overdue milestones, and enforces formal client sign-off gates.
3. **6 Deterministic Delivery Governance Rules (`ONB-001` to `ONB-006`):**
   - `ONB-001` (**CRITICAL**, `-25` pts): Delivery started without a signed SOW or cleared kickoff deposit.
   - `ONB-002` (**HIGH**, `-15` pts): Unapproved out-of-scope hours logged (active scope-creep revenue leakage).
   - `ONB-003` (**HIGH**, `-15` pts): Retainer hour overburn (`> 100%` utilization without approved change order).
   - `ONB-004` (**MEDIUM**, `-10` pts): Overdue milestone or completed milestone missing client sign-off.
   - `ONB-005` (**MEDIUM**, `-10` pts): Incomplete client onboarding prerequisites (`< 80%` complete).
   - `ONB-006` (**LOW**, `-5` pts): Margin compression (`< 45%` actual gross margin).
4. **Auto-Drafted Client Change Order (CO):** Produces a structured, ready-to-send Change Order summary whenever unapproved out-of-scope work is detected, exported in `retainer_guard_report.md` and `retainer_guard_report.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample Client Retainer JSON
```bash
python3 app.py --init-sample retainer_engagement.json
```

### Audit Retainer & Generate Scope-Creep + Change-Order Report
```bash
python3 app.py --input retainer_engagement.json --output-md retainer_guard_report.md --output-json retainer_guard_report.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `datetime`, `decimal`, `json`, `pathlib`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never inspects environment variables, system credentials, or files outside the explicitly supplied paths.
