---
name: aismond-mcp
description: Audit attack surface, OSINT app risk, CVEs, and open ports.
version: 1.1.0
author: AISMOND
license: MIT
tags:
  - cybersecurity
  - attack-surface
  - osint
  - port-scan
  - cve
  - cisa-kev
  - mcp
metadata:
  hermes:
    tags: [cybersecurity, attack-surface, osint, port-scan, cve, cisa-kev, mcp]
    related_skills: []
---

# AISMOND Exposure Management MCP

Connect to AISMOND's stateless Streamable HTTP MCP server for external attack surface management, OSINT software vetting, CISA KEV advisories, and non-destructive active port verification.

## Prerequisites

- **MCP endpoint:** `https://api.aismond.com/api/mcp` (Streamable HTTP, JSON-RPC 2.0, unauthenticated `initialize` and `tools/list`).
- **Free public sandbox token (no signup):** Mint a 24h `asmd_sbx_*` Bearer token (`30 req/hr`) for `aismond_vet_app` and `aismond_check_cve_advisory`:
  ```json
  POST https://api.aismond.com/api/mcp/tokens/sandbox
  ```
- **Pro+ live token:** Create a scoped `asmd_live_*` Bearer token at `https://app.aismond.com/settings` to unlock all 14 fleet exposure, advisory, device posture, fleet app, identity, coverage gap, compliance, and active verification tools (plus 4 SOC playbook prompts).
- Pass the token in `Authorization: Bearer <token>` (or `X-API-Key: <token>`).
- Docs and Glama listing: `https://www.aismond.com/mcp` · `https://glama.ai/mcp/connectors/com.aismond/aismond-mcp`

## When to Use

- Vet an installer or installed application for Shadow RMM risk, CISA KEV/EPSS exposure, end-of-life status, Shadow AI flags, and containment commands.
- Look up CVE advisory metadata, CISA KEV status, common target ports, severity, and remediation guidance.
- List tenant companies and inspect external attack surface metrics, live-open ports, OSINT CVE counts, and risky assets.
- Audit non-human and AI agent identities (Entra OAuth grants, Shadow MCP configs, exposed local LLMs).
- Queue an authorized non-destructive active port scan and CVE verification job using dedicated EU cloud scanners on verified tenant-owned IPs.

## Tools

| Tool | Tier | Scope | Purpose |
| --- | --- | --- | --- |
| `aismond_vet_app` | Free Sandbox & Pro+ | `read:apps` | OSINT risk score (0–100), Shadow RMM/KEV/EOL detection, and silent WinGet/PowerShell containment commands. |
| `aismond_check_cve_advisory` | Free Sandbox & Pro+ | `read:exposures` | CVE advisory metadata, CISA KEV status, affected default ports, severity, and remediation guidance. |
| `aismond_list_companies` | Pro+ | `read:exposures` | List scoped companies with device, public IP, risk score, and exposed port metrics. |
| `aismond_get_exposure_summary` | Pro+ | `read:exposures` | External attack surface summary, perimeter OS fingerprints, live-open ports, composite device risk metrics, and EOL/KEV/Shadow RMM/banned app counts for one company. |
| `aismond_get_recent_risks` | Pro+ | `read:exposures` | Newly opened ports, newly first-seen risky IPs, and newly surfaced risky apps from the last 1–30 days. |
| `aismond_check_cve_impact` | Pro+ | `read:exposures` | Multi-tenant CVE blast radius across companies, public IPs, authorized ranges, and installed apps (stored results only; optional disproven proof). |
| `aismond_audit_identities` | Pro+ | `read:agents` | Audit human Entra ID users and non-human/AI agent cybersecurity identities with threat intel filters across the scoped tenant. |
| `aismond_trigger_verification` | Pro+ | `trigger:validation` | Queue non-destructive active port scan and CVE verification using dedicated EU cloud scanners for owned IPs. |
| `aismond_list_advisories` | Pro+ | `read:exposures` | List tracked CVE and CISA KEV advisories with live fleet impact counts (defaults to affected items only). |
| `aismond_get_device_posture` | Pro+ | `read:exposures` | Ranked risky devices list or single-device dossier (composite risk, direct vs shared gateway/NAT exposure, OS metadata, geo/impossible travel, risky apps). |
| `aismond_list_fleet_apps` | Pro+ | `read:apps` | Fleet-wide installed apps filtered by Shadow RMM, CISA KEV, banned policy, EOL/outdated, or category with WinGet upgrade commands. |
| `aismond_get_identity_detail` | Pro+ | `read:agents` | Deep human or AI identity posture, correlated devices, consented OAuth apps, and cached sign-in/directory audit activity. |
| `aismond_get_coverage_gaps` | Pro+ | `read:exposures` | Asset monitoring blind spots (missing agent, EDR, MDM, or RMM) plus sanitized connector sync health. |
| `aismond_get_compliance_readiness` | Pro+ | `read:exposures` | Stored March 2027 Chrome TLS / PQC readiness findings and opt-in NSPM-19 IT/OT/Hybrid posture snapshots. |

## Workflow

### 1. Instant 2-Call Sandbox Check (No Signup)
1. Mint a sandbox token via `POST https://api.aismond.com/api/mcp/tokens/sandbox`.
2. Call `aismond_vet_app` with `{"app_name": "AnyDesk"}` or `aismond_check_cve_advisory` with `{"cve_id": "CVE-2024-6387"}`.
3. Present the returned risk score, evidence chips, and containment/remediation commands verbatim.

### 2. Fleet Triage & Active Verification (Pro+)
1. Call `aismond_list_companies` and `aismond_list_advisories` (`only_affected: true, only_kev: true`) to rank client risk and active KEV exposure.
2. Call `aismond_get_exposure_summary`, `aismond_get_recent_risks` (`days: 7`), and `aismond_get_coverage_gaps` to identify newly opened ports, blind spots, and stale/failing connectors.
3. Call `aismond_get_device_posture` (list then `device_id`) to separate `direct_exposed` servers from `shared_gateway` office NATs and inspect composite risk, impossible travel, and risky apps.
4. Call `aismond_list_fleet_apps` (`risk_filter: "shadow_rmm"` or `"kev"`), `aismond_audit_identities` (`only_threat_intel: true`), and `aismond_get_identity_detail` for deep identity/app triage.
5. Call `aismond_get_compliance_readiness` for stored PQC or NSPM-19 snapshots, and `aismond_trigger_verification` strictly for unverified tenant-owned public IPs requiring active confirmation.
