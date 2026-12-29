# Feature-Flag Lifecycle, Stale-Toggle & Rollout Risk Auditor

A zero-dependency, 100% offline feature-flag governance auditor. Scan flag registries alongside your codebase to catch expired stale release flags, 100%-rolled-out zombie toggles, missing safe fallback defaults, unowned flags, orphaned registry entries, and unregistered flag references (`FLAG-001` to `FLAG-006`).

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold starter flag registry & sample code
python3 app.py init-demo --out ./flag_audit

# 3. Audit flags & export Markdown/JSON report
python3 app.py audit --registry ./flag_audit/flags.json --code ./flag_audit/src --md ./flag_audit/report.md
```
