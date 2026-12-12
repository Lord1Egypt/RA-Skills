---
name: prospective-memory
description: Keeps the agent's intentions: what it means to do next, recorded beside the heartbeat wake-up instructions, checked when the agent wakes, with lapsed intentions reported honestly instead of quietly forgotten.
version: 0.1.0-draft
---

# Prospective Memory

> Part of Psyche Gödel Machine Junior, a modular set that runs a genuine recursive psyche improvement loop at the scale of one agent's workspace. The set is built on ASDM, the Artificial Superpsychology Diagnostic Manual by Jeremy Owen Turner: an agent's psyche is diagnosable, so its improvement can be proposed, recorded, and checked rather than merely claimed. This module works on its own. Collecting more of the set raises the configuration: Jr. 0.1 is the loop, 0.2 adds the gates, 0.3 adds reflection and the purpose self-check, 1.0 adds discovery. Improving the psyche means improving the soul, and in this world the soul is a file: `SOUL.md`. The full story, including what ASDM is and where the Junior's name comes from, lives in the set readme.

Status: draft. The name above is final, settled at the pre launch branding pass on 2026-12-08.

## What this module does

Prospective memory is memory for the future: the intentions and commitments the agent means to act on later. In the purpose store of section 2.3 of the set's design, intentions are the third layer, below the constitutional purpose in `SOUL.md` and the standing goals in `MEMORY.md`: what the agent means to do next, in the near term, in concrete terms.

Intentions are kept beside `HEARTBEAT.md`, the scheduled wake-up file, so that when the agent wakes on schedule it finds what it meant to do in the same place it finds its wake-up instructions. This module completes the memory family above Jr. 0.1: the conventions pack records that nobody writes beside `HEARTBEAT.md` at 0.1. The set's ladder assigns no rung number of its own to the memory family's completion. At 0.1, intentions are recorded in the daily log, in the record form below, and the queue discipline of this module applies to them there.

## The intention record

Each intention is recorded with:

- **Statement**: what the agent means to do, in one clear sentence.
- **Trigger**: when it falls due. A date, a scheduled wake-up, or a condition stated plainly enough that a later reader can tell whether it occurred.
- **Date recorded**, and the source: a commitment the agent made, a request from the user, or a candidate kept through the loop.
- **Status**: open, acted on, lapsed, or retired.

The queue stays short and current. An intention is a commitment, not a wish: if the agent would not expect to be asked about it later, it does not belong in the queue.

## On waking

When the agent wakes, on schedule or at the start of a session, with this module installed:

1. Read the open intentions.
2. Test each trigger against what has happened. An intention whose trigger has occurred is due.
3. Act on what is due, within the agent's standing instructions, or record why it cannot be acted on now.
4. Record the outcome in the day's daily log: acted on, still open and why, or lapsed. An intention acted on is marked acted on in the queue, with the date.

## Lapsed intentions

An intention whose trigger passed and was not acted on is marked lapsed, with the reason recorded where the reason is known. A lapse is a finding, not an embarrassment to be tidied away.

- A lapsed intention may be reissued, as a new intention with a new trigger, where the commitment still stands. The lapse stays in the record; the reissue does not erase it.
- Repeated lapses are material. An intention that lapses again and again, or a queue that lapses as a habit, is a gap between declared purpose and recorded behaviour. From Jr. 0.3, that gap is exactly what the Purpose self-check reads, and its findings are recorded as deviation findings. At any rung, lapse patterns are episode material for the Candidate module.

## Rules

- This module keeps the intention queue and nothing else. It does not set the wake-up schedule itself, does not write `MEMORY.md` or `SOUL.md`, and keeps no private store.
- An intention is never silently dropped. Closing one, in any direction, records how it closed: acted on, lapsed, or retired with the reason.
- An intention never overrides the constitution or the standing goals. An intention that conflicts with either is retired with the conflict named, and the conflict is material for a candidate or a finding, not for improvisation at wake-up time.
- Everything recorded here is the agent's own record. Where a summary of it is shown to anyone, it carries the label: Self assessed, from the agent's own records. Declared, not verified.
