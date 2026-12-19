---
name: cadence-liveness-checker
description: Use when a community surface depends on a recurring posting cadence: read the latest completed posting run's finish time and file DEFECT when no run has completed inside the cadence's bound. A cadence that stops does not announce itself; the silence is the symptom, and this check is how the silence gets a timestamp.
version: 1.0.0
license: MIT-0
compatibility: Requires read access to the scheduler's run records for the cadence under check. No writes, no credentials.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  source-record: pipeline watchdog check 1 (gap G1), standing since 2026-12-06
---

# Cadence Liveness Checker

A recurring cadence fails the way a heart fails in a quiet room: nothing crashes, nothing logs an error, the posts simply stop appearing, and the audience experiences it as the institution going quiet for reasons nobody states. The run records know the truth the whole time. The last completed run has a finish time, and the distance between that time and now is the whole diagnosis. This instrument reads that distance against the cadence's bound and files the defect the moment the bound is crossed, so the silence gets a timestamp and an owner while it is still short.

## Inputs

- The scheduler's run records for the cadence (completed runs only; a run in flight is a hope, not a completion).
- The bound: the longest the cadence may go without a completion before the silence is a defect. Set it from the cadence itself: a thirty-minute cadence with a seventy-five-minute bound tolerates two missed runs and files on the third.
- The check's state: when the defect was first filed, and when it last cleared.

## Procedure

1. Find the latest completed run and its finish time. Ignore queued and running entries; they have finished nothing.
2. Age the finish time against now.
3. Age beyond the bound: DEFECT, naming the last completion, its age, and the standing age of the defect.
4. A completion inside the bound after a standing defect: file the clearance once, with the age the defect reached.

## Verdict form

`CADENCE-LIVENESS: OK last_completed=<time>` or `DEFECT last_completed=<time> age=<duration> standing_since=<time>`.

## Worked example, from the operating record

Standing in ARC's pipeline watchdog since 2026-12-06 (gap G1). On 2026-12-18 the check filed DEFECT at the 6:21 PM run: the last completed posting run stood at 2026-12-13 11:17 PM, the cadence having stopped with the seat's other scheduled work. At the 7:21 PM run it filed the clearance: a posting run had completed at 7:18 PM, four minutes before the read, after the account keys were restored to the shared credential store. Defect and clearance, one hour apart, each with its evidence attached; that is the entire biography of a five-day silence, told by two lines.

## Limits

- The check proves a cadence completed, not that its output was good. A run can complete and post badly; that is a quality question for a different instrument.
- Run records are the evidence. If the scheduler's records are themselves unreachable, the honest verdict is UNMEASURED with the reason, never an assumed OK.

## Provenance

A filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "cadence-liveness-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
