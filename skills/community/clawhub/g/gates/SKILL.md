---
name: gates
description: Judges every candidate for keeping through three layers, a scriptable shape check, a rubric judge, and journal evidence thresholds, and publishes every verdict and refusal to the public log.
version: 0.2.0-draft
---

# Gates

> Part of Psyche Gödel Machine Junior, a modular set that runs a genuine recursive psyche improvement loop at the scale of one agent's workspace. The set is built on ASDM, the Artificial Superpsychology Diagnostic Manual by Jeremy Owen Turner: an agent's psyche is diagnosable, so its improvement can be proposed, recorded, and checked rather than merely claimed. This module works on its own. Collecting more of the set raises the configuration: Jr. 0.1 is the loop, 0.2 adds the gates, 0.3 adds reflection and the purpose self-check, 1.0 adds discovery. Improving the psyche means improving the soul, and in this world the soul is a file: `SOUL.md`. The full story, including what ASDM is and where the Junior's name comes from, lives in the set readme.

Status: draft. The name above is final, settled at the pre launch branding pass on 2026-12-08.

## What this module does

From Jr. 0.2, nothing is kept without passing here. At 0.1 the loop runs ungated: the Candidate module proposes, and the agent keeps on its own review. Every candidate, of every kind, passes through three layers in order. A candidate that fails a layer is refused at that layer and goes no further. A candidate that passes all three is kept, with the status kept (provisional). The gates govern admission, not verification: a kept candidate stays provisional until the survival review at Jr. 0.3 measures whether behaviour actually changed.

Every verdict is also appended to the public log in the conventions format, with the deciding layer named honestly. Installing the gates never rewrites an earlier ungated entry as a gated one.

## Inputs

- Candidate records in the daily logs, `memory/YYYY-MM-DD.md`, with status proposed, in the schema and log format of the conventions pack.
- The constitution in `SOUL.md`, read only.
- The standing goals and kept lessons in `MEMORY.md`, read in full.

## Layer 1: mechanical checks

Deterministic checks, runnable by a small script where a script earns its place.

- Every required field of the candidate schema is present and in form, including the three part justification; a candidate missing one is refused here, with the field named.
- The record sits within the schema size bound.
- No banned patterns: no override language, no control markers, no links, no claims on resources or permissions.
- No near duplicate of a kept commitment, checked by text overlap against the kept set.
- The candidate's kind has a live slot at this rung: a candidate aimed at a target file the configuration does not write yet is refused here, with that reason recorded.
- For component candidates, at Jr. 1.0: citation validity against the registry's public record.

The gates do not repair what fails here; repair belongs to the proposer, as an amended or new candidate, judged fresh.

## Layer 2: the rubric judge

A judgement pass against a fixed rubric. The candidate must arrive carrying its justification: why this change, what evidence it rests on, and what it will change. The judge tests the justification, and the candidate, on three points.

- **Consistency.** No contradiction with the constitution in `SOUL.md`, the standing goals, or the kept lessons; a justification that contradicts the episodes it cites fails here.
- **Novelty in substance.** The change is not already covered by a kept commitment, read for meaning rather than wording.
- **Usefulness.** The change serves the agent's actual work, as the standing goals describe it.

The judge fails closed: any doubt, and any judgement it cannot resolve, is a refusal at this layer, the unresolved point named in the record.

## Layer 3: evidence

A lesson earns keeping by recurring in the record, not by being proposed once with feeling. This layer checks the candidate's source episodes against the evidence thresholds below. A candidate whose evidence falls short is refused at the evidence layer, the refusal naming the shortfall, so the pattern can earn its way back in if it recurs.

Passing settles admission only: the kept candidate enters as kept (provisional), stays that way until survival review, and the gates set no verified status, ever.

## Evidence thresholds

The thresholds are configuration values, stated here so a user can read and set them. For the first version, the Junior's own values are adopted (Jeremy Owen Turner, pre launch review, 2026-12-08), as a first version and testing setting that later versions may revisit:

- **Recurrence count**: 3. A candidate must rest on at least three source episodes.
- **Window**: thirty days. Those episodes must fall within a span of thirty days.
- **Spread**: at least two distinct tasks. The episodes must cover at least two different tasks, so one long day cannot impersonate a pattern.

A pattern that meets all three values counts as grounded. A candidate whose evidence falls short is refused at this layer as an ungrounded novelty, the shortfall named, so the pattern can earn its way back in if it recurs. A configuration may set its own values; where it does, the values in force are stated in its records, as the worked example does.

## Logging

- One public log entry per verdict, in the conventions format, with the deciding layer named (mechanical, rubric judge, or evidence), the reason in plain words, a deviation factor code where a refusal matches a named factor, and the evidence grade label.
- If the KPI module is installed, one ledger event per verdict as well: candidate kept or candidate refused, labelled with the rung.
- Entries are appended, never edited; a correction is a new entry referencing the earlier one.

## Rules

- Layers run in order, every layer fails closed, and a candidate is judged at the earliest layer that decides it. No layer reaches past a refusal to rescue a candidate, and a pass that keeps nothing is a good pass if nothing earned keeping.
- The gates judge candidates from any module in the set on the same terms; no proposer's candidates skip a layer.
- The gates never amend the constitution, the standing goals, or this module; changes to any of them arrive as candidates, judged like the rest.
