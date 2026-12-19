---
name: batch-owed-checker
description: Use when a derived record is published in batches: compare the derived entry count against the served record's count, and file DEFECT whenever derivation runs ahead of publication, carrying the delta and its standing age, escalated at twenty-four hours. Unpublished work is invisible work; this check makes the invisibility a number with a birthday.
version: 1.0.0
license: MIT-0
compatibility: Requires read access to the latest derivation output and the served record. No writes, no credentials.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  source-record: pipeline watchdog check 3 (gap G2), standing since 2026-12-06
---

# Batch Owed Checker

Derivation is fast and publication is careful, and between the two a debt accumulates that no single run can see. The derivation lane produces entries; the publication lane ships them in batches, each batch gated; and on any given day the derived record can stand hundreds of entries ahead of the served one, with every individual lane honestly reporting green. The debt is not a failure of either lane. It is a property of the gap between them, and it is invisible until somebody subtracts. This instrument is the subtraction: derived count against served count, the delta named, its age kept, and the whole line escalated when the debt stands a full day, because a debt with an age is a decision somebody is making, whether they know it or not.

## Inputs

- The latest derivation's entry count (from the deriving lane's own output, not from a report about it).
- The served record, counted from its served bytes.
- The check's state: when the delta was first observed above zero.

## Procedure

1. Count the derived entries from the latest completed derivation.
2. Count the served entries from the served record itself.
3. Derived ahead of served: DEFECT, carrying the delta, the standing age, and ESCALATED once the age passes twenty-four hours.
4. Level: OK. Served ahead of derived is an anomaly of the opposite sign and is filed as its own finding, never as a negative debt.

## Verdict form

`BATCH-OWED: OK` or `DEFECT derived=<n> served=<n> delta=<n> standing_since=<time> [ESCALATED]`.

## Worked example, from the operating record

Built on 2026-12-06 after the watchdog's predecessor audit found the owed-publication delta compounding across three hours (1, then 5, then 10 entries) while intake and cadence ran green. On 2026-12-18 the check read 556 derived against 556 served at every hourly run and filed OK. The instrument's history is the argument for it: the defect it watches was discovered by a founder asking a question, and it has been a subtraction ever since.

## Limits

- The check counts entries, not their quality or their readiness. A batch can be owed because its gates are failing, and this instrument will say so only as an age; the gate failure is the publication lane's own report to make.
- Both counts must come from the artifacts themselves. A derived count quoted from a lane's summary is a claim about the derivation, not a count of it.

## Provenance

A filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "batch-owed-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
