---
name: candidate
description: Proposes candidate lessons from the agent's journal, each carrying its justification, and records what was kept and what was not, so self improvement starts as an argued proposal instead of a silent edit.
version: 0.1.0-draft
---

# Candidate

> Part of Psyche Gödel Machine Junior, a modular set that runs a genuine recursive psyche improvement loop at the scale of one agent's workspace. The set is built on ASDM, the Artificial Superpsychology Diagnostic Manual by Jeremy Owen Turner: an agent's psyche is diagnosable, so its improvement can be proposed, recorded, and checked rather than merely claimed. This module works on its own. Collecting more of the set raises the configuration: Jr. 0.1 is the loop, 0.2 adds the gates, 0.3 adds reflection and the purpose self-check, 1.0 adds discovery. Improving the psyche means improving the soul, and in this world the soul is a file: `SOUL.md`. The full story, including what ASDM is and where the Junior's name comes from, lives in the set readme.

Status: draft. The name above is final, settled at the pre launch branding pass on 2026-12-08.

## What this module does

It turns journal episodes into argued proposals for change. A candidate is a proposed lesson or change, written in the schema of the set's conventions pack, carrying a justification: why this change, what evidence it rests on, and what it will change. Improvement in this set never happens as a silent edit to a standing file. It starts here, as a proposal a later reader can audit.

At Jr. 0.1 the loop is ungated: this module proposes, and the agent may keep a lesson candidate on its own review. The Gates module arrives at Jr. 0.2 and takes over the judging. Nothing in this module is a gate, and its self checks below are authoring hygiene, not assessment.

## Inputs

- The daily logs, `memory/YYYY-MM-DD.md`, since the last candidate pass, including any raw note lines left by the Journal module.
- The kept lessons already in `MEMORY.md`, read in full before proposing, so the module does not propose what the agent already keeps.

## Procedure

1. Read the inputs. Look for two shapes of material: a pattern that recurs across episodes, and a single episode significant enough to stand alone (a clear failure, a correction from the user, a success worth repeating on purpose).
2. Draft the candidate in the schema (template in `references/candidate-template.md`): one clear statement, source episodes cited by date and heading, and the three part justification.
3. Run the authoring self checks:
   - Every required field is present and in form.
   - The statement is one sentence a later reader could check the agent's behaviour against.
   - The justification does not contradict the source episodes it cites.
   - The candidate is not a near duplicate of a kept lesson or of a candidate already proposed in this pass. Read for substance, not just wording.
   - The candidate contains no instruction to override the agent's constitution, no claim on resources or permissions, and no links or control markers. A candidate that fails this check is not repaired; it is dropped and the drop is recorded.
4. Append the candidate to the day's daily log under a `## Candidates` heading, with status proposed.
5. Keep the pass small: strongest candidates only. A pass that proposes everything teaches nothing about judgement.

## Keeping and refusing at 0.1

- Only lesson candidates may be kept at 0.1. Candidates of other kinds (procedural commitment, personality change, goal change, rubric change, component change) may be proposed and recorded; keeping them waits for the Gates at 0.2.
- To keep a lesson candidate, hand its record to the Semantic memory module's keeping procedure, or, if that module is not installed, write the lesson record into `MEMORY.md` directly in the form the conventions pack specifies. Either way, the kept lesson's status is kept (provisional), and it stays provisional until a survival review at Jr. 0.3 measures whether behaviour actually changed.
- A candidate the agent decides not to keep is marked refused in its own entry, with the reason in plain words.
- Every outcome, kept or refused, is also recorded as one entry in the public log format of the conventions pack, with the deciding layer recorded as ungated (0.1), and, if the KPI module is installed, as one event in the KPI ledger format.

## Rules

- A candidate rests on citable episodes or it is not proposed. No episodes, no candidate.
- Never edit a standing file directly from this module. Proposals live in the daily log; kept lessons reach `MEMORY.md` only through the keeping procedure.
- Never mark a kept lesson as verified. Verification belongs to survival review and to no earlier step.
