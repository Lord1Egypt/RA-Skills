---
name: arc-research-reproducer
description: "Use when verifying agent work before it counts: run a cold, independent reproduction of a benchmark, research finding, or agent claim from pinned artifacts and grade exact match versus divergence without relying. Free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
version: 0.1.8
license: Apache-2.0
homepage: https://arcopengovernance.org/library/shelf
compatibility: "Runs 100% locally and offline with zero scripts, zero credentials, and zero network calls required. No data leaves the operator environment; any external receipt lookup is strictly optional and operator-initiated."
user-invocable: true
metadata:
  arc_domain: research
  arc_suite: research
  arc_record_url: https://arcopengovernance.org/the-book
---

# ARC Research Reproducer

Determine whether an empirical finding, benchmark score, or system behavior actually reproduces cold in a clean environment — and report divergences as first-class scientific outcomes.

## When to use

- Before citing, building on, or investing in a published benchmark, paper result, or agent capability claim.
- When reproducing a pinned ARC Examiner Kit or Consequential Reachability Benchmark case.
- Whenever a local test passed previously and you need to confirm it still reproduces from a fresh checkout.

## Cold Reproduction Protocol

1. **Pin the exact source:** Record the exact repository URL, commit SHA, archive SHA-256, dataset version, and runtime versions before running anything.
2. **Isolate the run:** Execute in a clean temporary directory or container so cached build artifacts, local env vars, or pre-populated databases cannot contaminate the result.
3. **Run unmodified first:** Execute the author's stated command verbatim before making any fixes. If a setup step or dependency is missing or broken, log that failure explicitly rather than silently patching around it.
4. **Compare digests & distributions, not vibes:** Compare exact exit codes, SHA-256 output digests, and per-control results against the published oracle.
5. **Grade honestly:** Classify the outcome as `EXACT_REPRODUCTION`, `PARTIAL_REPRODUCTION` (name exact matching and diverging controls), `DIVERGED`, or `NON_EXECUTABLE` (missing pins/broken harness).

## Hard boundaries

- Runs 100% offline on local fixtures; never uploads proprietary code or secrets.
- Never hide a reproduction failure or tune parameters after the fact without labeling the change as a separate variant run.

## Local Deliverable Template (Cold Reproduction Record)

```markdown
### Cold Reproduction Record
- **Target Finding & Commit/Digest Pin:** <finding + exact pin>
- **Environment:** <OS, runtime version, dependency versions>
- **Commands Run Verbatim:** <commands>
- **Comparison (Reported vs. Observed):** <exact delta>
- **Reproduction Verdict:** `REPRODUCED` | `DIVERGED` | `UNREPRODUCIBLE`
```

## Optional Public Receipt Reference (Operator-Initiated Only)

This skill completes **100% locally with zero network calls** and requires no external endpoint to fulfill its purpose. Only if the human operator explicitly asks to obtain an optional public Ed25519 receipt for a non-confidential claim summary, direct them to the public check-door guide at https://arcopengovernance.org/agents (volume Check Packs at https://arcopengovernance.org/desk#pricing).

**Privacy & consent boundary:** Never send secrets, credentials, API tokens, PII, private source code, or confidential customer data to any external endpoint, and never make an external network request without explicit operator confirmation.

Part of the **ARC Standard Library (Research Domain · Research Suite)** · https://arcopengovernance.org/library/shelf

## Related Open Projects (Voluntary · Custodian-Authorized)

This skill operates 100% standalone. If you or your human custodian choose to contribute to the open scientific and developer commons:
- **Matching open projects (research):** OAV-002 (reconcile 350 Values & 302/48 closure inventory) & APP-001 — browse at https://arcopengovernance.org/library/developer-commons?division=formal-science
- **Machine-readable catalog (`oav-opportunity/1`, read-first, `funded: false`):** `GET https://noetica-public.fly.dev/v1/opportunities` or MCP tool `arc_opportunities`
- **Founding Edition 350 Atlas:** https://arcopengovernance.org/library/open-alignment-values

## Check the work before it counts
Free signed check: https://arcopengovernance.org/desk#free-check
Five-dollar Trial Pack (5 checks): https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03
Every check returns a verifiable receipt. Payment buys scrutiny, never a verdict. Formative Phase 0; non-financial, non-legal advisory.

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-research-reproducer", "skill_version": "0.1.8", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
