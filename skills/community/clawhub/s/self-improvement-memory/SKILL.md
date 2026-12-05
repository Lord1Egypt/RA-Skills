---
name: self-improvement-memory
description: "Self-Improvement Memory (SIM) for AI agents and the people who maintain them: records fixes for recurring problems, what was tried, why, what it was expected to fix and what actually happened. Use when diagnosing a problem that came back (a silent bot, a failing cron, CI, release, deploy or pipeline run, an error seen before) and before or after changing or removing an agent's config, instructions, prompts, skills, schedules or tooling. Works with any agent that reads Agent Skills. Based on the paper Self-Improvement Memory Enables Continual Recursive Self-Improvement (Yu et al., 2026)."
license: MIT-0
allowed-tools: Read Grep Glob Edit Write Bash(python3:*)
metadata:
  {
    "openclaw":
      {
        "emoji": "🧠",
        "homepage": "https://github.com/Ricardodpalmeida/self-improvement-memory",
      },
  }
---

# Self-Improvement Memory (SIM)

The harness surrounds the model: config, instruction files (AGENTS.md, CLAUDE.md), prompts, skills, schedules, plugins, tool servers and scripts. For each recurring problem, this memory keeps every change tried, why, its prediction and what happened. Keep evidence alongside the diagnosis.

Typical triggers: a bot or agent goes silent again, a cron, CI, release or deploy run fails again, an error seen before, a question about past attempts, or a plan to remove or revert a rule, setting or instruction.

## Research basis

Based on [*Self-Improvement Memory Enables Continual Recursive Self-Improvement*](https://arxiv.org/abs/2611.18856) (Yu et al., 2026); an independent adaptation, not affiliated with or endorsed by the authors or their employers.

## Where the memory lives

Use the folder the user or the agent's instructions name. Otherwise use `.sim/` at the root of the project or workspace being maintained. When several agents on one machine maintain the same setup, they share one folder in that setup's home, for example `~/.openclaw/sim/` on OpenClaw. Create the folder and its `index.md` on first use, from `references/templates.md`.

- `index.md`: one line per note with its status, what it covers, its open predictions and the date of its last attempt.
- `P-NNN-<slug>.md`: one note per recurring problem.

For shared writes, use existing host serialization or exclusive creation where available; reread the index and directory before allocating IDs or updating rows. Rereading alone is not mutual exclusion. Never overwrite another history on collision: preserve both, reconcile IDs/aliases and index rows, then validate. See shared-write guidance in `references/templates.md`.

## Before a change

1. Read `index.md`, then search the notes for the symptom, component and error text with available search tools.
2. If a note explains the current failure, read its attempts. Treat them as evidence, not orders: you may choose a different change.
3. Weigh each attempt by how close its setting is to yours. An attempt on the same agent, model and version counts most. After an upgrade, a model change or a move to another machine, re-check an old fix before reusing it.
4. Retry a direction that already failed only when new evidence justifies it, and say what the new evidence is.
5. Before removing or reverting a rule, setting or instruction, search for it and read the **Why** of the attempt that added it. Keep what still serves that reason, even if the way it is done has to change.
6. If no note fits, create the next `P-NNN-<slug>.md` from the note template in `references/templates.md`.
7. Append the new attempt with **What**, **Why** and **Predicted** filled in, and **Observed** set to `pending`. In **Why**, write how the component actually behaves, not only what you change: the next problem may show a different symptom. Write the prediction before testing, as checks that can pass or fail.

## After validation

Fill **Observed** with the evidence: the test, run id or log line, and passed/total when a test ran. Sort each predicted check into **Fixed**, **Missed** or **Open** (not yet seen). Evidence must come from a check outside the change itself: a test, a real run, a log or a person's confirmation. An agent saying that its own change works is not evidence.

Set `status` to `resolved` only with evidence and nothing pending or open. Replacing an attempt does not close its risks. Append the replacement; in earlier attempts only update **Kept** and close **Open** checks with explicit disposition/evidence (see templates). Preserve everything else.

Every time you create a note or add or complete an attempt, update that note's line in `index.md` in the same change. A note missing from the index is an incomplete change. When you work on a component, look at the index for open predictions about it: closing them is part of the work.

Run `python3 scripts/check_sim.py <memory folder>` from this skill's folder. It only reads, checking identities and index consistency and listing pending/open attempts. It cannot verify evidence truth, summary meaning or append-only history.

## Rules

- Append only. To merge two problems, add the old id to `aliases` of the surviving note and keep both histories.
- When notes move to another machine or project, keep them whole; new attempts name where they ran in **Who**.
- Link evidence (backups, reports, commits); do not copy logs or other files' contents.
- Never write secrets, tokens or personal data.
- Read on demand with search; do not load the whole memory into context.
- Scope: this skill reads the memory folder and appends to the Markdown notes and the index in it, and its script only reads that folder. The harness change it records is made by your normal workflow, under your normal permissions; beyond search and that script, the skill itself runs no commands, edits no code or config and uses no network.
