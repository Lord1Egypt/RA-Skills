# Agensi.io Marketplace Listing Pack — Env-Doctor Deploy Auditor

## 1. Skill Name
**Env-Doctor — Pre-Deploy & Environment Auditor (Next.js / FastAPI / Vercel / Render)**

## 2. Short Summary (under 160 chars)
Catch missing env vars, NEXT_PUBLIC secret leaks, Postgres driver crashes, and CORS trailing-slash bugs locally before deploying to Vercel or Render.

## 3. Recommended Pricing
- **Recommended Paid Price:** **$9** (once payouts are enabled — creator keeps 70%)
- **Free Launch Option:** Free initially to build installs & reviews

## 4. Full Description (Copy & Paste)

Eliminate frustrating Vercel, Render, Railway, and Docker deploy crashes before you ever push to GitHub.

**Env-Doctor** gives Claude Code, Cursor, Codex, and Gemini CLI a **100% offline, zero-dependency Python diagnostic engine (`scripts/env_doctor.py`)** that audits your entire full-stack repository in seconds:

- **Full Environment Variable Matrix:** Automatically scans every `process.env.*` (JS/TS/Next.js) and `os.getenv(...)` / `os.environ[...]` (Python/FastAPI) reference and cross-checks them against `.env` and `.env.example`.
- **Client-Side Secret Leak Blocker (`ENV-001`):** Immediately flags `NEXT_PUBLIC_` or `VITE_` prefixes accidentally placed on API keys, DB URLs, or secrets.
- **Real Cloud Deploy Trap Detection:** Catches SQLAlchemy without `psycopg[binary]`, trailing slashes in `CORS_ORIGINS`, hardcoded `localhost` URLs in frontend code, and broken `package.json` build scripts.
- **Deterministic 0–100 Deploy-Readiness Score:** Returns `READY_TO_DEPLOY`, `FIX_WARNINGS`, or `BLOCK_DEPLOY` with exact `file:line` fixes and optional `--fail-on high` CI gating.

## 5. Demo Prompts
1. *"Run Env-Doctor on my repository before I deploy to Vercel and Render, and list every missing environment variable."*
2. *"Check my Next.js frontend for accidental `NEXT_PUBLIC_` secret leaks or hardcoded localhost URLs."*
3. *"Audit my backend `requirements.txt` and `.env.example` and generate a clean `.env.example` template."*

## 6. Upload Files
- **ZIP:** `env-doctor-deploy-auditor-agensi-skill.zip` (contains ONLY `SKILL.md` + `scripts/env_doctor.py`)
- **Logo:** `logo.svg`
