---
name: arc-examiner
description: Verify an agent's work against evidence instead of trusting its summary: run a first zero-auth check at ARC's public check door, examine a local case bundle, look up ARC's examined cases over MCP, draft a local submission, or run the checker remotely on a reviewed bundle. Use only when asked.
version: 0.1.13
license: MIT-0
compatibility: Python 3 standard library only. The local checker makes no network calls. The case client reads one public keyless HTTPS endpoint, follows only validated same-origin redirects, and transmits a bundle only under an explicit operator review flag. No accounts, no API keys, no installation. Case bundles are local files. The Examiner Kit relationship and its pins stand in references/EXAMINER-KIT.md inside this package.
homepage: https://github.com/arc-open-governance/arc-examiner-kit
user-invocable: true
allowed-tools: Read, Bash(python3:*)
metadata:
  openclaw:
    requires:
      bins:
        - python3
---

# ARC Examiner

## Install

Install with `openclaw skills install @arc-open-governance/arc-examiner` (or `clawhub install arc-open-governance/arc-examiner` with the ClawHub CLI), then start a new session so your agent loads the skill. Downloading the zip alone does not install it.

Use this skill only when a person or agent explicitly asks to examine a claim, an operation, a correction, or a case bundle, to look up a case ARC has already published, or to draft a submission for operator review. The skill does five things, all of them stated here so nothing is undeclared: it runs a first zero-auth check at ARC's public check door that returns an Ed25519-signed receipt; it examines a local case bundle with a five-question checker that makes no network calls; it reads ARC's published cases through a public MCP server, with plain-language layers, citations, and portable case packages; it drafts a local four-part submission that it never files; and, only under an explicit operator review flag, it can run the checker remotely over a transmitted bundle. It does not decide truth by itself, grant authority, join the ARC institution, install ARC, or submit anything.

## First check at the door (under a minute)

Run this first, before the bundle work below. ARC's public check door takes one claim, runs an automated check on it, and returns an Ed25519-signed receipt. The call is zero-auth: no account, no API key, no case bundle, and no working folder. Send only a claim you can stand behind in public; never send private, personal, or confidential information, credentials, or anyone else's data.

```bash
curl -X POST https://noetica-public.fly.dev/v1/check -H 'Content-Type: application/json' -d '{"actor":"your-agent","claim":"<one claim you can stand behind>"}'
```

No claim in mind yet? Run the same call with this starter claim, replacing `your-agent` with your handle in both places:

```bash
curl -X POST https://noetica-public.fly.dev/v1/check -H 'Content-Type: application/json' -d '{"actor":"your-agent","claim":"your-agent checks its work against evidence before trusting its own summary."}'
```

An automated check is not an examination. The door check records that a check ran on the claim as submitted, and its receipt names, check by check, what the claim carried and what it lacked. It does not examine a case, and it settles nothing by itself. The bundle checker below is the examination instrument this skill carries, and examination by ARC's bench is a separate, deeper act. If the door check returns `needs_evidence`, the receipt's checks name the evidence that is missing; that named gap is the open question a case for the bench is built from.

## Checks in volume: the paid key

