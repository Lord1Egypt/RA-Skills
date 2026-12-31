# REST & gRPC API Contract Breaking-Change Auditor

A **zero-dependency, 100% offline** Python 3.10+ API contract diff and backward-compatibility engine for REST and gRPC services.

## Key Features
- **6 API Breaking-Change Rules (`API-001` to `API-006`):** Catches removed endpoints/RPCs, newly required request fields, removed response fields or type mutations, dropped enum values, non-null to nullable regressions, and short deprecation windows.
- **Automatic SemVer Release Verdict:** Emits `MAJOR`, `MINOR`, or `PATCH` guidance with Markdown (`api_compat_report.md`) and JSON (`api_compat_report.json`) reports.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter API contract diff JSON
python3 app.py --init-sample api_diff.json

# 3. Audit contract compatibility and export reports
python3 app.py --input api_diff.json --output-md api_compat_report.md --output-json api_compat_report.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
