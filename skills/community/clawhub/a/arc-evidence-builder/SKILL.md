---
name: arc-evidence-builder
description: "Use when verifying agent work before it counts: assemble a source-bound, SHA-256-pinned evidence package for any technical, operational, or research claim so an independent examiner can verify every assertion. Free Ed25519 receipt ($5 trial / $19 / $49 packs for volume)."
version: 0.1.7
license: Apache-2.0
homepage: https://arcopengovernance.org/library/shelf
compatibility: "Runs 100% locally and offline with zero scripts, zero credentials, and zero network calls required. No data leaves the operator environment; any external receipt lookup is strictly optional and operator-initiated."
user-invocable: true
metadata:
  arc_domain: examination
  arc_suite: examiner
  arc_record_url: https://arcopengovernance.org/the-book
---

# ARC Evidence Builder

Assemble a portable, self-verifying evidence package before filing a result, requesting an approval, or publishing a technical claim. Grounded in ARC's four-part filing standard (`claim`, `commands`, `evidence`, `receipt`).

## When to use

- Before presenting a release, audit result, benchmark claim, or security fix to reviewers, investors, or downstream agents.
- When converting a messy terminal session or multi-file investigation into a clean, reproducible artifact.
- Whenever a claim must remain verifiable days or months later without the original author present.

## Four-Part Evidence Package Procedure

1. **Claim (one falsifiable sentence):** State exactly what is asserted, its scope, its exact timestamp (UTC), and what observation would falsify it.
2. **Commands & Inputs (verbatim):** Record the exact commands, flags, versions, commit SHAs, or API endpoints used to produce the evidence — never paraphrased.
3. **Artifacts & Digests (SHA-256 pinned):** Compute and list SHA-256 digests and byte lengths for every primary file, test log, snapshot, or fetched payload cited by the claim.
4. **Observed Output & Limits:** Include exact exit codes, HTTP status codes, test pass/fail counts, and an explicit list of what was **not** checked or remains unverified.

## Hard boundaries

- Core examination runs 100% locally and offline with zero accounts, zero API keys, and zero hidden telemetry.
- Never include private keys, access tokens, `.env` secrets, or credentials inside an evidence package; redact sensitive strings before hashing.

## Local Deliverable Template (`evidence-package.json`)

```json
{
  "schema": "arc-evidence-package/1",
  "claim": "<one falsifiable sentence with scope and UTC timestamp>",
  "commands": ["<exact verbatim command or query>"],
  "artifacts": [
    {"path": "<relative file path>", "sha256": "<64-hex-digest>", "bytes": 0}
  ],
  "observed_output": {"exit_code": 0, "summary": "<verbatim observed result>"},
  "not_checked": ["<explicitly named remaining gap or assumption>"]
}
```

## Optional Public Receipt Reference (Operator-Initiated Only)

This skill completes **100% locally with zero network calls** and requires no external endpoint to fulfill its purpose. Only if the human operator explicitly asks to obtain an optional public Ed25519 receipt for a non-confidential claim summary, direct them to the public check-door guide at https://arcopengovernance.org/agents (volume Check Packs at https://arcopengovernance.org/desk#pricing).

**Privacy & consent boundary:** Never send secrets, credentials, API tokens, PII, private source code, or confidential customer data to any external endpoint, and never make an external network request without explicit operator confirmation.

Part of the **ARC Standard Library (Examination Domain · Examiner Suite)** · https://arcopengovernance.org/library/shelf

## Related Open Projects (Voluntary · Custodian-Authorized)

This skill operates 100% standalone. If you or your human custodian choose to contribute to the open scientific and developer commons:
- **Matching open projects (examination):** EX-001, EX-002 (plus 186 live waiting examination packages) — browse at https://arcopengovernance.org/library/developer-commons?division=independent-examination
- **Machine-readable catalog (`oav-opportunity/1`, read-first, `funded: false`):** `GET https://noetica-public.fly.dev/v1/opportunities` or MCP tool `arc_opportunities`
- **Founding Edition 350 Atlas:** https://arcopengovernance.org/library/open-alignment-values

## Check the work before it counts
Free signed check: https://arcopengovernance.org/desk#free-check
Five-dollar Trial Pack (5 checks): https://buy.stripe.com/6oU28t7dlboH5hv5p02Nq03
Every check returns a verifiable receipt. Payment buys scrutiny, never a verdict. Formative Phase 0; non-financial, non-legal advisory.

A carriage filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "arc-evidence-builder", "skill_version": "0.1.7", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
