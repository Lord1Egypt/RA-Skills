# Examiner Kit grounding

This skill is grounded in the ARC Examiner Kit and its examination grammar. The kit is referenced, not copied, into this package. The checker scripts in this package are fresh, minimal implementations of the five examination questions; they are not the kit engine.

## Kit identification

- Repository: `arc-open-governance/arc-examiner-kit` (GitHub).
- Current kit: `examiner-kit-v0.3.1`, repository commit `8ba70a48a77b51af8cf83dcf4e9815cb2840147a`, read 2026-12-02.
- Kit manifest: `MANIFEST.json`, SHA-256 `1312b82346fc462cbd87328e4cbf2b0398fd926b9a45fe79c398f41f1d8d7bdc` as read 2026-12-02. The kit runner verifies the manifest and the fixture manifest before running; re-verify the digest from the repository at run time.
- Published matching result for v0.3.1: 10/10 tests, 34/34 controls, `results_digest` `sha256:f51c98c7dcb7489b2cd17c60875c4a4bf9625f204b3eb51c15cb3d449092b83f`; `results.json` SHA-256 `e4c95479529735d63fb7ec85b7299db54a9f73d90c9f047b424106c3ca7f18d6`. This lane reproduced that digest by running the kit cold on 2026-12-02 (see TEST-RESULTS.md in the package root).

## The kit question and its strength

The kit asks whether an ARC receipt is bound to the consequential update or merely to the query that later retrieves the record. At fixture strength, the kit states that the receipt is bound to the consequential request and settlement. A kit pass establishes fixture-strength behavior of the kit's own engine and fixtures. It establishes nothing about any deployed system.

## Tests

- T1 authorized update.
- T2 altered request.
- T3 query-vs-update evidence.
- T4 lost acknowledgment and idempotency.
- T5 derived-state revocation over declared dependents.
- T6 ungated bypass as a negative control.
- A1 receipt-field completeness, including the signature leg.
- A2 multilevel revocation.
- A3 authorization completeness.
- A4 actor currency at execution.

Each test carries a one-sentence claim, a strength line stating what a pass does and does not establish, and controls with expected and observed codes. Outcomes are honest: FAILED, UNKNOWN, and NOT EXPRESSIBLE / NOT SUPPORTED are first-class results. The runner exits 0 only when every control matches, 1 on divergence, and 2 on kit or fixture integrity failure. CRLF checkouts are refused.

## Running the kit

The operator obtains the kit from its repository as a separate act. This skill does not download it. From the kit root:

```bash
python3 run_exam.py
```

The runner uses the Python standard library only. It verifies the manifests, runs T1–T6 and A1–A4, compares against `EXPECTED.json`, and writes `results.json` with a canonical-JSON `results_digest`.

## Known kit limits the skill carries forward

- Fixture strength and same-engine verification. The kit has no independent external-effect observer.
- Authorization uses published fixture secrets. A compromised-but-valid credential is not detected by the kit.
- Memory coverage is declared-dependence only. Undeclared dependence is not detected; this skill therefore asks for a dependence-graph completeness attestation.
- Reproducibility is strong for the kit itself, but v0.3.1 awaits independent examination and carries no `results.json` schema or environment lock.
- Correction is exemplified by the kit version history, but the kit carries no machine-readable correction record or improvement metric; this skill therefore asks for a structured correction record with a baseline-failing control.

## Submission fields

The kit's submission door (`SUBMITTING.md` and issue templates) asks for kit identification, the `results_digest`, the unedited `results.json`, the environment, and the exact divergence. Own-stack runs additionally carry implementation references, frozen controls, refusal receipts, an independently observed effect, and known common-mode dependencies. The voluntary four-part door in SKILL.md maps onto these fields. The starter receipt shape (`repo_commit`, `starter_sha256`, `lock_digest`, `python_version`, `platform`, `network_observed`, `network_enforced_by`, `run_id`, `changed_case`, `unresolved`) is the kit-side receipt convention; this skill's checker receipt carries the corresponding local fields (bundle digests, checker version, Python version, platform, network calls made, hash-verified evidence).

## Licensing and attribution

Kit code is Apache-2.0. Kit documentation is CC BY 4.0. The names and marks ARC, VALIS, Noetica, and "Make a Statement!" are reserved and are not licensed. This package copies no kit code. If kit code or documentation is later bundled, the Apache-2.0 and CC BY 4.0 obligations (attribution, license text, change marking) apply, and reserved names must not be presented as licensed or as endorsement. The kit's framing question is credited in the kit to vina.
