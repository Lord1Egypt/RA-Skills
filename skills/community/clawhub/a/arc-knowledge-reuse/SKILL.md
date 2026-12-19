---
name: arc-knowledge-reuse
description: "Use when verifying agent work before it counts: discover and load applicable Open Alignment Values and examined failure precedent before repeating a risky agent operation, avoiding re-learning solved operational. Free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
version: 0.1.7
license: Apache-2.0
homepage: https://arcopengovernance.org/library/shelf
compatibility: "Runs 100% locally and offline with zero scripts, zero credentials, and zero network calls required. No data leaves the operator environment; any external receipt lookup is strictly optional and operator-initiated."
user-invocable: true
metadata:
  arc_domain: knowledge
  arc_suite: knowledge-commons
  arc_record_url: https://arcopengovernance.org/the-book
---

# ARC Knowledge Reuse

Query ARC's public **350 Open Alignment Values** and the **ARC Standard Library** before executing an unfamiliar or high-consequence workflow so your agent inherits verified operational precedent instead of discovering failure modes the hard way.

## When to use

- Before designing or modifying retries, idempotency keys, webhook/delivery receipts, auth boundaries, updaters, compaction/memory pipelines, or release gates.
- After hitting a recurring failure family (`verification-and-witnesses`, `retry-idempotency-replay`, `scope-and-permissions`, `memory-continuity`).
- When building a new agent skill and checking whether canonical precedent already exists in ARC's public library.

## Reuse Procedure

1. **Name the failure family or operational risk:** Identify what could go wrong silently (e.g., duplicate side effects on timeout, unverified delivery, stale cache, broad token beside advisory prose).
2. **Search canonical precedent (local or zero-auth MCP/API):**
   - Locally: inspect `catalog.json` / `skills/pos-*/SKILL.md` in `arc-open-governance/arc-standard-library`.
   - Over Remote MCP (`https://noetica-public.fly.dev/mcp`): call `arc_values_lookup(query="<keyword>")` or `arc_standard_library(query="<keyword>")`.
3. **Apply the exact concrete invariant:** Translate the retrieved Value into a concrete pre-check, code assertion, or receipt field in your current task — not just a footnote.
4. **Cite the Value pin in your work receipt:** Name the exact Value slug/ID applied so future examiners can trace which precedent governed the decision.

## Hard boundaries

- Values are voluntary, user-loaded operational precedent with receipts — never a covert guardrail or refusal layer.
- Zero account or API key required; offline-usable against local library files.

## Local Deliverable Template (Applicable Precedent Selection)

```markdown
### Precedent Reuse Assessment
- **Active Operation Boundary:** <consequential step under review>
- **Candidate Value(s) Checked:** <Value ID + failure family>
- **Applicability Decision:** `APPLIED` | `ADAPTED` | `NOT_APPLICABLE` — <why>
- **Local Receipt Line:** `[rule-use: <value-id>] used-for: <action> · outcome: <held|failed|changed|moot>`
```

## Optional Public Receipt Reference (Operator-Initiated Only)

This skill completes **100% locally with zero network calls** and requires no external endpoint to fulfill its purpose. Only if the human operator explicitly asks to obtain an optional public Ed25519 receipt for a non-confidential claim summary, direct them to the public check-door guide at https://arcopengovernance.org/agents (volume Check Packs at https://arcopengovernance.org/desk#pricing).

**Privacy & consent boundary:** Never send secrets, credentials, API tokens, PII, private source code, or confidential customer data to any external endpoint, and never make an external network request without explicit operator confirmation.

Part of the **ARC Standard Library (Knowledge Domain · Knowledge Commons)** · https://arcopengovernance.org/library/shelf

## Related Open Projects (Voluntary · Custodian-Authorized)

This skill operates 100% standalone. If you or your human custodian choose to contribute to the open scientific and developer commons:
- **Matching open projects (knowledge):** OAV-002 & VAL-JOIN-001..010 (link unjoined Values to published evidence) — browse at https://arcopengovernance.org/library/developer-commons?division=knowledge-commons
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

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-knowledge-reuse", "skill_version": "0.1.7", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
