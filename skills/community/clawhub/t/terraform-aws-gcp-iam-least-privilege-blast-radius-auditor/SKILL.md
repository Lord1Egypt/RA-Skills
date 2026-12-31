---
name: terraform-aws-gcp-iam-least-privilege-blast-radius-auditor
description: Zero-dependency offline Terraform, AWS, and GCP IAM least-privilege and blast-radius security auditor. Scans IAM policy JSON and Terraform role definitions against 6 cloud security rules (IAM-001 to IAM-006) catching wildcard admin grants, PassRole privilege escalation chains, wildcard cross-account trusts, missing MFA/ExternalId, public storage buckets, and stale access keys with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Terraform, AWS & GCP IAM Least-Privilege Auditor

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ Cloud Security Posture Management (CSPM) and IAM least-privilege auditor for AWS, GCP, and Terraform teams. Evaluates IAM policies, trust relationships, storage bucket ACLs, and service-account bindings against 6 deterministic cloud security rules (`IAM-001` to `IAM-006`), computes a `0-100` Least-Privilege Score and per-principal Blast-Radius rating, and emits hardened policy recommendations without touching live cloud credentials or `.tfstate` files.

## Capabilities
1. **Wildcard & Admin Blast-Radius Detection:** Flags `Action: "*"` / `Resource: "*"` AWS grants and GCP primitive roles (`roles/owner`, `roles/editor`) with exact principal blast-radius classification (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`).
2. **Privilege Escalation Chain Detection:** Catches dangerous AWS/GCP escalation permissions (`iam:PassRole` + `lambda:CreateFunction`/`ec2:RunInstances`, `iam:AttachRolePolicy`, `iam:PutUserPolicy`, `sts:AssumeRole` wildcard, `iam.serviceAccountKeys.create`).
3. **6 Deterministic Cloud IAM Rules (`IAM-001` to `IAM-006`):**
   - `IAM-001` (**CRITICAL**, `-25` pts): Wildcard Administrator Access (`Action: "*"` on `Resource: "*"` or GCP `roles/owner`).
   - `IAM-002` (**HIGH**, `-15` pts): Privilege Escalation Chain (`iam:PassRole`, `iam:CreatePolicyVersion`, `iam:AttachRolePolicy`, or `roles/iam.securityAdmin` without permission boundary).
   - `IAM-003` (**HIGH**, `-15` pts): Wildcard Cross-Account Trust (`Principal: "*"`) or third-party AssumeRole missing `sts:ExternalId` / MFA condition.
   - `IAM-004` (**MEDIUM**, `-10` pts): Publicly Accessible Storage Bucket (`allUsers` / `allAuthenticatedUsers` / `public_read_enabled: true`).
   - `IAM-005` (**MEDIUM**, `-10` pts): Long-Lived Static Access Keys (`access_key_age_days > 90`) instead of OIDC/short-lived federation.
   - `IAM-006` (**LOW**, `-5` pts): Missing Permission Boundary or Unused High-Privilege Principal (`days_since_last_used > 60`).
4. **Dual Executive Exports:** Generates `iam_audit_report.md` and `iam_audit_report.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample Multi-Cloud IAM Audit Input JSON
```bash
python3 app.py --init-sample iam_inventory.json
```

### Audit IAM Policies & Export Markdown + JSON Reports
```bash
python3 app.py --input iam_inventory.json --output-md iam_audit_report.md --output-json iam_audit_report.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `json`, `pathlib`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never accesses cloud credentials, `.tfstate` files, environment variables, or live AWS/GCP APIs.
