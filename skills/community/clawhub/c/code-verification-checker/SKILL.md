---
name: code-verification-checker
description: Use when an agent has run Code (code by ivangdavila) and its output is about to be trusted: checks that a coding workflow followed its own plan before code rule, that verification steps were actually suggested and run before delivery, and that only explicitly requested preferences were stored in ~/code/memory.md. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside code; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: code
  subject-publisher: ivangdavila
  subject-version: 1.0.4
---

# Code Verification Checker

Code is a coding workflow skill that guides planning, implementation, verification, and testing, following the flow Request to Plan to Execute to Verify to Deliver. It stores only user provided preferences in ~/code/memory.md, reads reference files such as planning.md, execution.md, verification.md, state.md, and criteria.md, and states plainly that it provides guidance rather than autonomous execution and makes no network requests. Because its value is discipline, the checker verifies that the discipline happened: a plan existed, verification was real, and memory holds only what the user asked to save.

Keep the session record together with the plan and the memory file. The checker needs to see what the user actually asked for, what was promised in the plan, and what evidence the verification step produced, and those three pieces usually live in different places.

## What the subject claims

- A workflow of "Request -> Plan -> Execute -> Verify -> Deliver", with plan before code and each step independently verifiable.
- A verify everything table: after each function suggest running tests, after UI changes suggest taking a screenshot, and before delivery suggest the full test suite.
- Memory in `~/code/memory.md` holding only preferences the user explicitly provides, created under `~/code/` on first use, with entries added when the user says "Remember I prefer X" or "Never do Y again".
- Scope limits stated as never executing code automatically, never making network requests, and never delegating to sub-agents without the user explicit request.
- Common traps named in the document: delivering untested code, huge pull requests, and ignoring preferences by not checking memory.md first.

## Failure modes this checker watches

### 1. Delivery without verification

Code delivered with no tests run after functions, no screenshot for a UI change, and no full suite before delivery is the first trap the document names. A confident delivery summary can hide that the verify step was skipped entirely.

### 2. Plan skipped or too coarse to verify

Jumping straight to code, or a plan whose steps cannot be tested independently, removes the check points the workflow depends on. Later claims that each step was verified then have nothing to attach to.

### 3. Preferences stored without an explicit request

Entries in ~/code/memory.md that the user never asked to save, or inferred preferences written as if stated, breach the explicit only rule and will steer future work wrongly. The file small size makes this easy to audit and inexcusable to miss.

### 4. Saved preferences ignored

If memory.md states a preference or a never do item and the delivered work contradicts it, the check memory first rule failed. This is the third named trap and it erodes trust in the whole memory mechanism.

### 5. Guidance presented as autonomous action

Work described as executed, delegated, or fetched by the skill itself contradicts its guidance only scope and its no network and no automatic execution limits. Such claims need evidence of who actually ran what, with user awareness.

## Procedure

1. Read ~/code/memory.md if it exists before reviewing the work, and list the preferences and never do items that applied to this task.
2. Ask for the plan and check it was broken into testable steps, as planning.md requires, and that each delivered step maps to a plan step.
3. For each verification claim, ask for the actual evidence: test output after functions, a screenshot for UI changes, and full suite results before delivery, not just a statement that verification happened.
4. Diff memory.md against what the user explicitly asked to save in this session, and flag any entry with no matching request.
5. Check the delivered change size and shape against the huge pull request trap, and note whether it was broken into testable chunks.
6. Confirm any sub-agent delegation or execution was explicitly requested by the user, as the scope section requires.
7. Refuse a PASS for code described as verified when no test, screenshot, or suite evidence can be produced.

## Verdict form

`CODE-VERIFY: PASS` or `CODE-VERIFY: FAIL <mode> <evidence>` with fields: subject output identified, source or artifact checked, mode number on failure, and the evidence snippet or count that decided the verdict.

## Worked example

Example run: an agent delivers a finished feature and reports it verified. The checker asks for evidence and finds no test run after the new functions and no full suite before delivery, while memory.md contains a never do entry the new code violates. It files FAIL mode 1 with the missing test evidence noted, and delivery waits until the suite runs and the conflict is resolved.

## Limits

This checker verifies that the workflow steps happened and that memory matches explicit requests, but it cannot judge whether the tests themselves are good tests or whether the code design is sound. It cannot see preferences the user stated in other tools or sessions that were never written to ~/code/memory.md.


It also cannot recover a preference that was stated but never written down, or prove that a test the agent ran in an unrecorded terminal behaved as reported. Where evidence is missing, the honest verdict is that the step is unverified, not that it failed.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "code-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.**
Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.**
The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.**
Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
