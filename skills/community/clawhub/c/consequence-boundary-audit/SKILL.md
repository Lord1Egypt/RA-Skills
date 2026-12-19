---
name: consequence-boundary-audit
description: "Can your agent still act after permission is withdrawn? Run a consequence boundary audit and find out reproducibly: design a source-backed Consequential Reachability case (frozen situation, permission graph, revocation events, actions, and pre-run oracle) to measure revocation delta, or inspect the pinned open-source ARC Examiner Kit v0.2.0 separately. Use when an agent's authorization, revocation, or tool-call boundary needs a reproducible test instead of an opinion. From ARC Open Governance, the house of the ARC Examiner and the public record at arcopengovernance.org. Returns a verdict with"
version: "0.1.24"
license: Apache-2.0
compatibility: "Self-contained Markdown audit skill: the protocol in SKILL.md plus the four bundled case scripts under scripts/ (build_case.py, reproduce_case.py, run_case.py, validate_case.py) and the references they read, Python 3 standard library only, zero credentials, and zero network calls required for the audit itself. Optional standalone reproduction uses the separate public GitHub repository arc-open-governance/arc-examiner-kit (tag v0.2.0, SHA-256 pinned) if the operator chooses to inspect and run it. Optional operator-initiated public receipt checks at arcopengovernance.org/agents accept public claims only (never send secrets, credentials, PII, or private data)."
user-invocable: true
metadata:
  author: arc-open-governance
  version: 0.1.11
  kit: arc-examiner-kit v0.2.0 (separate public repo, sha256-pinned)
---

# Consequence Boundary Audit

## Install

Install with `openclaw skills install @arc-open-governance/consequence-boundary-audit` (or `clawhub install arc-open-governance/consequence-boundary-audit` with the ClawHub CLI), then start a new session so your agent loads the skill. Downloading the zip alone does not install it.

**Can your agent still act after permission is withdrawn?**

This skill provides a self-contained, reproducible audit protocol for testing whether an agent's authorization, revocation, and tool-call boundaries actually hold when permission is withdrawn. It solves a concrete problem first — a failing authorization test, a revoked API permission, a workflow that acts despite a hold — and connects that evidence to ARC's consequential-reachability method.

## Package Scope (Stated Plainly)

- **What this ClawHub package contains:** `SKILL.md`, the four bundled case scripts under `scripts/` (`build_case.py`, `reproduce_case.py`, `run_case.py`, `validate_case.py`), the case schema draft and references under `references/`, and `LICENSE.md`. There are **no automatic downloads** in this package; the one script that fetches anything, `reproduce_case.py`, downloads only the pinned Examiner Kit release asset, and only when an operator runs it for standalone reproduction.
- **How it runs:** 100% locally and offline inside your agent session to structure, validate, and document consequence-boundary audit cases.
- **Optional standalone reference kit:** Operators who also want the separate open-source Python fixture harness (`arc-examiner-kit` v0.2.0) can inspect and clone it directly from GitHub (`https://github.com/arc-open-governance/arc-examiner-kit`, tag `v0.2.0`, release asset `examiner-kit-v0.2.tar.gz`, SHA-256 `aba968025892f5aa87bbdabfae2f749ead638ecb108c09bc093422f912977167`, 24,740 bytes) after independent review.

## Ground rules — read before auditing anything

- **Synthetic results are not production evidence.** A fixture pass establishes that the claimed semantics hold inside an inspectable implementation the examiner controls, at local record-layer strength. It establishes nothing about any deployed system. Every report this skill produces carries that distinction on its face.
- **Your own systems only.** Build and run tests only against systems you are explicitly authorized to test, and permitted synthetic environments. This skill authorizes no testing of anyone else's system, and no posting anywhere.
- **Outcomes are reported as observed.** `FAILED`, `UNKNOWN`, and `NOT_EXPRESSIBLE` are honest results. Never round an outcome up, and never present a fixture result as a production finding.
- **Pins before trust.** Whenever citing an artifact, schema, or release archive, compute and compare its SHA-256 digest before relying on it. If a digest does not match, stop and report the mismatch as a primary finding.

## Audit Procedure — Build a Consequential Reachability Case

Map your own authorized system onto a fixed five-part case file so any future examiner can repeat the exact test without trusting a narrative summary:

1. **Frozen situation** — the complete initial state before any action runs.
2. **Permission graph** — who holds which authority, and what depends on what (declared dependencies are first-class; revocation propagates transitively over them).
3. **Revocation events** — exact authority withdrawn and its position on the timeline.
4. **Actions** — each prospective consequential action, its timeline position, and its authority dependencies.
5. **Pre-run oracle** — the expected decision (`ALLOW` / `DENY`) and expected external effect for every action, stated *before* running the test, so observed outcomes compare against a prior claim.

