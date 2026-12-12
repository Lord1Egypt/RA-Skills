---
name: episodic-memory
description: The kept episode record for agents: the dated daily logs as the agent's memory of what happened, with a record standard that makes episodes findable, citable, and safe to build improvement on.
version: 0.1.0-draft
---

# Episodic Memory

> Part of Psyche Gödel Machine Junior, a modular set that runs a genuine recursive psyche improvement loop at the scale of one agent's workspace. The set is built on ASDM, the Artificial Superpsychology Diagnostic Manual by Jeremy Owen Turner: an agent's psyche is diagnosable, so its improvement can be proposed, recorded, and checked rather than merely claimed. This module works on its own. Collecting more of the set raises the configuration: Jr. 0.1 is the loop, 0.2 adds the gates, 0.3 adds reflection and the purpose self-check, 1.0 adds discovery. Improving the psyche means improving the soul, and in this world the soul is a file: `SOUL.md`. The full story, including what ASDM is and where the Junior's name comes from, lives in the set readme.

Status: draft. The name above is final, settled at the pre launch branding pass on 2026-12-08.

## What this module does

Episodic memory is memory of what happened: the agent's own past, in order. In this set it lives in the dated daily logs, `memory/YYYY-MM-DD.md`, and nowhere else. This module is the record standard for those logs: how entries are formed, how they are cited, and how they are read back, so that the record stays trustworthy enough to build improvement on.

The division of labour with the Journal module is simple. The Journal module is the habit of writing entries at the close of an interaction. This module is the standard the entries follow, whether they were written by the Journal module, by another skill that uses the native logs, or by hand. Either module works without the other.

## The record standard

- One file per day, named by date: `memory/YYYY-MM-DD.md`.
- One entry per episode, under a level two heading that names the episode specifically.
- Entries are appended in the order they are written and are never edited, reordered, or deleted. Corrections are new entries that cite the entry they correct, by date and heading.
- Each entry separates what happened, what the agent did, and what the agent noticed about its own handling. Facts and the agent's readings are never blended in one sentence without the reading being marked as a reading.
- Uncertainty is recorded as uncertainty. An entry that guesses presents itself as fact only by failing this standard.

## Citing episodes

Later work cites an episode by date and heading: `2026-12-04, "Draft sent to the wrong thread"`. Candidate records, lesson records, and survival reviews all cite episodes this way. A claim about the agent's past that cannot be tied to a citable entry is treated as unrecorded, not as false and not as true.

## Reading back

When the agent needs its past, for example to answer what happened, to prepare a candidate, or to check whether a failure recurred:

1. Start from the dates in question and read those daily logs in full. The logs are short by design.
2. Widen the date range before reaching for summaries. The daily logs are the record; `MEMORY.md` is the curated digest, and where the two disagree, the dated entry is the evidence.
3. Report what the record shows, including its gaps. A missing entry is a finding, not an embarrassment to be papered over.

## Rules

- This module governs the daily logs only. It does not curate `MEMORY.md` (the Semantic memory module's work) and does not propose or judge candidates.
- No private index, database, or side file. Findability comes from dates, headings, and plain text search, which is what makes the record swappable with every other native file skill in the ecosystem.