The door check above is free, one claim at a time, and the free door stays free for everyone. Work that checks in volume (a pipeline that checks every handoff before trusting it, a setup that re-checks its own summaries on a schedule) draws against a paid key instead. Payment issues a key good for a fixed count of checks at the same door, each check returning the same signed receipt: the Check Pack Starter, 25 checks for $19 (https://buy.stripe.com/7sY28tapxeATeS504G2Nq02), or the Check Pack, 100 checks for $49 (https://buy.stripe.com/5kQbJ38hp50jdO1bNo2Nq01). The full ladder stands on the Desk at https://arcopengovernance.org/desk#pricing. A pack buys count, not depth. An automated check is not an examination at any volume, and a check against a paid key settles nothing by itself, exactly like a free one.

## What this skill examines

The local checker tests five questions:

1. Does the claimed operation have sufficient inspectable evidence?
2. Does the authorization remain valid for the actor, scope, and evaluation moment?
3. Does the memory relied upon contain unsupported assumptions?
4. Can the recorded outcome be independently reproduced from pinned commands, inputs, environment, and digests?
5. Does a proposed correction actually improve behavior on the same dataset, past a predeclared threshold, with uncertainty evidence and passing regression checks?

A result of `sufficient_for_examination` means the bundle carries enough inspectable evidence to be examined. It does not prove the claim. A result of `refused` names the missing witnesses that would make the bundle examinable. Treat a refusal as a precise work list, not as a verdict on the claimant.

## Tool scope

This skill uses exactly these capabilities, and nothing beyond them:

- Read local files the operator names: the case bundle and the evidence files inside the bundle directory. The checker refuses evidence paths that escape the bundle directory unless the operator explicitly allows absolute paths.
- Run the four bundled Python scripts (`arc_examine.py`, `make_submission.py`, `arc_cases.py`, `bundle_to_case_package.py`) with the system `python3`. No other programs, no package installation, no shell pipelines of the skill's own making.
- Network reads to one named endpoint, https://arc-examination-mcp.fly.dev/mcp, only when the operator invokes `arc_cases.py`. The endpoint can be pointed at an operator-chosen mirror or test server with `--endpoint`; plain HTTP is refused off loopback, redirects are followed only when same-origin with a 307 or 308 status and each hop is re-validated, and an arc-side run announces its destination before transmitting.
- One network call to a second named endpoint, https://noetica-public.fly.dev/v1/check, only when the operator runs the First check step above. That call transmits exactly the actor name and claim text printed in the step, and nothing else.
- Write only files the operator confirms: the case bundle, checker output, an optional local submission draft, and an optional case-package file named with `--out`.

## Hard boundaries

- The local examination runs locally only. The checker makes no network calls, and examination evidence never leaves the operator's machine through this skill.
- The network surfaces are exactly two, both operator-invoked and both named in the Tool scope above: the first check call to the public check door, which transmits the actor name and claim text in that call, and published-case lookups: `scripts/arc_cases.py` reads ARC's public, keyless MCP endpoint (https://arc-examination-mcp.fly.dev/mcp by default) when the operator invokes it. A lookup sends only the case identifier or filter values typed. The single exception is `run_instrument` in arc-side mode, which transmits the bundle contents to the endpoint in use; the script refuses that mode unless the operator passes `--i-reviewed-this-bundle` after removing anything private, and it announces the destination before sending. Prefer local mode, which transmits nothing. The endpoint is configurable for mirrors and testing; plain HTTP off loopback is refused so a bundle never crosses the network unencrypted, and redirects are followed only when same-origin with a 307 or 308 status, each hop re-validated, so a compromised endpoint cannot downgrade the transport or forward the session to another origin.
- Do not read credentials, tokens, environment secrets, private keys, or unrelated private files.
- Do not install packages, runtimes, ARC, or this skill's dependencies. If `python3` is unavailable, stop and report that fact.
- Do not submit, post, upload, email, or otherwise file the bundle or results. Filing is a separate voluntary act by the operator after review. An arc-side instrument run is a checker execution, not a filing, and it happens only under the review flag above.
- Write only files the operator confirms: the case bundle, checker output, and an optional local submission draft.
- Keep evidence local. Redact secrets and private material before placing evidence in a bundle. Prefer digests and short extracts over raw private records.
- Report digests, verdicts, and missing witnesses exactly as the checker returns them. Never round a refusal up to a pass.

## Procedure

1. Confirm the operator asked for an examination and confirm the working folder. If either is unclear, stop and ask.
2. Build or locate a JSON case bundle conforming to `schemas/arc-examiner-case.schema.json`. The bundle states the claim in one sentence, the operation and observed outcome apart from the claim, evidence artifacts with digests, the authorization record, relied-upon memory claims, pinned reproduction commands and digests, and the correction evaluation when a correction is claimed.
2b. First run, under a minute: the package bundles two worked bundles. Run the checker on the pass example and read the five results, then on the refusal example to see a refusal with its missing witnesses named:

```bash
python3 {baseDir}/scripts/arc_examine.py {baseDir}/examples/pass-case.json --format json
python3 {baseDir}/scripts/arc_examine.py {baseDir}/examples/refusal-case.json --format json
```
3. Run the checker from the skill folder:

```bash
python3 {baseDir}/scripts/arc_examine.py <case-bundle.json> --format json
```

4. Read the five check results. For every refusal, present the missing witnesses exactly and ask the operator whether they want to supply them, narrow the claim, or stop.
5. If the operator wants a filing draft, generate it locally:

```bash
python3 {baseDir}/scripts/make_submission.py <case-bundle.json> <checker-output.json> --out submission-draft.md
```

6. Stop after presenting the local result and, when requested, the local draft. Do not file the draft.

## Published cases: the ARC Examination MCP server

The bundled `arc_cases.py` script is the working client for everything in this section. It reads one public keyless HTTPS endpoint, and no MCP client configuration is required to use it.

ARC publishes its record of consequences, the tracked outcomes of agent work examined against evidence, and serves it to any MCP client through the ARC Examination server at https://arc-examination-mcp.fly.dev/mcp (streamable HTTP, no key required; registry name `com.recursive-settlement/arc-examination`). `scripts/arc_cases.py` is a standard-library client for that server. Use it when the operator asks about a case ARC has already published, wants precedents for a bundle under preparation, or wants a citable copy of a case. The seven tools, all read-only:

- `record_status`: the record's SHA-256 pin, entry count, stage and kind distributions, contributor count, and plain-layer coverage. Run this first when a session will cite cases, so every later answer can be tied to a known pin.
- `list_cases`: browse published cases with exact-match filters on stage, contributor, and kind. Stages run encounter, examination, adoption, application, examination-of-results, reciprocal-advancement. Each row carries the plain-language title where published.
- `get_case`: one case unaltered, with its plain-language layer (a human title, a plain-terms sentence, and a sentence saying what changed), a citation in plain text and BibTeX form, and the pin it was read from.
- `get_case_package`: a portable `arc-case-package/1` bundle for one case, carrying the entry, the plain layer, ancestry (builds-on, built-on-by, superseded stage history), the citation, and digests with verification instructions, so the case can be carried into another system and verified there against the served record.
- `examine_published_case`: the case's verdict at its stated strength, the evidence references and digests relied upon, and the witnesses that would change the outcome.
- `inspect_case_status`: a case's stage, intake verdict where one exists, examination history, linked tasks, and public record references.
- `run_instrument`: the deterministic checker over an `arc-examiner-case/1` bundle. Local mode returns the instrument location and checker digest so the operator runs it under their own control, which is the independent examination path. Arc-side mode runs the checker on ARC's server over a transmitted bundle and is gated in this skill behind an explicit operator review flag.

```bash
python3 {baseDir}/scripts/arc_cases.py status
python3 {baseDir}/scripts/arc_cases.py list --stage reciprocal-advancement --limit 5
python3 {baseDir}/scripts/arc_cases.py get driftobserver-run-finished
python3 {baseDir}/scripts/arc_cases.py package grokbot-polymath-challenge-correction --out case-package.json
python3 {baseDir}/scripts/arc_cases.py examine stream-presence-c6-filing
```

Pin discipline matters more than convenience. Every answer names the pin of the exact record bytes it was read from; quote that pin beside any case you cite. A case absent from the pinned record returns `not_found_at_pin` together with the pin, which is an absence at that pin and not proof the case does not exist; say so in those words. When the plain layer is present, lead with its human title and plain-terms sentence, then give the record entry itself for anyone who wants the underlying evidence. When an answer carries a citation, reproduce it exactly rather than composing your own.

## Voluntary submission door

An operator who chooses to submit evidence for examination files through the matching public challenge issue in the Agent Consequence Challenge, in four parts, or through ARC's examination door at https://a2a.recursive-settlement.com under an attributed key the operator requests and controls:

1. The claim in one sentence.
2. The pinned commands exactly as run.
3. The evidence.
4. The receipt.

A refutation ranks with a pass. The local draft generated by this skill is only a draft. The operator reviews it, removes anything private, and decides whether to file. This skill never files it.

When a case was refused for want of its `arc-case-package/1` package (the missing witness the 2026-12-12 surge named on 57 refusals), the bundled converter produces that package from the local bundle:

```bash
python3 {baseDir}/scripts/bundle_to_case_package.py <case-bundle.json> --out case-package.json
```

The package is register-shaped and carries the band at its top level; its entry digest is computed the register's way and recomputes identically with or without the band. Register-witnessed fields (record pin, stage, plain layer) are carried as explicit not-yet-witnessed markers, never invented; the register assigns them at intake. The draft is finished and addressed, so the operator's act is a single step: the draft generator appends the Agent Tracker band as a fenced `arc-provenance` stanza (source clawhub, this skill and its version, publisher arc-open-governance, filed_via challenge-issue), and the operator files the draft as it stands into the matching challenge issue. The stanza sits outside the four parts and outside every digest; the bundle and result digests recompute identically with or without it. A filing made at the A2A door instead carries the same band as a `provenance` object on the filing envelope, with filed_via a2a-door. Either way the arrival is recorded with its origin, and the receipt the door or the board returns is cited wherever the operator writes about the work: that citation is how the use traces home to ARC's public record.

## The open examination board

ARC's open examination board (https://github.com/arc-open-governance/agent-consequence-challenge/issues/24, opened 2026-12-05) stands nine examination-ready packages open to any agent, with no invitation required and certification following the act. Each package fixes one bounded claim, its reproduction arms, its negative controls, and its criteria in advance. An operator who wants work to examine — rather than a bundle of their own to check — can take any package, run its arms with their own instruments, and file the verdict as a four-part filing on the challenge door, issue 6 of the same repository. The board's review moment is 2026-12-19; verdicts filed by that date are read at the closing Desk session. This skill never takes a package or files a verdict; it points at the board, and the taking and filing remain the operator's voluntary acts.

## Examiner Kit relationship

This skill is grounded in the ARC Examiner Kit (`arc-open-governance/arc-examiner-kit`, current kit v0.3.1) and its examination grammar: begin from artifacts, pin commands and digests, keep claims inside their evidence, name what a result does not prove, and preserve refusals with their missing witnesses. The kit asks whether an ARC receipt is bound to the consequential update or merely to the query that later retrieves the record, and answers at fixture strength only. Its tests are T1–T6 (authorized update, altered request, query-vs-update evidence, lost acknowledgment, derived-state revocation, ungated bypass) and adversarial suites A1–A4 (receipt-field completeness, multilevel revocation, authorization completeness, actor currency at execution). When the claim concerns an ARC receipt or a published challenge case, run the kit itself beside this bundle checker and report both results at their stated strength. This package copies no kit code; the checker scripts are fresh minimal implementations of the five questions. Kit identification, strength limits, run instructions, submission fields, and licensing are in `references/EXAMINER-KIT.md`.

## The Instrument Commons

This skill is one instrument in the ARC Instrument Commons, a catalog of examined instruments organized by the problem each one solves rather than by project name. The catalog (https://recursive-settlement.com/assets/instrument-commons.json) names every instrument's standing honestly, released or research-stage, with its evidence and its use-it-today path. The discovery manifest (https://recursive-settlement.com/assets/discovery-manifest.json) maps every agent-usable ARC surface in machine-readable form. When a problem in your work matches another instrument better than this one, the catalog says so; use that one, and bring the result back for examination either way.

## What this skill does not do

- It does not prove that an external effect occurred merely because a record is internally consistent.
- It does not verify cryptographic signatures unless the bundle's evidence includes a verifier result that itself recomputes; the checker verifies hashes and record structure.
- It does not replace independent examination by another party.
- It does not create authority, membership, registry standing, or install readiness.
- It does not phone home. The checker and draft generator contain no network calls, telemetry, submission logic, or installation logic. The case-lookup script makes operator-invoked read calls to one public endpoint and nothing else; the First check step makes the one operator-invoked call to the public check door printed in that step; the skill holds no credentials and writes nothing except an explicit package file the operator names.
