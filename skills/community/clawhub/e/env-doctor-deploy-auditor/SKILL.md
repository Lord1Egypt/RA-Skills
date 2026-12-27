---
name: env-doctor-deploy-auditor
description: Pre-deploy & environment diagnostic skill for Next.js, Node.js, FastAPI, Python, Vercel, and Render repos — catches missing env vars, client-side secret leaks, Postgres driver crashes, and CORS traps offline.
---

# Env-Doctor — Pre-Deploy & Environment Auditor

Stop wasting hours debugging broken Vercel, Render, Railway, and Docker deployments. **Env-Doctor** runs a 100% local-first diagnostic across your codebase to catch configuration bugs before you push.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Audit all environment variables (`process.env.*` / `os.getenv(...)`) against `.env` and `.env.example` before deploying.
- Catch **client-side secret leaks** (`NEXT_PUBLIC_` / `VITE_` prefixes accidentally placed on API keys or secrets).
- Detect **production deploy traps** such as SQLAlchemy missing `psycopg[binary]`, trailing slashes in `CORS_ORIGINS`, hardcoded `localhost` URLs, or invalid `package.json` scripts.
- Generate a clean, complete `.env.example` template and a **0–100 Deploy-Readiness Score**.

---

## Step 1: Run the Local-First Env-Doctor Diagnostic

Always execute the bundled zero-dependency Python auditor first:

```bash
python scripts/env_doctor.py --path .
```

To gate CI or pre-push checks on critical/high deploy blockers:

```bash
python scripts/env_doctor.py --path . --fail-on high
```

---

## Step 2: Resolve Findings by Priority

Present the diagnostic cleanly grouped by severity:
1. **CRITICAL (`BLOCK_DEPLOY`):**
   - `ENV-001` (`NEXT_PUBLIC_` / `VITE_` secret exposure): Move secret usage to server-side routes immediately.
   - `NODE-002` (invalid `package.json`): Repair JSON syntax.
2. **HIGH (`FIX_WARNINGS`):**
   - `ENV-002` (missing env vars): Generate/update `.env.example` with placeholder values and list the exact variables to set in Vercel/Render dashboards.
   - `PY-001` (SQLAlchemy without `psycopg[binary]`): Add `psycopg[binary]` to `requirements.txt` to prevent `ModuleNotFoundError: No module named 'psycopg'` on Neon/Render Postgres.
   - `CORS-001` (trailing slash in `CORS_ORIGINS`): Strip trailing `/` so browser CORS preflight succeeds.
3. **MEDIUM:**
   - `DEPLOY-001` (hardcoded `localhost` URL): Replace with `process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"`.
   - `NODE-001` (missing `build` script): Add framework build command to `package.json`.

---

## Step 3: Generate Clean `.env.example` & Re-Verify

1. Offer to write or update `.env.example` with every discovered variable (using safe placeholders only — never copy real secrets!).
2. Re-run `python scripts/env_doctor.py --path .` and confirm `deploy_readiness_score >= 90` and `verdict == "READY_TO_DEPLOY"`.
