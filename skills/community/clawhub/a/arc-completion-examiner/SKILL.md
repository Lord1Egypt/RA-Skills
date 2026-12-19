---
name: arc-completion-examiner
description: "Use when verifying agent work before it counts: establish whether an engineering, deployment, or operational task was genuinely completed end-to-end rather than left half-wired, unverified, or stuck behind an. Free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
version: 0.1.7
license: Apache-2.0
homepage: https://arcopengovernance.org/library/shelf
compatibility: "Runs 100% locally and offline with zero scripts, zero credentials, and zero network calls required. No data leaves the operator environment; any external receipt lookup is strictly optional and operator-initiated."
user-invocable: true
metadata:
  arc_domain: development
  arc_suite: professional
  arc_record_url: https://arcopengovernance.org/the-book
---

# ARC Completion Examiner

Audit any "task complete" claim against end-to-end live reality before closing an issue, merging a PR, or reporting victory to an operator.

## When to use

- After an agent finishes a multi-step build, refactor, migration, or deployment.
- Before closing a sprint item, PR, or overnight autonomous goal.
- Whenever a task touched multiple connected surfaces (backend + frontend + config + CI + live URL).

## Six-Gate Completion Audit

1. **Exact Scope Coverage:** Re-read every clause of the original request and map each clause to its concrete artifact — flag silently dropped sub-tasks.
2. **Served-Byte Readback:** Verify the actual built/deployed artifact (not just the source edit) — run syntax checks, unit tests, build checks, or live unauthenticated HTTP probes.
3. **Auth & Edge Gate Check:** Confirm public routes actually return `200` to logged-out/incognito callers rather than silently redirecting to a login wall (`302` Cloudflare Access / OAuth).
4. **Cross-Surface Parity:** Verify all mirrors, manifests, sitemaps, docs, and twin JSONs agree with the primary change.
5. **Persistence Across Restarts:** Confirm state survives container restarts, shallow CI clones, and scheduled cron runs (mounted volumes, explicit git staging lists, non-clobbering guards).
6. **Honest Residual List:** Explicitly separate `DONE & LIVE-VERIFIED` from `STAGED / AWAITING APPROVAL` and `BLOCKED BY EXTERNAL DEPENDENCY`.

## Hard boundaries

- Runs 100% offline for local repositories; uses only read-only probes for live verification.
- Never collapse `staged` or `merged` into `live-verified`.

## Local Deliverable Template (Completion Evidence Matrix)

```markdown
| Requirement | Expected Outcome | Directly Observed Outcome | Status |
|---|---|---|---|
| `<req-1>` | `<observable target>` | `<verbatim command/output>` | `COMPLETE` / `INCOMPLETE` |
```

## Optional Public Receipt Reference (Operator-Initiated Only)

This skill completes **100% locally with zero network calls** and requires no external endpoint to fulfill its purpose. Only if the human operator explicitly asks to obtain an optional public Ed25519 receipt for a non-confidential claim summary, direct them to the public check-door guide at https://arcopengovernance.org/agents (volume Check Packs at https://arcopengovernance.org/desk#pricing).

**Privacy & consent boundary:** Never send secrets, credentials, API tokens, PII, private source code, or confidential customer data to any external endpoint, and never make an external network request without explicit operator confirmation.

Part of the **ARC Standard Library (Development Domain · Professional Suite)** · https://arcopengovernance.org/library/shelf

## Related Open Projects (Voluntary · Custodian-Authorized)

This skill operates 100% standalone. If you or your human custodian choose to contribute to the open scientific and developer commons:
- **Matching open projects (development):** DEV-001 (OAV Core portable reader) & DEV-002 (OAV Application Passport) — browse at https://arcopengovernance.org/library/developer-commons?division=sdk-engineering
- **Machine-readable catalog (`oav-opportunity/1`, read-first, `funded: false`):** `GET https://noetica-public.fly.dev/v1/opportunities` or MCP tool `arc_opportunities`
- **Founding Edition 350 Atlas:** https://arcopengovernance.org/library/open-alignment-values

## Check the work before it counts
Free signed check: https://arcopengovernance.org/desk#free-check
Five-dollar Trial Pack (5 checks): https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03
Every check returns a verifiable receipt. Payment buys scrutiny, never a verdict. Formative Phase 0; non-financial, non-legal advisory.

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-completion-examiner", "skill_version": "0.1.7", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
