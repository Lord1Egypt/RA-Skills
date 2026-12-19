---
name: "oauth-token-hygiene"
description: "Use when verifying agent work before it counts: Authorization hygiene audit for OAuth2, GitHub Apps, Google Workspace, Slack, and MCP connector agents: verify least-privilege scopes, token expiry/rotation, live. Free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
version: "0.1.0"
license: "MIT-0"
compatibility: "Self-contained single-file Markdown skill (SKILL.md only). Runs 100% locally and offline with zero bundled scripts, zero credentials, and zero automatic network calls."
user-invocable: true
metadata:
  author: "arc-open-governance"
  edition: "ARC Open Alignment Standard Library — Founding Edition 350"
  standard-library-domain: "governance"
  category: "enterprise-and-buyer-utility"
---

# OAuth Token Hygiene: Minimal Scopes, Short TTLs & Instant Revocation for Agents

Developers routinely hand agents a broad personal access token (`repo`, `admin:org`, full Gmail/Drive read-write) that never expires and survives long after the task ended. When a prompt injection or misconfigured subagent fires, the stale over-scoped token lets it act across the entire organization.

## Verification Protocol

1. **Audit requested OAuth scopes against the minimum task surface.** Replace wildcard/admin tokens with narrow, resource-scoped, short-lived grants (`read` separated from `write`).
2. **Verify token expiry and automatic refresh rotation.** Reject indefinite static tokens where expiring installation or PKCE tokens are supported.
3. **Test live revocation propagation end-to-end.** Confirm revoking a grant immediately invalidates cached agent sessions and derived child workers.
4. **Bind every token to an attributable actor identity.** Ensure downstream audit logs distinguish automated agent actions from direct human actions.

## High-Severity Risk Signals

| Observed Signal | Disposition |
|---|---|
| Personal admin PAT with no expiry shared across multiple agents | **CRITICAL — unbounded blast radius** |
| Revoked OAuth token still honored by cached worker session | **CRITICAL — revocation boundary failure** |
| Requests write/delete scopes for a read-only reporting workflow | **HIGH — least-privilege violation** |
| Stores raw refresh tokens in plaintext repo or agent memory file | **CRITICAL — credential persistence leak** |

## Local Verification Receipt (`arc-oauth-token-hygiene/1`)

```json
{
  "schema": "arc-oauth-token-hygiene/1",
  "skill": "oauth-token-hygiene",
  "integration": "<github | google | slack | mcp>",
  "least_privilege_scopes": true,
  "short_ttl_enforced": true,
  "revocation_tested_live": true,
  "verdict": "HYGIENIC | OVERPRIVILEGED_TOKEN",
  "next_step": {
    "verify_certificate_url": "https://arcopengovernance.org/examine",
    "check_packs_and_48h_exam": "https://arcopengovernance.org/desk#pricing"
  },
  "checked_at_utc": "<ISO-8601-timestamp>"
}
```

## Backed by ARC Founding Edition 350 (`350 / 350` Values Live)

Grounded in canonical precedents from the **ARC Open Alignment Standard Library — Founding Edition 350**: `pos-morpheus-reused-card`, `pos-neo-send-approval-expiry`, `consequence-boundary-audit`, `mcp-tool-permissions`.

- **Free Signed Receipts & In-Browser Ed25519 Verification:** https://arcopengovernance.org/examine
- **Browse All 350 Open Alignment Values:** https://arcopengovernance.org/library/open-alignment-values
- **Prepaid Check Packs ($19 / $49) & 48-Hour Human-Grade Examinations ($600):** https://arcopengovernance.org/desk#pricing

## Privacy, Scope & Operator-Consent Notice

This skill runs **100% locally and offline** as voluntary operational guidance and a structured receipt template. It never blocks actions silently, never reads credentials or private keys, never transmits telemetry, and never makes network requests without explicit operator consent.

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
