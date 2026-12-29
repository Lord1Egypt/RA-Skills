---
name: feature-flag-lifecycle-stale-toggle-rollout-risk-auditor
description: Zero-dependency offline feature-flag lifecycle, stale-toggle, and progressive-rollout risk auditor. Scans flag registries and source code read-only against 6 deterministic governance rules (FLAG-001 to FLAG-006) detecting expired stale flags, 100%-rolled-out zombie toggles, missing safe fallback defaults, missing owners or sunset dates, and orphaned code references, computing a 0-100 Flag Hygiene Score with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Feature-Flag Lifecycle, Stale-Toggle & Rollout Risk Auditor

A production-grade, 100% offline, zero-dependency feature-flag governance auditor for engineering leads, platform teams, and SREs. Audits feature-flag registry JSON files alongside your codebase to catch stale release toggles, zombie 100%-enabled flags, missing kill-switch defaults, unowned flags, and orphaned code references—eliminating flag tech debt before it causes production outages.

## When to Use This Skill

- During weekly or monthly tech-debt cleanup sprints to retire expired release flags and 100%-rolled-out zombie toggles.
- Before launching progressive percentage rollouts or A/B experiments to verify safe default fallbacks and owner accountability.
- As a deterministic CI/CD governance gate blocking new feature flags that lack an `owner`, `sunset_date`, or `default_value`.

## Feature-Flag Governance Matrix (FLAG-001 to FLAG-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `FLAG-001` | Expired Stale Release Flag | High | Temporary `release` or `experiment` flag whose `sunset_date` is in the past. |
| `FLAG-002` | 100%-Rolled-Out Zombie Toggle | Medium | Temporary flag stuck at `rollout_pct == 100` for permanent traffic that should be cleaned up into normal code. |
| `FLAG-003` | Missing Safe Fallback Default | Critical | Flag lacks an explicit boolean/safe `default_value` or `kill_switch_ready` fallback when flag SDK is unreachable. |
| `FLAG-004` | Missing Owner or Sunset Date | High | Non-permanent flag missing `owner` or `sunset_date` metadata, guaranteeing future tech debt. |
| `FLAG-005` | Orphaned Flag in Registry (Unused in Code) | Low | Flag declared in registry but never referenced anywhere in the scanned source directory. |
| `FLAG-006` | Unregistered Flag Referenced in Code | Critical | Code evaluates a flag key (`is_enabled("...")` / `useFlag("...")`) that does not exist in the registry. |

## CLI Usage

### 1. Scaffold a Demo Flag Registry & Sample Codebase
```bash
python3 app.py init-demo --out ./flag_audit
```

### 2. Audit Flag Registry & Source Code (0-100 Hygiene Score)
```bash
python3 app.py audit \
  --registry ./flag_audit/flags.json \
  --code ./flag_audit/src \
  --as-of 2026-12-27 \
  --out ./flag_audit/report.json \
  --md ./flag_audit/report.md
```

### 3. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Read-Only Scan:** Never connects to LaunchDarkly, Statsig, PostHog, or Vercel Flags APIs and never reads `.env`, private keys, or symlinks.
- **Symlink & Secret Exclusion:** Skips symlinks (`followlinks=False`), `.env*`, `*.pem`, `*.key`, `node_modules`, `.git`, and `.venv`.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
