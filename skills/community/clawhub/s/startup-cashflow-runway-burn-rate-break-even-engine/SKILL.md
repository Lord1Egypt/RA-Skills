---
name: startup-cashflow-runway-burn-rate-break-even-engine
description: Zero-dependency offline startup CFO cashflow runway, burn-rate, Burn Multiple, Default-Alive vs Default-Dead, and 12-month scenario forecasting engine using exact Decimal math. Audits treasury health against 5 CFO rules (CFO-001 to CFO-005) catching critical runway, Default-Dead trajectories, inefficient burn multiples, low gross margins, and customer concentration risk, exporting board-ready Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Startup Cashflow Runway, Burn-Rate & Break-Even Engine

A production-grade, 100% offline, zero-dependency CFO financial modeling engine for startup founders, CFOs, and indie SaaS operators. Uses exact `decimal.Decimal` math to calculate Gross Burn, Net Burn, Cash Runway Months, Burn Multiple, Break-Even MRR, and Default-Alive vs. Default-Dead trajectories across Base, Upside, and Downside 12-month cashflow projections—keeping sensitive bank balances and burn numbers strictly on your local machine.

## When to Use This Skill

- Before monthly investor updates, board meetings, or fundraising prep to verify exact cash runway and Default-Alive status.
- Before hiring new team members or raising ad spend to model how added fixed burn shifts your zero-cash date.
- To audit Burn Multiple efficiency and single-customer revenue concentration risk (`CFO-001` to `CFO-005`).

## Startup CFO Treasury Rule Matrix (CFO-001 to CFO-005)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `CFO-001` | Critical Cash Runway (`< 6 Months`) | Critical | Fewer than `6` months of remaining cash runway while net-burn positive. |
| `CFO-002` | Default-Dead Trajectory | Critical | At current MoM growth and burn, cash hits `$0` before reaching monthly cashflow break-even. |
| `CFO-003` | Inefficient Burn Multiple (`> 2.5x`) | High | Net burn divided by Net New MRR exceeds `2.5x` (spending too much per dollar of new recurring revenue). |
| `CFO-004` | Thin Software Gross Margin (`< 65%`) | High | Gross margin below `65%`, compressing cash efficiency and valuation multiples. |
| `CFO-005` | Single-Customer Concentration (`> 25%`) | Medium | Largest customer accounts for `> 25%` of total MRR (sudden churn runway shock risk). |

## CLI Usage

### 1. Scaffold a Startup Financial Model JSON
```bash
python3 app.py init-model --out ./cfo_model/startup.json
```

### 2. Run 12-Month Runway, Default-Alive & Scenario Forecast
```bash
python3 app.py forecast \
  --model ./cfo_model/startup.json \
  --out ./cfo_model/report.json \
  --md ./cfo_model/board_report.md
```

### 3. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Confidential Treasury Data:** Bank balances, payroll, and revenue figures never leave your machine—zero network calls, zero banking APIs, and zero telemetry.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
