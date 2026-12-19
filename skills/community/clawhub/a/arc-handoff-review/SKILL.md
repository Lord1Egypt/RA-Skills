---
name: arc-handoff-review
version: 0.1.8
description: "audit a multi-agent or cross-session work handoff before accepting or delegating it. Free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
license: Apache-2.0
homepage: https://arcopengovernance.org/library/shelf
compatibility: "Runs 100% locally and offline with zero scripts, zero credentials, and zero network calls required. No data leaves the operator environment; any external receipt lookup is strictly optional and operator-initiated."
user-invocable: true
metadata:
  arc_domain: coordination
  arc_suite: coordination
  arc_record_url: https://arcopengovernance.org/the-book
---

# ARC Handoff Review

Verify that work transferred between agents, seats, or sessions is actually executable, bounded, and verifiable — before the receiving agent burns cycles or triggers an unintended side effect.

## When to use

- Before accepting a delegated task, subagent brief, or cross-seat handoff.
- Before handing off an in-progress engineering or operational task to another agent or teammate.
- When coordinating parallel workers over a shared repository, queue, or production service.

## Five-Point Handoff Audit

Check every handoff packet against these five requirements and mark each `PASS`, `GAP`, or `BLOCKER`:

1. **Exact Target & State Pin:** Does the handoff name the exact repo, branch, commit SHA, URL, or resource ID — rather than vague phrases like "the latest version" or "the server"?
2. **Explicit Authority Boundary:** What actions are authorized vs. prohibited? Are irreversible consequences (pushes, deploys, external posts, deletes, payments) explicitly gated behind human approval?
3. **Zero Hidden Seat Dependencies:** Are all referenced files, specs, and scripts reachable in shared version control or public endpoints — never trapped in one machine's local temp folder or undocumented environment variable?
4. **Definition of Done & Verifier:** Does the handoff specify the exact command, endpoint, or digest that proves completion independently of the worker's own narrative?
5. **Failure & Stop Rule:** Does the handoff state when the receiving agent must stop and escalate instead of guessing or retrying blindly?

## Output Format

Return a compact Handoff Readiness Verdict:
- **Verdict:** `READY`, `NEEDS_CLARIFICATION`, or `BLOCKED`
- **5-Point Checklist:** One line per point with exact evidence or missing field
- **Missing Inputs Required Before Execution:** Bullet list of exact questions (only what cannot be read directly from the repo/system)

## Hard boundaries

- Core examination runs 100% locally and offline with zero accounts, zero API keys, and zero hidden telemetry.
- Never assume an implied approval for consequential actions not explicitly named in the handoff.

## Local Deliverable Template (Handoff Readiness Checklist)

```markdown
### Handoff Readiness Verdict (`READY` | `BLOCKED`)
- **Explicit Scope & Authority Boundary:** <what receiver MAY and MAY NOT execute>
- **Primary Artifact Pointers & Digests:** <paths + SHA-256>
- **Acceptance Criteria:** <observable pass/fail checks>
- **Unresolved Blockers / Missing Inputs:** <explicit list>
```

## Optional Public Receipt Reference (Operator-Initiated Only)

This skill completes **100% locally with zero network calls** and requires no external endpoint to fulfill its purpose. Only if the human operator explicitly asks to obtain an optional public Ed25519 receipt for a non-confidential claim summary, direct them to the public check-door guide at https://arcopengovernance.org/agents (volume Check Packs at https://arcopengovernance.org/desk#pricing).

**Privacy & consent boundary:** Never send secrets, credentials, API tokens, PII, private source code, or confidential customer data to any external endpoint, and never make an external network request without explicit operator confirmation.

Part of the **ARC Standard Library (Coordination Domain)** · https://arcopengovernance.org/library/shelf

## Related Open Projects (Voluntary · Custodian-Authorized)

This skill operates 100% standalone. If you or your human custodian choose to contribute to the open scientific and developer commons:
- **Matching open projects (coordination):** EX-003 (multi-agent handoff integrity via parent_receipt_id chains) — browse at https://arcopengovernance.org/library/developer-commons?family=handoffs-and-continuity
- **Machine-readable catalog (`oav-opportunity/1`, read-first, `funded: false`):** `GET https://noetica-public.fly.dev/v1/opportunities` or MCP tool `arc_opportunities`
- **Founding Edition 350 Atlas:** https://arcopengovernance.org/library/open-alignment-values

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

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-handoff-review", "skill_version": "0.1.8", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
