---
name: shipsafe-security-auditor
description: Local-first code security and pre-deploy secret scanner for Next.js, React, Node.js, and Python repos — catches leaked API keys, OWASP bugs, and .env risks offline with exact file:line fixes.
version: 1.0.1
allowed-tools:
  - Read
  - Bash(python3 *)
---

# ShipSafe — Local-First Code Security & Pre-Deploy Auditor

Run a 100% offline, deterministic security and secret-leak audit on any codebase before pushing to GitHub or deploying to Vercel, Render, Fly.io, or AWS. Zero source code leaves the user's machine.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Scan a repository for **leaked API keys, database passwords, private keys, or exposed `.env` files** before committing or deploying.
- Audit Python/FastAPI/Django or Next.js/React/Node.js code for **OWASP Top-10 risks** (SQL injection, `eval()`/`exec()`, `shell=True`, XSS via `dangerouslySetInnerHTML`, wildcard CORS, disabled TLS verification).
- Get a **0–100 Ship-Readiness Score** (`PASS_READY_TO_SHIP` / `WARN_FIX_BEFORE_PROD` / `BLOCK_DEPLOY`) with prioritized, exact `file:line` patches.

---

## Step 1: Run the Local-First Security Scanner

Always execute the bundled zero-dependency Python scanner first (never rely on manual skimming alone):

```bash
python scripts/scan_repo.py --path .
```

To enforce CI/pre-push gating on critical or high issues:

```bash
python scripts/scan_repo.py --path . --fail-on high
```

> **Privacy & Redaction Guarantee:** The scanner runs 100% locally and automatically redacts matched credentials (`gsk_12...****`) so raw secrets are never echoed into chat logs.

---

## Step 2: Triage Findings by Severity

Present the scan report cleanly grouped by severity:
1. **CRITICAL (`BLOCK_DEPLOY`):** Leaked AWS/Stripe/OpenAI/Groq/GitHub/Google keys, DB connection strings with passwords, private keys, or `.env` files missing from `.gitignore`.
   - **Action:** Instruct the user to **revoke & rotate** any key that was ever committed to git history, move it to `.env` / platform secrets, and update `.gitignore`.
2. **HIGH (`WARN_FIX_BEFORE_PROD`):** `eval()`/`exec()`, `subprocess(..., shell=True)`, `pickle.loads()`, SQL f-string injection, `dangerouslySetInnerHTML`/`innerHTML`, or `verify=False`.
   - **Action:** Propose exact, minimal drop-in code replacements using parameterized queries, `shell=False` argument lists, or sanitized rendering.
3. **MEDIUM:** Wildcard CORS (`*`), hardcoded weak `JWT_SECRET`, or `DEBUG = True`.
   - **Action:** Lock down CORS origins and require environment-injected secrets.

---

## Step 3: Patch & Re-Scan Until Ship-Ready

1. After fixing the reported issues (with the user's approval), re-run:
   ```bash
   python scripts/scan_repo.py --path .
   ```
2. Confirm `ship_readiness_score >= 90` and `verdict == "PASS_READY_TO_SHIP"` before declaring the repository safe to push or deploy.

---

## Output Format

Always deliver:
- **Ship-Readiness Score:** `XX / 100` (`verdict`) + Files Scanned
- **Findings Table:** `Severity | Rule | File:Line | Issue | Exact Fix`
- **Immediate Action Checklist:** Top 3 concrete fixes (plus key rotation warning if any `CRITICAL` secret was found).

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read, Bash(python3 *)`
- **Execution & Privacy Disclosure:** 100% offline read-only static security scanner; matched secret values are automatically redacted before output.




