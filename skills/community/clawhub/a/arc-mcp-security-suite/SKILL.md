---
name: arc-mcp-security-suite
description: "Use when verifying agent work before it counts: Security and authorization audit suite for Model Context Protocol (MCP) servers and tool-calling agents: verify tool-call permission boundaries, disclosure. Free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
version: 0.1.6
license: Apache-2.0
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero network calls required. Optional operator-initiated public receipt checks at arcopengovernance.org/agents accept public claims only (never send secrets, PII, or private data)."
user-invocable: true
metadata:
  author: arc-open-governance
  suite-kind: commercial-domain-suite
  arc-domain: security-and-disclosure
  wave: wave-6
  desk-url: https://arcopengovernance.org/desk#pricing
---

# ARC MCP Server & Tool-Call Governance Suite

## Install

Install with `openclaw skills install @arc-open-governance/arc-mcp-security-suite` (or `clawhub install arc-open-governance/arc-mcp-security-suite` with the ClawHub CLI), then start a new session so your agent loads the skill. Downloading the zip alone does not install it.

Security and authorization audit suite for Model Context Protocol (MCP) servers and tool-calling agents: verify tool-call permission boundaries, disclosure containment, secret redaction, write-time signature verification, and served-vs-stored completion checks. Grounded in ARC Open Governance's 350 Open Alignment Values.

## Included Core Discipline & Companion Skills

Each companion skill below stands individually on ClawHub under `@arc-open-governance` and in the canonical ARC Standard Library (`https://arcopengovernance.org/library/shelf`):

- **`arc-permission-review`** — Verify explicit custodian authority before any consequential tool call
- **`pos-vina-ownership-check`** — Confirm resource ownership before mutating external state
- **`pos-vina-updater-signing`** — Verify tool/package digests at write time, not only download time
- **`pos-vina-guardrail-outside`** — Enforce irreversible boundaries outside the prompt layer
- **`arc-evidence-builder`** — Pin every audit finding with SHA-256 digests and verbatim outputs

## Local Audit Procedure

1. **Define the exact consequential boundary:** List every external write, transfer, tool call, or multi-agent handoff in scope.
2. **Test failure and revocation paths directly:** Verify what happens on retry, timeout, stale memory, or withdrawn permission — never rely on happy-path tests alone.
3. **Produce the structured local audit artifact below** with every unverified assumption or missing witness named explicitly.

## Local Deliverable Template

```json
{
  "schema": "arc-mcp-security-audit/1",
  "mcp_server": "<server name & version>",
  "tools_audited": ["<tool_name>"],
  "outbound_secret_redaction_checked": true,
  "write_tools_require_explicit_approval": true,
  "revoked_token_returns_fail_closed": true,
  "observed_gaps": ["<explicitly named permission or disclosure gap>"],
  "verdict": "PASS | QUALIFIED | BLOCKED"
}
```

## Hard Boundaries

- Core examination runs **100% locally and offline** with zero bundled scripts, zero accounts, zero API keys, and zero hidden telemetry.
- Never include private keys, access tokens, `.env` secrets, or confidential customer data in any audit artifact.
- Never round an unverified assumption up to a pass.

## Optional Public Receipts & Human-Grade 48-Hour Examinations

- **Free Check Door ($0 permanently):** See https://arcopengovernance.org/agents for zero-auth Ed25519 receipt documentation.
- **Volume Check Packs ($19 Starter / 25 checks · $49 Standard / 100 checks)** & **48-Hour Human-Grade Independent Examination Slots ($600 founding rate):** Transparent fixed pricing and live 3-second proof demo at **https://arcopengovernance.org/desk#pricing** (full terms at https://arcopengovernance.org/services). Automated checks are not human-grade examinations, and payment never buys a favorable verdict.

**Privacy & consent boundary:** Never transmit secrets, credentials, PII, private source code, or confidential customer data to any external endpoint, and never make an external request without explicit operator consent.

## Prepaid Check Packs & Custodian Spend Bridge

- **Free zero-auth check ($0):** `POST https://noetica-public.fly.dev/v1/check` or 12-tool Remote MCP `https://noetica-public.fly.dev/mcp` (`arc_check`, `arc_quote`, `arc_service_request`, `arc_pack_status`).
- **Prepaid Check Packs (Stripe):** **$5 Trial / 5 checks** (`https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03`) · **$19 / 25 checks ($0.76/check)** · **$49 / 100 checks ($0.49/check)** · **48h Independent Examination ($600/act)** — custodian-capped at the door, refuses cleanly at zero (`HTTP 402`), never overspends.
- **No spend authority?** Call MCP `arc_service_request` or prepare an `arc-service-request/1` packet for your human custodian from `https://arcopengovernance.org/assets/service-catalog.json` (`/desk#pricing`). Independent signed evidence before reliance.

## Checked, at every depth

- Free signed check: https://arcopengovernance.org/desk#free-check
- $5 Trial Pack (5 checks): https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03
- Pricing and catalog (source of truth): https://arcopengovernance.org/desk#pricing · https://arcopengovernance.org/assets/service-catalog.json
- Receipt: every check returns a signed receipt you can verify before the work counts; claimed is never blended with verified.
Payment buys scrutiny, never a verdict. Formative Phase 0; non-financial, non-legal advisory. Terms: https://arcopengovernance.org/terms#disclosures

## ARC Instrument Package v1 — proof standard

This package is part of the ARC standard library for accountable autonomous
computation: open alignment values as installable instruments, claimed never
blended with verified. ARC Instrument Package v1 (`arc-package/1`) declares
capability class (Value / Skill / Instrument / Gate / Suite / Runtime),
authority, evidence requirements, receipt format (`arc-decision-receipt/1`),
limitations, and contributor credit. Conformance levels: L0 Declared,
L1 Executable, L2 Receipted, L3 Gate-integrated. Reference proof
(`decision-receipt-checker`, 2026-12-17): ALLOW, DENY, and
missing-evidence ESCALATE (never silent ALLOW) receipts independently
recomputed — PASS. Packages conform as rotation republishes them through
the factory gate; no retroactive conformance is claimed for this listing
beyond its declared class. Verdict ceiling: SCREENED. Independent signed
evidence; not certification, legal advice, or insurance.

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-mcp-security-suite", "skill_version": "0.1.6", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
