---
name: incident-postmortem-slo-error-budget-burn-rate-calculator
description: Zero-dependency offline SRE SLO error-budget calculator, Google SRE multi-window burn-rate alerting evaluator, and blameless incident postmortem generator using exact Decimal arithmetic. Calculates 30-day error budgets, burn rates, deploy-freeze triggers, MTTD/MTTR, audits postmortems against 5 blameless quality rules (PM-001 to PM-005), and generates executive 5-Whys Markdown postmortem reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Incident Postmortem, SLO Error-Budget & Burn-Rate Calculator

A production-grade, 100% offline, zero-dependency SRE reliability toolkit using `decimal.Decimal` precision. Computes exact SLO error budgets (`99.9%`, `99.95%`, `99.99%`), evaluates Google SRE multi-window burn-rate paging thresholds (`14.4x` fast burn, `6.0x` medium burn, `1.0x` slow burn), enforces blameless postmortem quality rules (`PM-001` to `PM-005`), and renders executive 5-Whys incident postmortem Markdown reports.

## When to Use This Skill

- After any production outage or SEV-1/SEV-2 incident to generate a structured, blameless postmortem with MTTD/MTTR and error-budget impact.
- When designing Prometheus/Datadog/Grafana SLO burn-rate alerts and deployment-freeze policies.
- During quarterly reliability reviews to quantify error-budget consumption across critical services.

## Blameless Postmortem Quality Rules (PM-001 to PM-005)

| Rule ID | Check Name | Severity | What It Verifies |
| :--- | :--- | :--- | :--- |
| `PM-001` | Chronological UTC Timeline | High | Requires at least 3 timestamped timeline milestones (`detected`, `mitigated`, `resolved`). |
| `PM-002` | Quantified Customer Impact & MTTD/MTTR | High | Requires explicit customer impact summary plus numeric `mttd_minutes` and `mttr_minutes`. |
| `PM-003` | Root Cause & 5-Whys Depth | High | Requires clear `root_cause` and at least 3 structured `five_whys` causal steps. |
| `PM-004` | Blameless Engineering Culture Guard | Critical | Flags individual blame phrases (`developer's fault`, `careless engineer`, `human error caused by`) to enforce systems-thinking. |
| `PM-005` | Action Items with Owners & Due Dates | High | Requires at least 2 corrective/preventive action items each with `owner`, `priority`, and `due_date`. |

## CLI Usage

### 1. Scaffold a Starter Blameless Incident JSON
```bash
python3 app.py init-incident --out ./sre/incident_042.json
```

### 2. Calculate SLO Error Budget & Burn Rate
```bash
python3 app.py calculate-slo \
  --target 99.95 \
  --window-days 30 \
  --downtime-min 12.5 \
  --burn-window-hours 1
```

### 3. Audit & Generate Blameless Postmortem Markdown
```bash
python3 app.py generate-postmortem \
  --incident ./sre/incident_042.json \
  --out ./sre/postmortem_report.json \
  --md ./sre/POSTMORTEM.md
```

### 4. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Local Execution:** Internal incident timelines and customer impact metrics never leave your machine—zero network calls, zero API keys, and zero telemetry.
- **Symlink & Path Safety:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
