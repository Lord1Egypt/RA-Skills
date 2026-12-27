---
name: licenseguard-oss-compliance
description: Audit npm, Python, and SBOM dependencies for viral GPL/AGPL/SSPL copyleft and missing licenses locally, outputting a 0-100 Commercial License Safety Score.
---

# LicenseGuard — Open-Source License Compliance Auditor

Avoid accidental GPL/AGPL viral copyleft contamination before enterprise due diligence, fundraising, or commercial SaaS launch. LicenseGuard runs a zero-dependency Python 3 scanner (`scripts/license_audit.py`) locally across `package.json`, `node_modules`, `pyproject.toml`, `licenses.json`/`sbom.json`, and root `LICENSE` files.

## When to Use This Skill
- Preparing a commercial SaaS or enterprise product for legal/M&A due diligence.
- Adding new npm or Python dependencies and verifying whether any use GPL, AGPL, SSPL, or BUSL.
- Checking if a repository has a valid root `LICENSE` file and clean `package.json` / `pyproject.toml` metadata.

## Workflow
1. Run the deterministic compliance scanner on the repository root:
   ```bash
   python scripts/license_audit.py <project-dir> --json
   ```
2. Check the **0–100 Commercial License Safety Score** and verdict (`COMMERCIAL_SAFE`, `REVIEW_REQUIRED`, or `COMPLIANCE_BLOCKER`).
3. Review every flagged dependency grouped by severity:
   - **CRITICAL:** Strong copyleft (`GPL`, `AGPL`, `SSPL`) that may force source disclosure.
   - **HIGH:** Source-available / restricted licenses (`BUSL-1.1`, `Elastic-2.0`, `Commons-Clause`).
   - **MEDIUM:** Weak copyleft (`LGPL`, `MPL-2.0`) or missing root `LICENSE` file.
   - **UNKNOWN:** Undeclared or non-standard license strings.
4. Recommend drop-in permissive (`MIT` / `Apache-2.0` / `BSD-3-Clause`) replacements for any `CRITICAL` or `HIGH` blockers.

## Disclaimer
- Automated engineering triage only; consult qualified IP counsel for formal legal opinions.
