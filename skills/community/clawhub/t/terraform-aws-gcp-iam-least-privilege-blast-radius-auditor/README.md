# Terraform, AWS & GCP IAM Least-Privilege Auditor

A **zero-dependency, 100% offline** Python 3.10+ Cloud Security & IAM Blast-Radius auditor for AWS, GCP, and Terraform environments.

## Key Features
- **Blast-Radius Classification:** Rates every IAM role, user, and service account (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`).
- **6 Cloud IAM Security Rules (`IAM-001` to `IAM-006`):** Catches `*:*` wildcard admin grants, `iam:PassRole` privilege escalation paths, wildcard cross-account trusts, public storage buckets, stale static access keys (`>90d`), and unbounded/unused high-privilege identities.
- **Executive Reports:** Exports structured Markdown (`iam_audit_report.md`) and JSON (`iam_audit_report.json`) reports.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter IAM inventory JSON
python3 app.py --init-sample iam_inventory.json

# 3. Run IAM least-privilege audit and export reports
python3 app.py --input iam_inventory.json --output-md iam_audit_report.md --output-json iam_audit_report.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
