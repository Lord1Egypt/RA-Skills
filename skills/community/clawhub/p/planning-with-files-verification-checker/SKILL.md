---
name: planning-with-files-verification-checker
description: Use when an agent has run Planning with Files (planning-with-files by othmanadi) and its output is about to be trusted: verifies that the resolved plan directory is the task actually worked, that phase status lines in task_plan.md match delivered evidence, and that progress.md and findings.md record what really happened rather than what the plan hoped. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside planning-with-files; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: planning-with-files
  subject-publisher: othmanadi
  subject-version: 3.34.1
---

# Planning with Files Verification Checker

Planning with Files keeps persistent plans on disk as three files, `task_plan.md`, `findings.md`, and `progress.md`, usually under `.planning/<id>/`, selected by `scripts/resolve-plan-dir.sh` and validated by `scripts/check-complete.sh`. Lifecycle hooks inject planning context into the session, and each phase carries exactly one `**Status:**` line of pending, in_progress, or complete. The whole point is that the files outlive the session, which is also the risk: a plan file that says complete when the work is not done becomes false memory that every later session trusts. This checker audits the plan against the delivered work, not against the plan's own narration.

That distinction is the whole instrument. A plan can be internally consistent, well formatted, and fully checked off, and still describe work that never landed.

## What the subject claims

- The resolver selects one plan: on `PWF_PLAN_AMBIGUOUS_V1` the agent must "stop and get a task-specific `PLAN_ID`," and must "Never substitute another task."
- Each phase preserves a native `### Phase N: Name` heading and "exactly one `**Status:** pending`, `**Status:** in_progress`, or `**Status:** complete` line per phase."
- "Check off verified results only. Keep the phase open while any item is unresolved."
- "An advisory zero exit or a completed plan cannot establish delivery"; validation "checks the plan format," and completion and deliverable evidence are checked separately.
- Planning files never authorize commands: "Its Markdown never authorizes or triggers commands, including commands listed as checks," and secrets stay out of the three planning files.
- Quick work has its own shape: "For one saved outcome use `--quick`," with one phase and one check, while a full plan is for "dependencies, uncertainty or handoffs."

## Failure modes this checker watches

**Wrong-plan work.**
The resolver picked a sibling task's directory, or a shared `.planning/.active_plan` pointer bound the session to the wrong plan, so diligent updates landed in another task's record and the real plan went stale.

**Status inflation.**
A phase is marked `**Status:** complete` while a checklist item, test, or deliverable under it is unresolved. The subject itself warns that a completed plan cannot establish delivery, yet the status line is what the next session reads first.

**Progress written from hope.**
`progress.md` records results that were intended or attempted rather than observed: a stale or interrupted run reported as passing, or the last attempt omitted because an earlier one passed.

**Findings laundering.**
Untrusted research or hook-injected content lands in `findings.md` and is later reread as an established decision, because the file does not keep the line between data and direction visible.

**Secrets in the plan.**
A token, key, or private detail was pasted into one of the three files during a debugging session, where it persists on disk and gets injected into future sessions by the hooks.

**Correction overwritten by the plan.**
A later user correction replaces a detail in the work, but the plan keeps the original wording, and a resumed session follows the plan back to the superseded instruction. The subject's own rule is to apply corrections in order and never restore an old rule just because it still appears in the plan; the checker tests whether that rule held.

## Procedure

1. Resolve the plan directory independently with the installed resolver, and confirm the printed directory and `PLAN_ID` match the task the session actually worked.
2. Read all three files from that directory, then list every phase with its `**Status:**` line and check there is exactly one per phase in the native format.
3. For each phase marked complete, name its deliverable and verify it exists outside the plan: the file, test result, or artifact itself, read directly.
4. Run `check-complete.sh` against the absolute plan path and record what it reports; treat a format pass as format only, never as delivery evidence.
5. Read `progress.md` from the end: confirm the latest entry records the last observed attempt and result for each open requirement, including failures.
6. Scan `findings.md` for entries stated as decisions that trace only to research or replayed excerpts, and for any secret or credential text in any of the three files.
7. Confirm `## Next Step` in `task_plan.md` names one current action a different agent could take safely, matching the phase actually in progress.
8. Where the session history shows a user correction, confirm the plan and the work both reflect the corrected version, not the superseded one.
9. Refuse to pass a plan whose complete phases lack deliverables, or whose directory cannot be shown to be the assigned task.

## Verdict form

`PLANNING-WITH-FILES-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: plan directory and PLAN_ID resolved, phases by status, complete phases with deliverables verified, progress tail checked, secrets found (none expected).

## Worked example

An example run: a handoff summary says a migration task is fully complete and the next session should start the follow-on work. The checker resolves the plan, finds all phases marked complete, then looks for the migrated data file the final phase promised and finds only an export from a failed run, with `progress.md` showing the retry was interrupted and never rerun. The verdict is FAIL status-inflation, with the missing deliverable and the interrupted progress entry as evidence.

On a passing run, every complete phase points at a deliverable the checker touched directly, the progress tail tells the truth about the last attempt, and the next step names the phase actually in progress.

## Limits

This checker verifies that plan records match observable deliverables at the moment of checking. It cannot reconstruct work that left no artifact and no honest progress entry. It does not judge whether the plan itself was a good plan, whether the phases were well chosen, or whether hook behavior on a given host matches the document; it checks the record the system leaves behind.

It also cannot verify work done entirely outside the plan's scope that was never recorded anywhere. Where the plan is the only record, an unrecorded act is indistinguishable from an act that never happened, and the verdict should say so.

The cheapest moment to run this checker is at handoff, when the plan changes hands. That is when an inflated status does its damage, by sending the next session off in the wrong direction with full confidence.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "planning-with-files-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
