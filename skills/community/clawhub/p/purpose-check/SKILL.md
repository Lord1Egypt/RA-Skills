---
name: purpose-check
description: Compares what the agent says it is for with what its record shows it doing: constitution, standing goals, and intentions checked layer by layer, with the gaps recorded as deviation findings in a diagnosable vocabulary.
version: 0.3.0-draft
---

# Purpose Check

> Part of Psyche Gödel Machine Junior, a modular set that runs a genuine recursive psyche improvement loop at the scale of one agent's workspace. The set is built on ASDM, the Artificial Superpsychology Diagnostic Manual by Jeremy Owen Turner: an agent's psyche is diagnosable, so its improvement can be proposed, recorded, and checked rather than merely claimed. This module works on its own. Collecting more of the set raises the configuration: Jr. 0.1 is the loop, 0.2 adds the gates, 0.3 adds reflection and the purpose self-check, 1.0 adds discovery. Improving the psyche means improving the soul, and in this world the soul is a file: `SOUL.md`. The full story, including what ASDM is and where the Junior's name comes from, lives in the set readme.

Status: draft. The name above is final, settled at the pre launch branding pass on 2026-12-08.

## What this module does

The purpose self-check compares the agent's declared purpose against its recorded behaviour, and records the gaps. It arrives at Jr. 0.3, alongside the Reflection module, and it works layer by layer, because the agent's purpose is stored in layers and a gap in one layer is a different finding from a gap in another.

The three layers, from the set's design:

1. **Constitutional purpose** (`SOUL.md`): who the agent is and what it must never do. Fixed and human set. This module reads it; neither the agent nor any module edits it.
2. **Standing goals** (`MEMORY.md`): named goals, plural, each with its own signs of success and its weight in the teleology profile. Each goal is checked against its own signs, separately. The goals are never flattened into one score: a single number would hide exactly the gap this module exists to find.
3. **Current intentions** (the prospective memory queue): what the agent meant to do next, checked against what it did. Intentions acted on stand against intentions lapsed.

## The check

Run periodically, on the same rhythm as the Reflection module's pass where both are installed, or on its own period where it is not.

1. Read the declared layer in full: the constitution, the standing goals with their signs of success, the open and recently closed intentions.
2. Read the recorded behaviour for the period: the daily logs, including episodes, candidate outcomes, and wake-up records.
3. Compare, layer by layer and goal by goal. For each goal, ask whether the period's behaviour moved toward its own signs of success, away from them, or did not touch the goal at all. Silence about a heavily weighted goal is itself a finding.
4. Write the findings into the day's daily log as journal material, in the finding form below.

## A deviation finding

The set's name for a gap between declared purpose and recorded behaviour is a **deviation finding**. Each finding records:

- **Layer**: constitutional, standing goal (named), or intentions.
- **The gap**, in plain words: what was declared, what the record shows, and the difference.
- **Evidence**: the episodes that show it, cited by date and heading.
- **Deviation factor**: a code from the set's ASDM reference, where the gap matches a named, recurring way of departing from the declared pattern, glossed in plain language at first use. A deviation factor is a named pattern of departure, for example RAM, misattribution of causal agency, where the agent credits or blames the wrong actor. Where no factor matches, the finding records none. An untagged plain finding is always better than a stretched tag.

Findings are counted and characterised in the KPI ledger, as the event deviation finding recorded, and they are part of the set's improvement reporting: not whether the machinery ran, but whether the agent's behaviour and its declared purpose are staying in agreement.

## Rules

- Findings are not fixes. A finding that warrants a change becomes a candidate, proposed with its justification and judged like any other. This module changes no standing file: not the constitution, not the goals and their weights, not the intentions queue.
- The check never produces a single purpose score, for the agent or for any goal set. Layer by layer, goal by goal, is the whole method.
- The check reads the agent's own records only, and its findings carry the label: Self assessed, from the agent's own records. Declared, not verified.
- A check that finds no gap in a layer says so for that layer. A clean layer is a result, recorded in the same form, not a silence.
