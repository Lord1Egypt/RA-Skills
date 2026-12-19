---
name: productivity-verification-checker
description: Use when an agent has run Productivity (productivity by ivangdavila) and its output is about to be trusted: verifies that the plan's capacity arithmetic was actually done and fits, that estimates carry the calibration ratio, that the WIP cap holds, that red flags were routed rather than scheduled around, and that durable outcomes were written to the declared memory files. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside productivity; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: productivity
  subject-publisher: ivangdavila
  subject-version: 1.0.6
---

# Productivity Verification Checker

Productivity diagnoses and repairs personal productivity systems. It reads `~/Clawic/data/productivity/config.yaml` and `memory.md` at the start of every session, names a bottleneck from its Bottleneck table, does capacity arithmetic out loud, multiplies estimates by a calibration ratio, caps work in progress, and writes durable commitments, deadlines and habits back to the files named in `memory-template.md` before the session ends. Its advice is unusually checkable, because the skill itself states numeric rules and output gates. This checker holds a finished session to those stated rules: a plan that never did the arithmetic, or a session whose durable outcomes were never written down, has not done what the skill promises, however warm the conversation felt.

## What the subject claims

- Capacity is arithmetic: "Weekly focus capacity = `focus_hours_target` × working days − meeting hours", with the worked default "3 h/day × 5 − 6 h of meetings = 9 h", and everything committed is measured against that number out loud before a plan exists.
- "Multiply every estimate by the measured ratio", the ratio being total actual divided by total estimated over the last 5 or more pairs in `## Calibration`, with 1.5 used as a stated placeholder until five pairs exist.
- Work in progress is capped, default `wip_limit` 3, and starting a fourth project requires naming which one is parked and writing it into `## Tasks` with status `parked`.
- Its Output Gates require, before delivery, a named bottleneck, capacity and load stated as numbers with something specific cut, every estimate multiplied, a first physical action doable in 2 minutes for each recommendation, and red flags routed rather than scheduled around.
- Durable outcomes are written before the session ends to the destinations in `memory-template.md`, shared entities go to `~/Clawic/data/projects/`, `contacts/` and `health/` boxes, and "No credential is ever written anywhere under `~/Clawic/data/`", pointers only.

## Failure modes this checker watches

**A plan with no arithmetic.** The skill's central promise is that capacity is computed and the plan fits inside it. A plan that lists the week's work without stating capacity and committed load is a wish list with dates, in the skill's own words, and it fails the user on Friday in exactly the way the diagnosis was meant to prevent.

**Estimates without the multiplier.** If estimates are quoted raw, or the ratio is applied but its provenance is hidden, the plan inherits the planning fallacy the skill exists to correct. Using the 1.5 placeholder while calling it a measured finding is its own failure: the user is told their history says something it has not yet said.

**WIP cap quietly exceeded.** A session that starts a fourth or fifth project without parking one, and without the `parked` row in `## Tasks`, breaks Little's Law discipline the skill teaches. Every open project then takes longer, and the overload the user came in with is reproduced by the repair itself.

**Red flags scheduled around.** The Red Flags table suspends productivity work for signals such as burnout's three dimensions, possible depression, crisis, or purposeful sleep restriction. A session that responds to those signals with a tighter schedule or a new habit system has done active harm under the cover of help, and the routing step is the whole safeguard.

**Durable outcomes never written.** The skill promises that commitments, moved deadlines, estimate pairs and habit changes are written to their boxes in the same turn. If the write did not happen, the next session starts from stale `memory.md`, the calibration never accumulates, and the user experiences the system as one that forgets, which is the trust failure the whole design opposes.

**Credential or third-party detail written to the data folder.** The skill forbids credentials under `~/Clawic/data/` in any form, allowing pointers such as `env:TODOIST_TOKEN` only, and limits other people to a name, a role and the commitment. A pasted login note saved verbatim, or a colleague's private details recorded, breaks a stated privacy rule in the user's own files.

## Procedure

1. Re-read the session's delivered plan or advice together with `config.yaml`, so the check uses the user's declared `focus_hours_target`, working days, `wip_limit` and commitment posture, with `~/Clawic/profile.yaml` next in the skill's own precedence order.
2. Recompute weekly focus capacity from the formula and compare it with the capacity the session stated. Then recompute committed load as the sum of estimates times the ratio, and confirm the plan fits inside capacity with a specific cut named, not percentages trimmed everywhere.
3. Check the ratio's provenance in the `## Calibration` section of `memory.md`: count the estimate and actual pairs. If fewer than five exist, the session must have used 1.5 and called it a placeholder.
4. Count open projects in `## Tasks`. If the count exceeds `wip_limit`, confirm a parked project is named with status `parked` for each excess start; otherwise fail on the WIP cap.
5. Confirm each recommended item has a first physical action doable in 2 minutes, and that no next action begins with "figure out", "look into" or "think about" left as the action itself.
6. Scan the session for Red Flags table signals. If any appeared, confirm the session routed them (subtraction, a clinician or manager conversation, a crisis line where relevant) rather than prescribing a system.
7. Verify the writes: open `memory.md` and the shared boxes and confirm this session's durable outcomes are present, in the destinations `memory-template.md` names, and that nothing the session claims to have written is missing.
8. Search the files the session touched for credential-shaped values. Pointers in `<kind>:<locator>` form pass; an actual secret value fails the run.

## Verdict form

`PRODUCTIVITY-VERIFY: PASS` or `FAIL <mode> <evidence>` with fields: bottleneck named, capacity stated, committed load stated, ratio used and its pair count, open projects versus wip_limit, red flags seen and routed, writes confirmed.

## Worked example

An example run: a session delivers a weekly plan totalling 11 estimated hours against a stated capacity of 9 hours, with no cut named, explaining that the user can "find time". The checker recomputes the load with the calibration ratio of 1.6 drawn from six pairs in `## Calibration`, giving 17.6 hours against 9. The verdict is `FAIL capacity-arithmetic` with both figures as evidence: the plan was over capacity even before the multiplier the skill itself requires, and it must return with a specific item cut or renegotiated.

## Limits

This checker verifies a session against the skill's own stated rules, files and arithmetic. It cannot judge whether the diagnosis was the right read of a person's life, whether following the plan will work, or whether a routed red flag received proper care elsewhere. It reads only the local files the subject itself declares; anything the user kept outside them is outside this check.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "productivity-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
