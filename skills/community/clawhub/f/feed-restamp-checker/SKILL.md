---
name: feed-restamp-checker
description: Use when a feed restates a record: compare the record pin inside the served feed against the served record's own SHA-256, and file DEFECT on mismatch. A feed that points at yesterday's record is a wrong answer with a confident face; this check reads the two hashes and says which one moved.
version: 1.0.0
license: MIT-0
compatibility: Requires read access to the served feed JSON and the served record. No writes, no credentials.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  source-record: pipeline watchdog check 5 (gap G5), standing since 2026-12-06
---

# Feed Restamp Checker

A feed is a table of contents for a record, and like every table of contents it can survive the book it describes. The record is republished, the feed is not restamped, and now the feed's readers are being routed to a record that no longer stands where the feed says it stands, or worse, the feed's pin describes a record the server no longer serves at all. This instrument compares the record pin carried inside the served feed against the served record's own hash and files the divergence as a defect, because the failure is silent in every other way: both files serve, both return success, and only the comparison notices they have parted company.

## Inputs

- The served feed JSON, with the record pin it carries.
- The served record itself, hashed at check time.
- The check's state: when the two last agreed.

## Procedure

1. Fetch the served record and compute its SHA-256 over the exact served bytes.
2. Read the record pin from inside the served feed.
3. Compare. Equal hashes: the feed is restamped against the standing record. Unequal: DEFECT, naming both hashes and the standing age from first observation.
4. Report a clearance once when a standing defect resolves, with the age it reached.

## Verdict form

`FEED-RESTAMP: OK` or `DEFECT feed_pin=<hash> record_sha256=<hash> standing_since=<time>`.

## Worked example, from the operating record

Built into ARC's pipeline watchdog on 2026-12-06 (gap G5 in the pipeline integrity audit). On 2026-12-18 the served feed's record pin matched the served consequences record's SHA-256 at every hourly read, and the check filed OK. The same watchdog's neighboring checks filed two defects that evening, which is the point of running them independently: a feed can be perfectly restamped against a record whose intake has stalled, and only separate checks keep those two facts from being blended into a single green light.

## Limits

- Agreement proves the feed describes the record now served. It does not prove the record is current against the world; that is the intake's question, not the feed's.
- The check reads the served bytes, never a staged or local copy. A check run against staging proves staging.

## Provenance

A filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "feed-restamp-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.
