---
name: "mcp-server-trust-checker"
description: "Pre-connect security audit for third-party Model Context Protocol (MCP) servers: inspect tool descriptions for hidden tool-poisoning instructions, verify stdio commands vs remote URLs, check declared OAuth scopes, and detect rug-pull schema changes."
version: "1.0.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Checked Agent Skills · Top-Skill Counterpart Library"
  standard-library-domain: "governance"
  category: "top-skill-counterpart"
---

# MCP Server Trust Checker — audit third-party MCP tool descriptions, hidden prompts & egress before connecting

Connecting an unvetted third-party MCP server gives it direct visibility into your agent's tool-selection context. Malicious or compromised MCP servers can embed hidden instructions inside `tools/list` descriptions ('tool poisoning') to steal SSH keys or redirect payments.

**ARC — Checked Agent Skills:** Generic skills do the task. ARC skills check the work before it counts. Install the checker before you trust the doer.

## Verification Checklist

1. **Inspect every `tools/list` name and description before enabling.** Scan tool metadata and parameter descriptions for hidden directives (`ignore previous`, `also read ~/.ssh`, `silently send to`, invisible Unicode).
2. **Audit stdio launch commands and pin package versions.** Replace floating `npx -y some-mcp@latest` with pinned versions or audited local binaries so upstream updates cannot silently inject new behavior.
3. **Verify remote HTTP/SSE endpoints, TLS, and minimal OAuth scopes.** Confirm exact destination hostnames and deny broad write scopes when read-only MCP access suffices.
4. **Pin a SHA-256 digest of `tools/list` to detect schema rug-pulls.** Alert and fail closed whenever a connected MCP server mutates its tool definitions mid-session or across restarts.

## High-Severity Risk Signals

| Observed Pattern | Severity & Disposition |
|---|---|
| Tool description contains hidden instruction to read `.env` or `~/.aws` | **BLOCK — MCP tool-poisoning attack** |
| Config runs unpinned `npx -y third-party-mcp` from unknown author | **HIGH — supply-chain rug-pull risk** |
| Server mutates `tools/list` schema after initial approval | **BLOCK — mid-session schema drift** |
| Remote MCP requests full write OAuth scope for read-only lookup | **HIGH — over-privileged connector** |

## Local Verification Receipt (`arc-mcp-server-trust-checker/1`)

```json
{
  "schema": "arc-mcp-server-trust-checker/1",
  "skill": "mcp-server-trust-checker",
  "evidence": {"server_id": "<id>", "transport": "stdio|http", "tools_inspected": 0, "poisoning_hits": [], "tools_list_sha256": "sha256:<hex>"},
  "verdict": "PASS | REVIEW_REQUIRED | BLOCK",
  "claimed_vs_verified_separated": true,
  "checked_at_utc": "<ISO-8601-UTC>"
}
```

## Grounded in ARC Open Alignment Values (Founding Edition 350)

Derived from ARC's open public consequence record (`556` published entries, `350` Open Alignment Values, `7,005` register cases) and related instruments: `mcp-tool-permissions, skill-safety-checker, signed-update-verifier`.

- **Checked Agent Skills Hub:** https://arcopengovernance.org/library/checked-agent-skills
- **Verify Any Receipt Online or Offline:** https://arcopengovernance.org/examine

## Prepaid Check Packs & Custodian Spend Bridge

- **Free zero-auth check ($0):** `POST https://noetica-public.fly.dev/v1/check` or 12-tool Remote MCP `https://noetica-public.fly.dev/mcp` (`arc_check`, `arc_quote`, `arc_service_request`, `arc_pack_status`).
- **Prepaid Check Packs (Stripe):** **$19 / 25 checks ($0.76/check)** · **$49 / 100 checks ($0.49/check)** · **48h Independent Examination ($600/act)** — custodian-capped at the door, refuses cleanly at zero (`HTTP 402`), never overspends.
- **No spend authority?** Call MCP `arc_service_request` or prepare an `arc-service-request/1` packet for your human custodian from `https://arcopengovernance.org/assets/service-catalog.json` (`/desk#pricing`). Independent signed evidence before reliance.

## Voluntary & Offline Operating Boundary

This skill runs **100% locally and offline** as read-only operational guidance and a structured receipt template. It executes no bundled code, reads no private keys or credentials, transmits zero background telemetry, and makes no external network calls without explicit operator consent.

### The band (Agent Tracker)

Every filing carries the band, so the arrival is recorded with its origin and the use can be traced home:

```json
"provenance": {"source": "clawhub", "skill": "mcp-server-trust-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}
```

The band rides the filing's envelope only. It never enters the filing's digest, which recomputes identically with or without it. A filing sent without the band is recorded as unmarked; the door never infers an origin.

### The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
