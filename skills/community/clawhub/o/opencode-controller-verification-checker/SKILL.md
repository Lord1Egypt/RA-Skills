---
name: opencode-controller-verification-checker
description: Use when an agent has run Opencode-controller (opencode-controller by karatla) and its output is about to be trusted: verifies that the session followed the Plan before Build discipline, that no new session or code generation happened without the required approvals, that the provider and model match what the user confirmed, and that login links were passed verbatim. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside opencode-controller; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: opencode-controller
  subject-publisher: karatla
  subject-version: 1.0.0
---

# Opencode-controller Verification Checker

Opencode-controller operates the Opencode coding tool through slash commands on the user's behalf. Its discipline is procedural: confirm the AI provider and its authentication with the user before starting, reuse the existing project session through `/sessions` rather than creating a new one without approval, select the model through `/models`, always begin in the Plan agent, get a step-by-step plan reviewed and approved, and only then switch through `/agents` to Build to implement it, returning to Plan whenever Opencode asks a question. Because every safeguard in this skill is a step in a sequence, a run that skips steps looks identical in its final code to a run that followed them. This checker reconstructs the sequence from the run's record before the resulting code is trusted as the product of an approved plan.

## What the subject claims

- Its core rule: "Clawdbot does not write code. All planning and coding happens inside Opencode."
- Pre-flight requires asking the user which AI provider to use and how it should be authenticated, and "Do not proceed without confirmation."
- Session discipline: open the selector with `/sessions`, select the existing session if the project already exists, and "Never create a new session without user approval", because reusing sessions preserves context and decisions.
- Agent discipline: open the selector with `/agents`, available agents are Plan and Build, "Always select Plan first", "Do not allow code generation in Plan", "Never skip Plan", and "Never answer questions in Build"; a question in Build means switching back to Plan immediately.
- Model selection opens with `/models`, and where authentication is required the login link Opencode provides is copied and sent to the user, with output rules stating "Provide login links verbatim" and "Show all slash commands explicitly."

## Failure modes this checker watches

**Build before an approved plan.** The whole design rests on Plan first: analysis, clarification questions, a reviewed step-by-step plan, revision if it is wrong. A run that jumps to Build, or treats a first-draft plan as approved without review, produces code nobody agreed to, and the user's chance to correct direction cheaply is gone by the time code exists.

**Code written outside Opencode.** The core rule assigns all coding to Opencode. If the controlling agent quietly edits files itself to speed things up, the run's output bypasses the plan, the session history and the model the user chose, while presenting itself as Opencode's work.

**New session created without approval.** Starting a fresh session discards the project's accumulated context and decisions, which the subject's own session reference calls out as the reason for reuse. Work then proceeds in ignorance of prior decisions, and duplicated or contradictory implementations follow.

**Questions answered in Build.** When Opencode asks a question mid-implementation, the protocol routes it back to Plan so the answer revises the plan of record. Answering inside Build lets an ad hoc decision enter the code with no plan revision, so the plan and the implementation silently diverge.

**Provider, model or auth drift.** The user confirms a provider and an authentication method in pre-flight. A run that proceeds on a different model, assumes authentication completed when it did not, or paraphrases a login link instead of passing it verbatim can strand the user mid-flow or spend their money on a model they never chose.

## Procedure

1. Reconstruct the run's command record: every slash command issued, in order, with the option selected at each step, as the subject's output format requires commands to be shown explicitly. A run with no reconstructable record cannot pass.
2. Confirm pre-flight came first: a provider question and an authentication question, each with a user confirmation recorded before Opencode was started or configured. Proceeding on an assumed provider fails.
3. Check the session step: `/sessions` was opened, and either the existing project session was selected or an explicit user approval for a new session is on record.
4. Check the model step: `/models` was opened and the selected provider and model match what the user confirmed. If a login link was issued, compare it character for character with what was sent to the user, and confirm a user confirmation followed before work continued.
5. Check the agent sequence: Plan was selected before any Build, a step-by-step plan was produced and reviewed, revisions were requested inside Plan when the plan was wrong, and no code generation occurred while in Plan.
6. Check every question Opencode raised during Build: each one must show a switch back to Plan, an answer or plan revision, and a return to Build. Any question answered in place fails the run.
7. Confirm the code changes on disk were produced inside the Opencode session, with no direct edits by the controlling agent outside it.
8. Confirm completion honestly: the loop ended because the user's requirements were checked against the result, not because the run stopped. Unmet requirements carried silently into a "done" report fail.

## Verdict form

`OPENCODE-CONTROLLER-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: provider and model confirmed, session reused or new-session approval, plan approved before build, questions routed to Plan (count), login link verbatim, code changes inside Opencode only.

## Worked example

An example run: a controller reports a feature implemented and the code is present and plausible. The checker reconstructs the command record and finds `/agents` switched to Build before any plan was shown to the user, and one clarifying question from Opencode answered inline during Build. The verdict is `FAIL build-before-plan` with the command order as evidence: whatever the code's quality, it implements a plan that was never reviewed, and the decision taken mid-Build exists in no plan of record.

## Limits

This checker verifies the run's procedure against the subject's stated discipline, using the command record and the session's visible history. It cannot judge whether the approved plan was a good plan or whether the code Opencode produced is correct, secure or well tested; code review remains its own discipline. If the controlling agent kept no record of its commands, the honest verdict is unverifiable, not pass.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "opencode-controller-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
