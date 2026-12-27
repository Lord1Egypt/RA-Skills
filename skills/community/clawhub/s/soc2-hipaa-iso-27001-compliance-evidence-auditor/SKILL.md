---
name: soc2-hipaa-iso-27001-compliance-evidence-auditor
description: Enterprise-grade, zero-dependency offline compliance readiness and evidence-pack auditor for SaaS repositories. Scans codebases read-only (excluding .env and private keys) against SOC2 Type II, HIPAA, and ISO-27001 technical controls, calculating a deterministic 0-100 Readiness Score and generating audit-ready Markdown evidence packs.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
tags:
  - soc2
  - hipaa
  - iso27001
  - compliance
  - security-audit
  - governance
  - devsecops
author: Mohammad Nazir / Vexora AI
---

# SOC2, HIPAA & ISO-27001 Compliance Evidence Auditor

## 1. Purpose & Overview
The **SOC2, HIPAA & ISO-27001 Compliance Evidence Auditor** is a zero-cost (`$0.00`), **100% offline** engineering compliance readiness and evidence-pack auditor for SaaS and enterprise repositories. Using only the Python 3.10+ standard library, it inspects repository structures read-only (strictly excluding `.env*`, `.pem`, and `.key` files) across 10 actionable technical controls, computes a deterministic 0–100 Readiness Score, outputs a PASS/GAP control matrix, and compiles a Markdown Evidence Pack.

---

## 2. Control Mapping Table

| Framework | Control ID | Control Name | Evaluated Technical Signals |
| :--- | :--- | :--- | :--- |
| **SOC2 Type II** | `CC6.1` | Access Control & Auth Hygiene | Auth middleware, RBAC, JWT/OAuth guards |
| **SOC2 Type II** | `CC6.6` | Encryption & Transport Security | TLS/SSL/HTTPS enforcement configs |
| **SOC2 Type II** | `CC6.7` | Secret Hygiene & `.gitignore` | `.gitignore` excluding `.env*`, `*.pem`, `*.key` |
| **SOC2 Type II** | `CC7.1` | CI/CD Automated Testing | `.github/workflows`, CI test gates |
| **SOC2 Type II** | `CC7.2` | System & Audit Logging | Structured logging / audit trail modules |
| **SOC2 Type II** | `CC8.1` | Change Management & Lockfiles | Pinned dependencies / lockfiles |
| **HIPAA** | `164.312(a)` | PHI Access Controls & Encryption | Access controls and encryption-at-rest modules |
| **HIPAA** | `164.312(e)` | Transmission Security | TLS / HTTPS transport enforcement |
| **ISO-27001** | `A.8.25` | Secure Container Hardening | Non-root `USER` directive in `Dockerfile` |
| **ISO-27001** | `A.5.24` | Incident Response Policy | `SECURITY.md` or incident response documentation |

---

## 3. Readiness Scoring Rubric (0–100)
- **AUDIT_READY (`>= 85`):** Strong technical security hygiene across evaluated controls; ready for formal auditor review.
- **GAPS_IDENTIFIED (`60–84`):** Core hygiene present with specific remediation gaps identified.
- **NOT_READY (`< 60`):** Critical gaps across multiple compliance domains; remediate prior to external audit.

---

## 4. Exact CLI Execution Commands (`app.py`, Python 3.10+ Stdlib Only)
1. **Run full multi-framework audit and export Markdown Evidence Pack:**
   `python app.py audit /path/to/repo --framework all --output evidence_pack.md`
2. **Run a single framework audit (`soc2`, `hipaa`, or `iso27001`) with JSON output:**
   `python app.py audit /path/to/repo --framework soc2 --json`
3. **Run the built-in 5-case isolated self-test suite:**
   `python app.py self-test`

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read`, `Write`, `Bash(python3 *)`
- **Network Access:** None (`100%` offline static repository audit).
- **Strict Secret Exclusion:** Never reads or prints `.env*`, `.pem`, `.key`, `id_rsa`, or credential files.
- **Compliance Disclaimer:** This tool is an engineering technical-readiness aid for collecting repository evidence; it does **not** constitute legal advice or formal SOC2/HIPAA/ISO-27001 certification.
- **Isolated Self-Tests:** All 5 self-tests execute inside `tempfile.TemporaryDirectory()`.
