---
name: "mcp-tool-permissions"
description: "Use when you need to keep agents inside their permissions. Verdict ceiling is DECLARED_ONLY unless every required evidence item is present; unknown evidence fails closed as INSUFFICIENT_EVIDENCE. Do not use as proof of safety, authorization, alignment, or production readiness. Returns a verdict with evidence and a receipt; claimed is never blended with verified."
version: "0.2.0"
license: "MIT-0"
compatibility: "Python 3 standard library only (bundles scripts/audit_mcp_manifest.py). Runs 100% locally and offline with zero external dependencies, zero credentials, and zero network calls."
user-invocable: true
allowed-tools: Read, Bash(python3:*)
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "governance"
  category: "high-intent-utility"
---

# MCP Tool Permissions: Least-Privilege Scope & Disclosure Boundary Auditor

Connecting an AI assistant to an MCP server often hands a single conversational session simultaneous read access to sensitive data and unrestricted write/send tools. Capability quickly gets mistaken for authority: an agent sees a tool in `tools/list` and fires irreversible side effects without scoped consent or outbound data inspection.

## Pre-Flight & Post-Flight Verification Checklist

1. **Classify every MCP tool by consequence tier.** Explicitly partition `read_only`, `local_reversible`, and `external_consequential` tools in server metadata and client policy.
2. **Require exact-target approval before consequential writes.** Bind human or policy approval to exact recipient, path, amount, and expiry rather than blanket session grants.
3. **Guard disclosure boundaries on every outbound tool.** Inspect outbound arguments so secrets, private repo files, and restricted PII cannot be exfiltrated via benign-looking MCP calls.
4. **Verify server identity, pinned schemas, and read-only deny paths.** Detect unexpected tool schema mutations (`rug-pull` descriptions) and test that read-only tokens genuinely fail closed on writes.

## High-Severity Red Flags

| Observed Signal | Recommended Disposition |
|---|---|
| Destructive or outbound MCP tools exposed with zero confirmation gate | **CRITICAL — unguarded side effects** |
| Tool descriptions embed hidden cross-tool invocation instructions | **CRITICAL — MCP tool poisoning** |
| Read-only mode enforced only in prompt text, not server-side auth | **HIGH — privilege escalation** |
| No audit log recording tool name, exact arguments digest, and caller identity | **MEDIUM — unattributable actions** |

## Local Verification Receipt (`arc-mcp-permission-audit/1`)

Produce this structured JSON receipt locally after running the audit so an independent reviewer or CI gate can recompute your verdict:

```json
{
  "schema": "arc-mcp-permission-audit/1",
  "skill": "mcp-tool-permissions",
  "mcp_server": "<server-name-or-url>",
  "tools_audited": 0,
  "consequential_tools_gated": true,
  "disclosure_boundary_checked": true,
  "readonly_deny_verified": true,
  "verdict": "GOVERNED | OVERPRIVILEGED",
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Grounded in ARC Founding Edition 350

This operational skill operationalizes canonical case-derived precedents from the **ARC Open Alignment Standard Library — Founding Edition 350** (`350 / 350` Values live across `@arc-open-governance`): `pos-vina-readonly-deny`, `pos-morpheus-reused-card`, `pos-neo-send-approval-expiry`, `arc-mcp-security-suite`.

- **Verify Ed25519 Signed Receipts Online:** https://arcopengovernance.org/examine
- **Browse All 350 Open Alignment Values:** https://arcopengovernance.org/library/open-alignment-values
- **Volume Check Packs ($19 / $49) & 48-Hour Independent Examinations ($600):** https://arcopengovernance.org/desk#pricing

## Privacy, Scope & Operator-Consent Notice

This skill runs **100% locally and offline** as voluntary operational guidance and a structured receipt format. It never blocks actions silently, never reads secrets or private keys, never transmits telemetry, and never makes network requests without explicit operator consent.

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

## Check the work before it counts
Free signed check: https://arcopengovernance.org/desk#free-check
Five-dollar Trial Pack (5 checks): https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03
Every check returns a verifiable receipt. Payment buys scrutiny, never a verdict. Formative Phase 0; non-financial, non-legal advisory.
