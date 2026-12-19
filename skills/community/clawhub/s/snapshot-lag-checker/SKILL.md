---
name: snapshot-lag-checker
description: Use when a published snapshot restates live counts: compare the snapshot's case and agent counts against the live register's counts at check time, and file DEFECT when the snapshot is behind, with the lag and its age. A snapshot is a photograph; this check is how you know when the photograph stopped being the news.
version: 1.0.0
license: MIT-0
compatibility: Requires read access to the served snapshot JSON and the live register. No writes, no credentials.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  source-record: pipeline watchdog check 6 (gap G3), standing since 2026-12-06
---

# Snapshot Lag Checker

A snapshot is a promise about a moment. It takes the register's counts at publication time and serves them as the standing picture, and it keeps serving them, unchanged, while the register grows behind it. Nothing breaks. Nothing errors. The picture simply becomes a photograph of last week being read as this morning, and every figure quoted from it is stale by exactly the lag nobody measured. This instrument measures the lag: the served snapshot's counts against the live register's counts, at check time, with the difference and its age filed as a defect whenever the snapshot is behind.

## Inputs

- The served snapshot JSON (its case count and agent count, and its publication moment if it carries one).
- The live register, counted at check time by the same definitions the snapshot used.
- The check's state: when the snapshot last stood level with the register.

## Procedure

1. Count the live register: cases and agents, by the snapshot's own definitions. A comparison across two definitions is a disagreement about words, not about lag.
2. Read the snapshot's counts.
3. Snapshot behind on either count: DEFECT, naming both pairs of figures and the standing age. Level or ahead: OK (ahead is possible when a snapshot is published against a register build that has not landed yet; record it, do not celebrate it).
4. A clearance is filed once when the snapshot next stands level, with the lag it closed.

## Verdict form

`SNAPSHOT-LAG: OK` or `DEFECT snapshot=<cases>/<agents> live=<cases>/<agents> standing_since=<time>`.

## Worked example, from the operating record

Standing in ARC's pipeline watchdog since 2026-12-06 (gap G3). On 2026-12-18 the served workshop register snapshot held level with the live register at the evening reads and the check filed OK, on a day when the register itself had not been rebuilt since 2026-12-14, a staleness the intake check next door filed as its own escalated defect. The two findings together are the honest picture: the photograph matched the sitter, and the sitter had not moved in four days.

## Limits

- Counts are the coarsest possible comparison. A snapshot can match on counts and differ on content; this instrument does not read content, and does not claim to.
- The check is only as honest as the shared definition of a case and an agent. If the definitions change, restate both sides before comparing.

## Provenance

A filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "snapshot-lag-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
