---
name: superpowers-verification-checker
description: Use when an agent has run Superpowers Dev Workflow (superpowers by wlshlad85) and its output is about to be trusted: it verifies that the hard gates actually held, meaning an approved design doc and plan exist under docs/plans, tests were written before code and seen failing, both reviewer subagents ran per task, and the branch finish followed one of the four named options. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside superpowers; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: superpowers
  subject-publisher: wlshlad85
  subject-version: 1.0.0
---

# Superpowers Dev Workflow Verification Checker

Superpowers Dev Workflow is a mandatory, spec-first development pipeline: Idea to Brainstorm to Plan to
Subagent-Driven Build under TDD, then Code Review, then Finish Branch. Its phases carry hard gates. No code
before an approved design, no fixes without root cause investigation, TDD in every task with the failing test
seen first, a spec reviewer and a code-quality reviewer spawned per task through `sessions_spawn`, and a
finishing phase that verifies all tests pass and offers exactly four options: merge locally, push and open a
PR, keep, or discard. A workflow this procedural fails in a specific way: the agent narrates the phases while
skipping the gates, and the narration sounds identical to compliance. This checker verifies the artifacts and
evidence each gate leaves behind, not the story told about them.

## What the subject claims

- The pipeline is fixed: "Idea → Brainstorm → Plan → Subagent-Driven Build (TDD) → Code Review → Finish
  Branch", and it is described as a mandatory workflow, not suggestions.
- Brainstorming ends with a design doc written to `docs/plans/YYYY-MM-DD-<topic>-design.md` and committed,
  under a hard gate: "Do NOT write any code until user approves design."
- Writing Plans saves a task-by-task plan to `docs/plans/YYYY-MM-DD-<feature>.md`, where each task runs 2 to 5
  minutes in the cycle write test, watch fail, implement, watch pass, commit.
- Subagent-Driven Development spawns an implementer per task, then a spec-reviewer who "must confirm code
  matches spec", then a code-quality reviewer who "must approve quality", before the task is marked done.
- Systematic Debugging has a hard gate of its own: no fixes without root cause investigation first, across
  four phases from Root Cause Investigation to Fix and Verification.
- Finishing a Branch verifies all tests pass, determines the base branch, presents 4 options (merge locally,
  push + PR, keep, discard), executes the choice, and cleans up.
- Key principles include "Evidence over claims" and "TDD always", with code written before its test to be
  deleted.

## Failure modes this checker watches

**Gate narrated, gate skipped.** The agent says the design was approved and the plan written, but no design
doc exists in `docs/plans/`, or code commits predate the design commit. The pipeline's protection was the
gate, and a skipped gate leaves an unreviewed design carrying production code.

**TDD in name only.** Tests exist, so the work looks test-driven, but they were written after the
implementation and never seen failing. A test that has never failed proves nothing about the code, and the
workflow's own rule says pre-test code should have been deleted.

**Reviewer theater.** The per-task loop requires two distinct reviewer subagents with two distinct jobs. One
combined review, a reviewer who only saw a summary, or an implementer reviewing its own work all produce the
word "reviewed" without the independent check the phase exists for.

**Root cause skipped in debugging.** Under time pressure the agent patches the symptom, the test goes green,
and the debugging phase's four steps never happened. The bug's actual cause remains in the code, waiting for
the next variation of the same failure.

**Finish declared on partial tests.** The finishing phase requires all tests passing. Running a subset,
accepting a run with known failures marked as unrelated, or finishing before the final overall code review all
convert "done" into a claim the test suite does not support.

**Scope drift inside tasks.** The dispatch pattern carries explicit constraints against scope creep, and the
principles demand YAGNI. Subagents that add unplanned features produce work that matches no spec line, which
the spec reviewer cannot confirm because there is nothing to confirm it against.

## Procedure

1. Check `docs/plans/` for both artifacts: the design doc and the implementation plan, named with dates and
   topics. Confirm from version control history that both were committed before the first implementation
   commit.
2. Confirm design approval evidence exists (the user's approval in the record) and that the plan's tasks are
   granular, each with its own test, fail, implement, pass, commit cycle.
3. For a sample of tasks, verify the TDD order: the test's introduction precedes the implementation, and there
   is evidence the test failed first (run output, commit sequence, or subagent report). A task with no
   failing-first evidence fails this check.
4. For each completed task, verify two reviewer passes happened after implementation: a spec review confirming
   code matches spec, and a separate code-quality review. One merged review, or none, fails.
5. For any bug fix claimed under the workflow, look for the root cause investigation record: the error read,
   the reproduction, the hypothesis tested. A fix with no stated root cause fails the debugging gate.
6. At finish, run or read the full test suite result yourself. All tests pass, with the count stated, or the
   finish claim fails. Confirm the base branch was determined and one of the four named options was presented
   and executed.
7. Diff the delivered work against the plan's task list. Work present that no task describes is scope drift;
   tasks described with no work present are unfinished, whatever the summary says.

## Verdict form

`SUPERPOWERS-VERIFY: PASS` or `SUPERPOWERS-VERIFY: FAIL <mode> <evidence>` with fields: design doc path, plan path, tasks sampled, TDD evidence, reviewer evidence, and final test result.

## Worked example

Example run: an agent reports a feature complete under the workflow, with all tasks reviewed. The checker
finds the design doc and plan in `docs/plans/`, but the git history shows the first implementation commit
landed 40 minutes before the plan commit, and two of six tasks have only one reviewer report each. Verdict:
`SUPERPOWERS-VERIFY: FAIL gate-skipped plan committed after code; reviewer-theater tasks 3 and 5 missing
code-quality review`. The work may be good, but it was not produced the way it claims, and the missing reviews
are run before the branch finishes.

## Limits

This checker verifies artifacts, ordering, and evidence. It cannot judge whether the design was wise, whether
the review comments were deep or perfunctory beyond their existence and scope, or whether a root cause
statement is truly the cause. It also cannot see subagent sessions that left no record; unrecorded work is
treated as unverified, which is the point.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "superpowers-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the
case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
