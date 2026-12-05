---
name: taptapdns-dns-onboarding
description: Guide SaaS custom-domain onboarding, Domain Connect and manual DNS verification, and REST /agent/v1 or local stdio MCP integration with TapTapDNS.
---

# TapTapDNS

[TapTapDNS](https://taptapdns.com) handles custom-domain onboarding and authoritative DNS verification for SaaS products while your platform keeps control of hosting, TLS certificates, and hostname binding. Built by [Moosh Works](https://mooshworks.com). Support: [(423) 497-0505](tel:+14234970505) or `daniel@mooshworks.com`.

## Quick start

1. Review [TapTapDNS](https://taptapdns.com) and request partner API credentials from `daniel@mooshworks.com` with your hostname pattern and hosting stack.
2. Point your local stdio MCP client (`taptapdns-agent mcp`) at your assigned `/agent/v1` origin using `TAPTAPDNS_AGENT_API_ORIGIN` and `TAPTAPDNS_AGENT_TOKEN` (`Authorization: Bearer ttd_...`).
3. Call `agent_capabilities` (or `GET /agent/v1/capabilities`) first to inspect allowed commands for the token.
4. Create and monitor onboarding operations with `agent_create_operation`, `agent_get_operation`, and `agent_list_events`.

## Onboarding workflow

1. Detect the customer's authoritative DNS provider from NS records.
2. Present Domain Connect authorization when supported for the exact record template, or show exact manual CNAME, A, or TXT instructions.
3. Verify the live records directly against the domain's authoritative nameservers instead of relying on browser redirects or recursive caches.
4. Surface conflicting `A`, `AAAA`, or `CNAME` records with concrete steps so customers can fix conflicts before TLS issuance runs.
5. Keep DNS verification separate from ACME TLS certificate provisioning and origin routing so customers are not asked to re-edit valid records while a certificate is still pending.

## MCP tools

When using the local stdio adapter (`taptapdns-agent mcp`), these tools wrap `/agent/v1`:

- `agent_capabilities` — Inspect permitted commands and limits.
- `agent_create_operation` — Start an operation with `command`, `resourceId`, and optional `input`.
- `agent_get_operation` — Fetch current status for an operation ID.
- `agent_list_events` — Read event records for an operation ID.
- `agent_resume_operation` — Resume an operation with an idempotency key.
- `agent_cancel_operation` — Cancel an operation with an idempotency key.
- `agent_revoke` — Revoke the active session grant when supported.

These tools do not grant customer approval or write raw DNS records directly. TapTapDNS never asks for DNS provider passwords, MFA codes, passkeys, or browser session cookies.
