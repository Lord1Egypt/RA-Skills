# Agensi.io Marketplace Listing Pack — ShipSafe Security Auditor

## 1. Skill Name
**ShipSafe — Local-First Code Security & Pre-Deploy Secret Scanner**

## 2. Short Summary (under 160 chars)
Offline code security & secret-leak scanner for Next.js, React, Node.js, and Python repos — catches leaked API keys & OWASP bugs with exact file:line fixes.

## 3. Recommended Pricing
- **Recommended Paid Price:** **$9** (or **$12** once payouts are enabled — creator keeps 70%)
- **Free Launch Option:** Free for initial installs & reviews, then switch to **$9**

## 4. Full Description (Copy & Paste)

Never push a leaked API key or OWASP vulnerability to production again.

**ShipSafe** turns Claude Code, Cursor, Codex, or Gemini CLI into an **offline, local-first security engineer** that audits your entire repository in seconds before you push to GitHub or deploy to Vercel, Render, Fly.io, or AWS.

- **Zero-Dependency Local Python Scanner (`scripts/scan_repo.py`):** 100% offline — your code never leaves your machine, and matched secrets are automatically redacted (`gsk_12...****`) in output logs.
- **16 High-Signal Security & Secret Rules:**
  - **CRITICAL Secrets:** AWS (`AKIA`), OpenAI/Stripe/Groq (`sk-`, `sk_live_`, `gsk_`), GitHub PATs, Google API keys, Database URLs with passwords, Private Keys, and `.env` files missing from `.gitignore`.
  - **HIGH OWASP Risks:** `eval()`/`exec()`, `subprocess(..., shell=True)`, `pickle.loads()`, SQL f-string injection, React `dangerouslySetInnerHTML`/`innerHTML` XSS, and `verify=False` TLS bypasses.
  - **MEDIUM Deploy Hygiene:** Wildcard CORS (`*`), weak hardcoded `JWT_SECRET`, and `DEBUG = True`.
- **Deterministic 0–100 Ship-Readiness Score:** Returns `PASS_READY_TO_SHIP`, `WARN_FIX_BEFORE_PROD`, or `BLOCK_DEPLOY` with exact `file:line` patches and optional CI `--fail-on high` gating.

## 5. Demo Prompts
1. *"Run ShipSafe on my current repository before I push to GitHub and show me any CRITICAL or HIGH issues with exact fixes."*
2. *"Audit my `./backend` folder with `--fail-on high` and fix any SQL injection, CORS, or leaked secret findings."*
3. *"Verify my `.gitignore` and `.env` hygiene and re-scan until my Ship-Readiness Score is 90+."*

## 6. Upload Files
- **ZIP:** `shipsafe-security-auditor-agensi-skill.zip` (contains ONLY `SKILL.md` + `scripts/scan_repo.py`)
- **Logo:** `logo.svg`
