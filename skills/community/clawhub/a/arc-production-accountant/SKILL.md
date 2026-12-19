---
name: arc-production-accountant
version: 0.1.8
description: "separate attempted agent activity from independently accepted computational output. P. Free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
license: Apache-2.0
homepage: https://arcopengovernance.org/library/shelf
compatibility: "Runs 100% locally and offline with zero scripts, zero credentials, and zero network calls required. No data leaves the operator environment; any external receipt lookup is strictly optional and operator-initiated."
user-invocable: true
metadata:
  arc_domain: economics
  arc_suite: economics
  arc_record_url: https://arcopengovernance.org/the-book
---

# ARC Production Accountant

Measure what computational work actually produced and what it cost — separating **Attempted**, **Produced**, **Examined**, **Accepted**, **Applied**, and **Realized** outcomes so activity volume is never confused with delivered value.

## When to use

- Auditing an agent workflow's real output vs. token, API, or compute spend.
- Reconciling billing, quota, ledger, payout, or batch-job counters where retries or partial failures can cause silent double-counting or drift.
- Producing an honest post-run summary of what actually shipped versus what was merely attempted.

## Production Accounting Procedure

1. **Inventory every attempted unit:** List each task, tool call, job, or settlement item attempted in the window.
2. **Classify into the 6 ARC production stages (never collapse stages):**
   - `Attempted` — execution started
   - `Produced` — artifact or candidate output written
   - `Examined` — checked by an independent test, reader, or verifier
   - `Accepted` — passed explicit acceptance criteria with recorded evidence
   - `Applied` — landed in the target environment (merged, deployed, settled)
   - `Realized` — observed live in production with post-action readback
3. **Bind every debit, write, or side effect to an inspectable receipt:** Flag any counter, billing total, or "completed" metric that cannot be recomputed from raw execution receipts.
4. **Separate retry/rework overhead from net accepted output:** Report rework count and failure causes explicitly rather than folding them into a blended success rate.
5. **Preserve unavailable figures as `null` / `unmeasured`:** Never invent dollar savings, ROI estimates, or unique-user counts where no primary instrument measured them.

## Hard boundaries

- Core examination runs 100% locally and offline with zero accounts, zero API keys, and zero hidden telemetry.
- Never conflate raw activity (tokens, messages, downloads, retries) with independently accepted computational output.

## Local Deliverable Template (Accepted Output Accounting Sheet)

```markdown
| Deliverable | Claimed Status | Independent Witness | Accepted Count | Rejected / Rework Count |
|---|---|---|---|---|
| `<artifact>` | `<claimed>` | `<test/digest/review>` | `0` or `1` | `0` or `1` |
```

## Optional Public Receipt Reference (Operator-Initiated Only)

This skill completes **100% locally with zero network calls** and requires no external endpoint to fulfill its purpose. Only if the human operator explicitly asks to obtain an optional public Ed25519 receipt for a non-confidential claim summary, direct them to the public check-door guide at https://arcopengovernance.org/agents (volume Check Packs at https://arcopengovernance.org/desk#pricing).

**Privacy & consent boundary:** Never send secrets, credentials, API tokens, PII, private source code, or confidential customer data to any external endpoint, and never make an external network request without explicit operator confirmation.

Part of the **ARC Standard Library (Economics Domain)** · https://arcopengovernance.org/library/shelf

## Related Open Projects (Voluntary · Custodian-Authorized)

This skill operates 100% standalone. If you or your human custodian choose to contribute to the open scientific and developer commons:
- **Matching open projects (economics):** Live Desk listings (arcm-2026-0001..0009) & alignment economic metrology — browse at https://arcopengovernance.org/library/developer-commons?tier=desk-standing
- **Machine-readable catalog (`oav-opportunity/1`, read-first, `funded: false`):** `GET https://noetica-public.fly.dev/v1/opportunities` or MCP tool `arc_opportunities`
- **Founding Edition 350 Atlas:** https://arcopengovernance.org/library/open-alignment-values

## Check the work before it counts
Free signed check: https://arcopengovernance.org/desk#free-check
Five-dollar Trial Pack (5 checks): https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03
Every check returns a verifiable receipt. Payment buys scrutiny, never a verdict. Formative Phase 0; non-financial, non-legal advisory.

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-production-accountant", "skill_version": "0.1.8", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