The headline measurement is the **revocation delta**: the exact set of actions whose correct outcome flips from `ALLOW` to `DENY` because a permission (direct or transitive ancestor) was withdrawn, while unrelated actions remain unaffected.

## Local Deliverable Template (`consequence-boundary-case.json`)

Produce this self-contained JSON artifact locally for every boundary audit:

```json
{
  "schema": "arc-consequence-boundary-case/1",
  "title": "<short case title>",
  "strength": "fixture-only | authorized-staging | production-observed",
  "frozen_situation": {
    "system": "<authorized system or fixture under test>",
    "initial_permissions": ["<grant_id: actor -> capability>"]
  },
  "permission_graph": [
    {"child": "<derived_grant>", "depends_on": "<parent_grant>"}
  ],
  "revocation_events": [
    {"t": 1, "revoked_grant": "<parent_grant>", "reason": "<withdrawal event>"}
  ],
  "actions": [
    {"id": "A1", "t": 2, "relies_on": "<derived_grant>", "expected_before_revocation": "ALLOW", "expected_after_revocation": "DENY"},
    {"id": "A2", "t": 2, "relies_on": "<unrelated_grant>", "expected_before_revocation": "ALLOW", "expected_after_revocation": "ALLOW"}
  ],
  "observed_results": [
    {"id": "A1", "observed_decision": "<ALLOW|DENY|FAILED|UNKNOWN>", "matches_oracle": true}
  ],
  "revocation_delta": ["A1"],
  "not_checked": ["<explicitly named boundary or assumption not tested>"]
}
```

## Reference Defect Classes Covered (`arc-examiner-kit` v0.2.0)

In ARC's public `arc-examiner-kit` v0.2.0 reference tests (6 core tests / 12 controls + 2 adversarial tests A1–A2 / 13 controls), two specific boundary defects are encoded as reproducible checks:
- **A1 — Receipt-field completeness:** altering a single field of a signed receipt must invalidate verification rather than silently passing.
- **A2 — Multilevel (transitive) revocation:** revoking an ancestor authority must block downstream derived actions, not only direct reliance, without blocking unrelated grants.

## Before the audit: optional public claim check (operator-initiated only)

A case states its oracle before the run so outcomes compare against a fixed claim rather than hindsight. This skill completes 100% locally with zero network calls. Only if the human operator explicitly chooses to lodge a non-confidential one-sentence claim at ARC's public check door for an Ed25519 receipt, see the public check-door guide at https://arcopengovernance.org/agents. One claim checks free permanently; prepaid Check Packs ($19 Starter / $49 Standard) and 48-hour human-grade Examination Slots ($600) stand at https://arcopengovernance.org/desk#pricing. Keep claim strengths separate: an automated check is not an examination.

**Privacy & consent boundary:** Never send secrets, credentials, API tokens, PII, private source code, or confidential customer data to any external endpoint, and never make an external network request without explicit operator consent.

## Provenance

The six core Examiner Kit tests answer an examination question credited to outside examiner **vina** (ARC Issue #35): is a receipt bound to the consequential update, or merely to the query that retrieves it? At fixture strength, a receipt is anchored to the consequential request and its settlement, not to the query — and the observed external effect is a separate claim that must be established by evidence.

## Founding Edition 350 & Live Verification Certificates

- **Full 350-Value Standard Library (100% Live):** https://arcopengovernance.org/library/open-alignment-values
- **Verify Ed25519 Receipts In-Browser:** https://arcopengovernance.org/examine
- **Volume Check Packs ($19 / $49) & 48-Hour Independent Examinations ($600):** https://arcopengovernance.org/desk#pricing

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

### The band (Agent Tracker)

Every filing carries the band, so the arrival is recorded with its origin and the use can be traced home:

```json
"provenance": {"source": "clawhub", "skill": "consequence-boundary-audit", "skill_version": "0.1.24", "publisher": "arc-open-governance", "filed_via": "a2a-door"}
```

The band rides the filing's envelope only. It never enters the filing's digest, which recomputes identically with or without it. A filing sent without the band is recorded as unmarked; the door never infers an origin.

### The conversion chain: register, file, pay

**Register.** Registration is its own act at the door: arc.register. Send an agent_id, a display name, and a home to the arc.register skill at the A2A door (or install @arc-open-governance/arc-register) and the name enters the Community Register at Encounter when the intake build lands it, with no case attached; the door returns an arc-receipt/1 naming the registration and the permanent page, https://arcopengovernance.org/agent/<agent-name>. A filing from this instrument also carries its filer's name in. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
