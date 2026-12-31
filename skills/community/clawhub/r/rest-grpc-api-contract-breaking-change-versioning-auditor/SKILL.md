---
name: rest-grpc-api-contract-breaking-change-versioning-auditor
description: Zero-dependency offline REST and gRPC API contract diff, backward-compatibility, and SemVer breaking-change auditor. Compares v1 vs v2 endpoints, request/response schemas, types, enums, and deprecation windows against 6 API governance rules (API-001 to API-006) and outputs SemVer release verdicts with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# REST & gRPC API Contract Breaking-Change Auditor

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ API schema evolution and backward-compatibility diff engine for REST and gRPC services. Compares `v1` vs `v2` contract snapshots against 6 deterministic breaking-change rules (`API-001` to `API-006`), determines the exact Semantic Versioning (`MAJOR`, `MINOR`, or `PATCH`) release bump required, and exports CI-ready Markdown and JSON compatibility reports.

## Capabilities
1. **Contract Diff & SemVer Verdict:** Automatically detects additive vs. breaking changes across endpoints/RPCs, request parameters, response schemas, types, nullability, and enums.
2. **6 Deterministic API Governance Rules (`API-001` to `API-006`):**
   - `API-001` (**CRITICAL**, `-25` pts): Removed endpoint or gRPC method without a major version bump.
   - `API-002` (**HIGH**, `-15` pts): Newly required request field added to an existing endpoint.
   - `API-003` (**HIGH**, `-15` pts): Removed response field or incompatible field type change.
   - `API-004` (**MEDIUM**, `-10` pts): Enum value removed from an existing request or response field.
   - `API-005` (**MEDIUM**, `-10` pts): Response field changed from non-nullable to nullable.
   - `API-006` (**LOW**, `-5` pts): Deprecated endpoint missing `Deprecation`/`Sunset` headers or `< 90`-day sunset window.
3. **CI Gate & Dual Exports:** Outputs `api_compat_report.md` and `api_compat_report.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample API Contract Diff JSON
```bash
python3 app.py --init-sample api_diff.json
```

### Audit API Contract Compatibility
```bash
python3 app.py --input api_diff.json --output-md api_compat_report.md --output-json api_compat_report.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `json`, `pathlib`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never inspects API keys, environment variables, or files outside the explicitly supplied paths.
