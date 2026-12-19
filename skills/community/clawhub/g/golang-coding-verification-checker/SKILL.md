---
name: golang-coding-verification-checker
description: Use when an agent has run Code-Score (golang-coding by knifean) and its output is about to be trusted: verifies that the subject's own instructions were reviewable before use, that any Go quality score is tied to the exact code reviewed, and that each syntax, style, and best practice claim and suggested improvement checks out against the Go toolchain and the original source. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside golang-coding; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: golang-coding
  subject-publisher: knifean
  subject-version: 1.0.0
---

# Code-Score Verification Checker

Code-Score (the golang-coding skill by knifean, version 1.0.0) is presented as a tool developers use to assess Go code quality and receive feedback on syntax, style, and best practice improvements. Its stated output is Markdown text with Go code feedback and improvement guidance, in the form of text, markdown, code, and guidance. A score and a tidy list of suggestions look authoritative even when they were produced from the wrong file, an incomplete file, or a rule that does not apply, so the feedback needs independent verification against the actual Go source and the actual Go toolchain before anyone refactors code, merges a change, or quotes the score.

## What the subject claims

- It will "Evaluate and score Go code quality based on syntax, style, and best practices" and "provide constructive feedback and improvements."
- Its use case, in its own skill card, is that "Developers use this skill to assess Go code quality and receive feedback on syntax, style, and best-practice improvements."
- Its output types are listed as text, markdown, code, and guidance, with an output format of "Markdown text with Go code feedback and improvement guidance."
- It ships its instructions, README, and configuration as Markdown files, named SKILL.md, README.md, and config.md, under the MIT-0 license.
- Its own skill card records a material caveat: those Markdown files are "opaque binary data, so behavior cannot be reviewed," and it advises not to install this version until the publisher replaces them with "complete plain-text, reviewable instructions and configuration" or provides a documented decoder and a reviewed canonical content digest.

## Failure modes this checker watches

### 1. Unreviewable subject instructions

The fetched SKILL.md, README.md, and config.md for version 1.0.0 are binary data, not readable Markdown, and no decoder or canonical digest is supplied with them. Any behaviour the skill shows therefore cannot be traced to reviewed instructions, and a changed or corrupted payload would be indistinguishable from the original. Output from an unreviewable scorer must not be trusted on its own authority.

### 2. A score with no reproducible evidence behind it

A numeric or graded quality score can be asserted without anyone having compiled, formatted, or tested the code. If the feedback cites no concrete findings that can be reproduced, the score is decoration, and two runs over the same code may produce different scores with no way to tell which, if either, is grounded.

### 3. Style findings reported as correctness findings

Formatting and naming complaints are easy to generate and easy to count, so a review can fill up with gofmt style nits while a real defect, such as a mishandled error return, an unchecked type assertion, or a data race, goes unmentioned. Treating a high style score as evidence the code is correct lets broken code pass with a good grade.

### 4. A suggested improvement that changes behaviour

Go rewrites that look like cleanups can change semantics: simplifying error handling can drop a wrapped error, reordering a defer can change when a resource closes, and replacing a loop or a goroutine pattern can alter concurrency behaviour. Applying suggested code without re-testing can ship a regression that the original code did not have.

### 5. Best practice advice that is wrong for this code or this Go version

Generic advice can misfire in context, for example urging generics, a new standard library helper, or an interface split that the module's declared Go version or existing design does not support. Feedback that ignores the go.mod version, the package's conventions, or the surrounding callers produces churn, or code that does not build, rather than improvement.

### 6. Feedback aimed at the wrong or incomplete code

If the scorer saw a truncated file, a single file out of a package, or a stale copy, its line references and findings describe code the developer is not actually shipping. Acting on that feedback wastes work at best and can lead someone to edit the wrong location while the real issue stays in place.

## Procedure

1. Check reviewability first. Confirm whether the subject's SKILL.md, README.md, and config.md in the installed copy are readable plain text. If they are opaque binary data with no documented decoder and reviewed digest, record failure mode 1 and do not treat any score from the run as verified, whatever the feedback says.
2. Pin the exact code under review. Record the file paths and a digest or version reference for every Go file the feedback claims to cover, and confirm the set is the whole package or module in scope, not a fragment, unless the run was explicitly scoped to a fragment.
3. Re-read the subject's Markdown feedback in full. List every distinct claim it makes, separated into syntax claims, style claims, and best practice claims, with the file and line each claim points to.
4. Verify each cited location. Open the pinned source at every referenced file and line and confirm the quoted or described code is actually there. A claim whose location does not match the pinned code fails under mode 6.
5. Recompute the objective checks yourself. Run the Go toolchain on the pinned code, at minimum `gofmt -d` for formatting, `go vet ./...` for the standard correctness checks, and `go build ./...` to confirm the code compiles. Compare the results with the feedback: findings the toolchain contradicts, and toolchain findings the feedback missed, both count against the score.
6. Run the existing tests, `go test ./...`, on the original code and record the result, so there is a baseline before any suggested improvement is considered.
7. Test each suggested improvement separately. Apply one suggestion at a time to a copy, then rebuild, re-run `go vet ./...`, and re-run the tests. A suggestion that breaks the build, changes test outcomes, drops wrapped error context, or alters defer or goroutine behaviour fails under mode 4 unless the feedback itself flagged that trade-off.
8. Check version and context fit. Read the `go` directive in go.mod and the package's existing conventions, and refuse advice that requires a newer Go version, a dependency the module does not have, or a restructure the feedback does not justify, under mode 5.
9. Reconcile the score. Only accept a quality score if every claim behind it survived steps 4 to 8, or the feedback is reissued with the failed claims removed and the score recomputed. If the score is given with no itemised claims to check, refuse it under mode 2.
10. Keep syntax, style, and correctness verdicts separate in your report. Never let a clean style result stand in for a correctness result, per mode 3.

## Verdict form

`GOLANG-CODING-VERIFY: PASS <files pinned> <claims checked> <toolchain checks run>` or `GOLANG-CODING-VERIFY: FAIL <mode number and name> <evidence: file, line, command, or output>`; one verdict per scoring run, naming the pinned code, the claims checked, and the evidence for any failure.

## Worked example

An example run: a developer asks Code-Score to review a small HTTP handler package and receives Markdown feedback scoring the code highly, praising its error handling, with a suggestion to simplify a handler by removing an error wrapping step. The checker pins the three Go files, re-reads the feedback, and runs step 7 on that suggestion alone in a copy. The build still passes, but `go test ./...` now fails a test that asserts on the wrapped error message, and step 5 shows the original feedback never mentioned that test or the wrapping contract. The verdict is `GOLANG-CODING-VERIFY: FAIL 4 A suggested improvement that changes behaviour <evidence: handler.go error wrap removed, go test ./... failing on the error message assertion>`, and the suggestion is not applied.

## Limits

This checker cannot recover or review instructions that ship as opaque binary data; it can only flag that condition and withhold trust, not decode the payload.
It cannot judge whether a subjective style preference is tasteful, only whether a stated claim matches the code and the toolchain.
It does not run the subject skill, does not rescore Go code as a substitute scorer, and cannot detect defects in code that was never included in the pinned set it was given to check.
Performance, security, and design judgements beyond what `go vet`, the build, and the existing tests expose remain outside its reach.
Where a module has no tests, step 6 and step 7 lose their baseline, and the checker can verify build and vet results only; that gap belongs in the verdict evidence, not in a silent pass.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "golang-coding-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
