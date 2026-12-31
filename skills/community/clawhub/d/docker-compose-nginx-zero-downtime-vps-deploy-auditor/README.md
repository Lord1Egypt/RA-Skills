# Docker Compose, Nginx & Zero-Downtime VPS Deploy Auditor

A **zero-dependency, 100% offline** Python 3.10+ DevOps and SRE auditor for self-hosted VPS stacks running Docker Compose behind Nginx.

## Key Features
- **Docker Compose Hardening:** Catches exposed DB/cache ports (`5432`, `3306`, `6379`, `27017`), mutable `:latest` tags, missing healthchecks, missing restart policies, and unbounded container memory.
- **Nginx TLS & Proxy Audit:** Verifies TLS 1.2/1.3, HSTS, `X-Content-Type-Options`, `server_tokens off`, proxy timeouts, and upstream failover.
- **6 VPS SRE Rules (`VPS-001` to `VPS-006`):** Scores deployment readiness `0-100` and outputs hardened Nginx snippets in Markdown and JSON.

## Quick Start
```bash
# 1. Verify all 5 built-in isolated self-tests pass
python3 app.py --self-test

# 2. Create a starter VPS deployment JSON
python3 app.py --init-sample vps_deploy.json

# 3. Audit stack and export reports
python3 app.py --input vps_deploy.json --output-md vps_deploy_audit.md --output-json vps_deploy_audit.json
```

## Security & Privacy
- 100% offline — zero network requests, zero third-party packages.
- Only reads and writes paths explicitly passed via CLI arguments.
