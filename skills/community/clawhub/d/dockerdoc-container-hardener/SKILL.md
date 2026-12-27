---
name: dockerdoc-container-hardener
description: Audit Dockerfiles, docker-compose.yml, and .dockerignore files locally for root-user flaws, baked secrets, :latest tags, image bloat, and exposed DB ports with a 0-100 Container Readiness Score.
---

# DockerDoc — Dockerfile & Compose Production Hardener

Harden AI-generated or legacy Docker configurations before shipping to production. **DockerDoc** scans `Dockerfile`, `docker-compose.yml`, and `.dockerignore` locally to catch security flaws and bloated image layers.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Audit a `Dockerfile` or `docker-compose.yml` for security, size, and reproducibility (`0–100 Container Readiness Score`).
- Eliminate `root` container execution, baked secrets, `:latest` tags, and publicly exposed Postgres/Redis ports.
- Generate a clean `.dockerignore` and multi-stage production `Dockerfile`.

---

## Step 1: Run the Deterministic Docker Auditor

```bash
python scripts/docker_audit.py --path .
```

Review `container_readiness_score`, `verdict`, and every `file:line` finding.

---

## Step 2: Apply Production Hardening Fixes

1. **Secrets (`DOC-001`) & `.dockerignore` (`DOC-004`):** Remove hardcoded `ENV`/`ARG` secrets and create a strict `.dockerignore` excluding `.env`, `.git`, `node_modules`, and `.venv`.
2. **Non-Root & Pinned Images (`DOC-002`, `DOC-003`):** Pin explicit slim/alpine tags and switch to a non-root `USER`.
3. **Slim & Observable (`DOC-005`, `DOC-006`):** Add `--no-cache-dir`, `HEALTHCHECK`, and bind dev DB ports to `127.0.0.1` only.
4. Re-run `python scripts/docker_audit.py --path .` to confirm `PRODUCTION_READY`.
