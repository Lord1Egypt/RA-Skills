---
name: agency-proposal-sow-pricing-tier-margin-calculator
description: Zero-dependency offline agency and consulting deal-desk margin calculator, scope-creep risk auditor, 3-tier pricing table generator, and Statement of Work (SOW) builder using exact Decimal math. Audits deals against 5 profitability rules (AGY-001 to AGY-005) catching thin gross margins, missing upfront deposits, missing contingency buffers, unlimited revisions, and broken milestone schedules, and outputs client-ready SOW.md and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Agency Proposal, SOW, Pricing-Tier & Margin Calculator

A production-grade, 100% offline, zero-dependency deal-desk and profitability engine for software agencies, AI automation studios, consultancies, and senior freelancers. Uses exact `decimal.Decimal` arithmetic to compute delivery costs, gross margins, blended hourly rates, and Good/Better/Best 3-tier pricing options, audits deals against 5 margin-protection rules (`AGY-001` to `AGY-005`), and generates a client-ready `SOW.md` locally.

## When to Use This Skill

- Before sending a client proposal or fixed-bid software/AI project quote to protect your gross margin (`>= 45%–60%`).
- To generate Good / Better / Best 3-tier pricing options that anchor value and increase average deal size.
- To produce a crisp, scope-creep-proof Statement of Work (`SOW.md`) with explicit revision caps, exclusions, and 100%-reconciled payment milestones.

## Agency Deal-Desk Profitability Matrix (AGY-001 to AGY-005)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `AGY-001` | Unprofitable Gross Margin (`< 45%`) | Critical | Quoted project price yields `< 45%` gross margin after labor, software, and contingency costs. |
| `AGY-002` | Missing Upfront Deposit (`< 30%`) | High | First payment milestone is `< 30%` of total fee (cashflow and non-payment risk). |
| `AGY-003` | Missing Buffer or Unlimited Revisions | High | `contingency_buffer_pct < 15%` or `max_revision_rounds` missing / `> 3`. |
| `AGY-004` | Missing Out-of-Scope Exclusions | Medium | Fewer than `2` explicit out-of-scope exclusions documented (scope-creep risk). |
| `AGY-005` | Unreconciled Milestone Schedule | Medium | Payment milestone percentages do not sum to exactly `100%`. |

## CLI Usage

### 1. Scaffold a Healthy Agency Deal Brief
```bash
python3 app.py init-deal --out ./deal_desk/deal.json
```

### 2. Audit Deal Margin, Risk Rules & 3-Tier Pricing
```bash
python3 app.py analyze-deal --deal ./deal_desk/deal.json --out ./deal_desk/margin_report.json
```

### 3. Generate Client-Ready Statement of Work (`SOW.md`)
```bash
python3 app.py generate-sow --deal ./deal_desk/deal.json --out ./deal_desk/SOW.md
```

### 4. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Confidential Client Pricing:** Internal labor rates, margins, and client proposals never leave your local machine—zero network calls, zero CRM API keys, and zero telemetry.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
