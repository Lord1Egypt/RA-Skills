---
name: stripe-subscription-proration-dunning-recovery-simulator
description: Zero-dependency offline Stripe subscription proration, involuntary-churn dunning recovery, and SaaS billing resilience simulator using exact Decimal math. Calculates mid-cycle upgrade/downgrade prorations, net Stripe fees, and ARR recovery upside, and audits billing configs against 6 rules (BILL-001 to BILL-006) with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Stripe Subscription, Proration & Dunning-Recovery Simulator

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ SaaS billing architecture and revenue-recovery simulator powered by exact `decimal.Decimal` arithmetic. Models exact mid-cycle subscription prorations (upgrades and downgrades), Stripe processing fees, involuntary churn recovery lift, and audits billing configurations against 6 deterministic reliability rules (`BILL-001` to `BILL-006`) without touching live Stripe API keys or customer payment data.

## Capabilities
1. **Exact `Decimal` Mid-Cycle Proration Engine:** Computes unused credit on the previous plan, prorated charge on the new plan, net immediate invoice or credit balance, Stripe processing fee, and net cash settled.
2. **Involuntary Churn & Dunning Recovery Simulator:** Models monthly failed-payment MRR, current recovery rate vs. optimized best-practice recovery (`Smart Retries` + `Card Account Updater` + `Pre-Expiry Reminders`), and annualized ARR recovery upside.
3. **6 Deterministic SaaS Billing Rules (`BILL-001` to `BILL-006`):**
   - `BILL-001` (**CRITICAL**, `-25` pts): Missing webhook idempotency guard (`invoice.paid` / `customer.subscription.updated` duplicate-event risk).
   - `BILL-002` (**HIGH**, `-15` pts): Smart Retries disabled, `< 3` retry attempts, or `< 7`-day dunning window.
   - `BILL-003` (**HIGH**, `-15` pts): High payment failure rate (`> 5%`) without Card Account Updater enabled.
   - `BILL-004` (**MEDIUM**, `-10` pts): Pre-expiry card reminder emails disabled.
   - `BILL-005` (**MEDIUM**, `-10` pts): Insufficient grace period (`< 3` days) locking out customers on soft declines.
   - `BILL-006` (**LOW**, `-5` pts): Mid-cycle upgrade configured with `proration_behavior: "none"` (unbilled upgrade leakage).
4. **Executive Reports:** Exports `stripe_billing_audit.md` and `stripe_billing_audit.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample Billing & Dunning Config JSON
```bash
python3 app.py --init-sample stripe_billing.json
```

### Simulate Prorations & Audit Dunning Recovery
```bash
python3 app.py --input stripe_billing.json --output-md stripe_billing_audit.md --output-json stripe_billing_audit.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `decimal`, `json`, `pathlib`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never accesses Stripe secret keys, environment variables, or files outside the explicitly supplied paths.
