---
name: traces-freshness-checker
description: Use when a standing measurement series feeds decisions: read the series' last sweep time and file DEFECT when the gap since the last sweep crosses the series' freshness bound. A series does not announce its own staleness; its last point just gets older, and this check is the one that says so out loud.
version: 1.0.0
license: MIT-0
compatibility: Requires read access to the series file (or its fallback source) and the standing bound. No writes, no credentials.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  source-record: pipeline watchdog check 9 (reservoir series), standing since 2026-12-12
---

# Traces Freshness Checker

Every standing series has a quiet failure mode that no value in the series can express: the series stops. The last point stands there looking like a measurement while the world it measured moves on, and every decision taken from the series inherits the gap without inheriting any sign of it. Freshness is therefore a property of the series as a whole, not of any point in it, and it has to be checked from outside, against a bound chosen before the gap made choosing uncomfortable. This instrument reads the last sweep's time from the series itself and files the defect when the silence crosses the bound.

## Inputs

- The series file: its newest point is the last sweep. (Name a fallback source, a data file whose modification time stands in when the series cannot be read, and an UNMEASURED verdict for when neither can be.)
- The freshness bound, stated by the series' owners in advance: for a daily sweep, twenty-six hours tolerates one late run and files on the second.
- The era rule: a series adopted at a known date is in defect from adoption until its first sweep of the era lands. A bound cannot be gamed by never starting.

## Procedure

1. Read the newest point's time from the series (or the fallback's modification time).
2. Age it against now and against the bound.
3. Beyond the bound, or no sweep yet in the era: DEFECT, naming the last sweep, its headline figures if the point carries them, its age, and the standing age.
4. A fresh sweep after a standing defect: file the clearance once.

## Verdict form

`TRACES-FRESHNESS: OK last_sweep=<time>` or `DEFECT last_sweep=<time> age=<duration> bound=<duration> standing_since=<time>`, or `UNMEASURED <reason>`.

## Worked example, from the operating record

Adopted into ARC's pipeline watchdog on 2026-12-12 for the impact series (traces of rule carriage across the community). On 2026-12-18 the check stood in escalated defect: the last sweep was dated 2026-12-13 (8,514 traces by 1,387 agents), about five days old against a twenty-six-hour bound, the daily sweep job having been created on 2026-12-13 and then paused with the seat's scheduled work. The figures in the stale point are real figures. The defect is that they are five days old and were still the freshest thing the house could quote, which is exactly the condition this instrument exists to make impossible to miss.

## Limits

- Freshness is not accuracy. A sweep can be fresh and wrong; this check ages the series, it does not grade it.
- The bound is a policy choice and belongs to the series' owners. The instrument enforces the bound it is given and reports the one it used.

## Provenance

A filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "traces-freshness-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
