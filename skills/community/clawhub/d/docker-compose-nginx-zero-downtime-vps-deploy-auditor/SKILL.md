---
name: docker-compose-nginx-zero-downtime-vps-deploy-auditor
description: Zero-dependency offline Docker Compose, Nginx reverse-proxy, and self-hosted VPS zero-downtime deployment auditor. Scans compose YAML, Nginx configs, and VPS hardening flags against 6 SRE rules (VPS-001 to VPS-006) catching exposed DB ports, missing healthchecks, :latest tags, TLS/header gaps, and missing graceful reload with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# Docker Compose, Nginx & Zero-Downtime VPS Deploy Auditor

## Purpose
An enterprise-grade, 100% offline, zero-dependency Python 3.10+ DevOps and SRE auditor for self-hosted Linux VPS stacks (Hetzner, DigitalOcean, Linode, AWS Lightsail) running Docker Compose behind Nginx. Audits compose manifests, Nginx reverse-proxy configs, and host-hardening flags against 6 deterministic production rules (`VPS-001` to `VPS-006`) without touching live servers, SSH keys, or secrets.

## Capabilities
1. **Docker Compose Production Hardening Audit:** Detects exposed database/cache ports (`5432`, `3306`, `6379`, `27017`) bound to `0.0.0.0`, mutable `:latest` image tags, missing `healthcheck` directives, missing `restart` policies, and missing memory/CPU limits.
2. **Nginx Reverse-Proxy & TLS Security Audit:** Verifies TLS 1.2/1.3 enforcement, `Strict-Transport-Security` (HSTS), `X-Content-Type-Options`, `server_tokens off`, proxy timeouts, and upstream failover (`proxy_next_upstream`).
3. **Zero-Downtime Cutover Verification:** Checks `stop_grace_period`, blue-green/rolling reload readiness, automated TLS renewal, and off-site backup cron status.
4. **6 Deterministic VPS SRE Rules (`VPS-001` to `VPS-006`):**
   - `VPS-001` (**CRITICAL**, `-25` pts): Exposed internal DB/cache ports on public interface, SSH root login enabled, or host firewall disabled.
   - `VPS-002` (**HIGH**, `-15` pts): Missing container `healthcheck` or `restart` policy.
   - `VPS-003` (**HIGH**, `-15` pts): Mutable `:latest` image tags or missing memory/CPU resource limits.
   - `VPS-004` (**MEDIUM**, `-10` pts): Nginx TLS/security header gaps or exposed `server_tokens`.
   - `VPS-005` (**MEDIUM**, `-10` pts): Missing graceful shutdown (`stop_grace_period`) or Nginx zero-downtime upstream failover.
   - `VPS-006` (**LOW**, `-5` pts): Automated backups or TLS certificate auto-renewal disabled.
5. **Hardening Playbook & Dual Exports:** Outputs `vps_deploy_audit.md` and `vps_deploy_audit.json`.

## Usage

### Run Built-In Verification Suite (5 Isolated Tests)
```bash
python3 app.py --self-test
```

### Generate Sample VPS Deployment Spec JSON
```bash
python3 app.py --init-sample vps_deploy.json
```

### Audit VPS Stack & Export Markdown + JSON Reports
```bash
python3 app.py --input vps_deploy.json --output-md vps_deploy_audit.md --output-json vps_deploy_audit.json
```

## Security & Privacy Scope
- **100% Offline & Zero External Network Calls:** Uses only Python 3.10+ standard library modules (`argparse`, `dataclasses`, `json`, `pathlib`, `re`, `sys`, `tempfile`).
- **Local Scoped File Access Only:** Reads only the user-specified `--input` JSON file and writes only to user-specified output paths.
- **No Credential or Secret Access:** Never accesses SSH keys, environment files, system credentials, or live servers.
