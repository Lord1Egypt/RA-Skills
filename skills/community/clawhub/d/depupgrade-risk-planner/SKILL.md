---
name: depupgrade-risk-planner
description: Audit package.json, lockfiles, and requirements.txt locally to flag unpinned versions, deprecated packages, and high-blast-radius upgrades with a staged plan.
---

# DepUpgrade — Dependency Upgrade Risk & Breaking-Change Planner

Upgrade dependencies without breaking production. DepUpgrade runs a zero-dependency Python 3 analyzer (`scripts/dep_upgrade_audit.py`) locally across `package.json`, lockfiles, and `requirements.txt` to compute a **0–100 Upgrade Safety Score** and a staged PR rollout plan.

## When to Use This Skill
- Planning monthly dependency updates, security patches, or major framework upgrades (Next.js, React, FastAPI, Pydantic, Prisma).
- Checking why CI builds behave differently across environments (missing lockfiles or unpinned `*`/`latest` specs).
- Replacing deprecated packages (`request`, `moment`, `node-sass`, `tslint`) before they break builds.

## Workflow
1. Run the deterministic dependency risk scanner on the repository root:
   ```bash
   python scripts/dep_upgrade_audit.py <project-dir>
   ```
2. Review the **0–100 Upgrade Safety Score**, verdict (`SAFE_TO_UPGRADE`, `STAGE_UPGRADES_CAREFULLY`, or `HIGH_UPGRADE_RISK`), `findings`, and `staged_rollout_plan`.
3. Present a safe 3-stage upgrade roadmap:
   - **Stage 1 (Low-Risk Patch/Minor):** Lockfile hygiene + dev tooling updates.
   - **Stage 2 (Core Frameworks):** One isolated PR per core framework with build + E2E verification.
   - **Stage 3 (Deprecated Replacements):** Drop-in modern alternatives and rollback commands.
