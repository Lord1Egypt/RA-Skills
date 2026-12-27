---
name: ciguard-github-actions-auditor
description: Audit GitHub Actions workflows offline for script injection, write-all permissions, unpinned @main supply-chain risks, missing timeout-minutes, and missing dependency caches with a 0-100 CI Safety Score.
---

# CI-Guard — GitHub Actions Security & Cost Auditor

Harden `.github/workflows/*.yml` pipelines before merging. **CI-Guard** scans GitHub Actions workflows locally to catch script injection, overly broad token scopes, unpinned actions, and runaway runner billing.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Audit GitHub Actions YAML files for **security vulnerabilities & runner cost waste** (`0–100 CI Safety Score`).
- Pin unpinned `@main`/`@master` actions, enforce least-privilege `permissions`, add `timeout-minutes`, and enable pip/npm caching.

---

## Step 1: Run the Deterministic Workflow Auditor

```bash
python scripts/gha_audit.py --path .
```

---

## Step 2: Patch Findings & Re-Verify

1. Fix `CRITICAL` (`GHA-001` script injection via `env:` indirection, `GHA-002` `permissions: { contents: read }`).
2. Fix `HIGH` (`GHA-003` pin actions to full commit SHAs or version tags).
3. Fix `MEDIUM` (`GHA-004` add `timeout-minutes: 15`, `GHA-005` add `cache: 'npm'`/`'pip'`).
4. Re-run `python scripts/gha_audit.py --path .` to confirm `CI_SECURE_AND_LEAN`.
