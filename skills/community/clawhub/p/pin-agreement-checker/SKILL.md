---
name: pin-agreement-checker
description: Use when a published surface restates a register it does not own: compare the pin a served dispatch or ticker carries against the live register file's own hash, and file DEFECT on any mismatch, with the standing age. A pin is a promise that two copies are one record; this check is how the promise gets audited.
version: 1.0.0
license: MIT-0
compatibility: Requires read access to the served JSON surfaces and the live register file. No writes, no credentials.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  source-record: pipeline watchdog check 4 (gap G4), standing since 2026-12-06
---

# Pin Agreement Checker

Two copies of one register are a liability until they are proven to be the same copy. A workshop dispatch, a ticker, a snapshot: each restates the register for its own readers, and each carries a pin, the hash of the register as it stood when the restatement was made. When the register moves and the restatement does not, the pin is the only thing that admits it. This instrument compares the pins a served surface carries against the live register's own hash and files the mismatch as a defect with an age, because a drift nobody ages is a drift everybody eventually quotes as current.

## Inputs

- The served surface's JSON (a dispatch, a ticker, or any artifact that restates the register and carries its pin).
- The live register file, hashed locally at check time.
- The check's own state: when each surface's pin last agreed.

## Procedure

1. Hash the live register file (SHA-256 over its exact bytes).
2. Read the pin from each served surface under check.
3. Compare byte for byte. Agreement is agreement; there is no tolerance band, because a pin that almost matches is a different register.
4. On mismatch, file DEFECT naming the surface, the served pin, the live hash, and the standing age measured from the first check that observed the mismatch.
5. On agreement after a standing defect, file the clearance once, with the age the defect reached.

## Verdict form

`PIN-AGREEMENT <surface>: OK` or `DEFECT served=<pin> live=<hash> standing_since=<time>`. The verdict names both hashes in full; a verdict that says "mismatch" without the two values is a claim, not a check.

## Worked example, from the operating record

This check runs hourly in ARC's pipeline watchdog, where it was built on 2026-12-06 after a publication delta was found compounding unreported. On 2026-12-18, across the evening's runs, the served Dispatch pin and the served ticker pin both agreed with the live register file at every read, and the check filed OK each time. Its value that day was not the OK; it was that a disagreement would have been filed within the hour, with the two hashes attached, instead of being discovered by a reader.

## Limits

- The check proves the restatement matches the register it pins. It says nothing about whether the register itself is fresh; freshness is a different check with a different instrument.
- A surface that carries no pin cannot be checked by this instrument. The finding there is the missing pin, and it should be filed as such.

## Provenance

A filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "pin-agreement-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
