---
name: track-work
description: Records tasks, follow-ups and promises in the tracker the project already uses, or as one Markdown note per task when it has none, with phase, priority, blockers, a reason and a checklist. Use when planning or starting work, when you find a limitation, shortcut or deferred bug, when you promise something for later, or when closing a task or a request with several points.
---

# Track work

Work that is not written down gets lost. Keep it in one tracker.

## Find the tracker first

Look in the project's instructions (its Project facts, if it has them), the README and the repository for what it
already uses: issues, a board, a TODO file, a tasks folder. Use that, in its own format, and never start a second one.
Only with none, use the notes below, and write where they live in the project's instructions.

## One note per task (the default)

A `tasks/` folder with one Markdown file per task. The file name is the title: short, starting with a verb.

```markdown
---
phase: todo          # planned | todo | in progress | done
priority: medium     # low | medium | high | critical
type: bug            # optional: feature | bug | chore
blocked_by:          # optional: titles of blocking tasks, as links
  - "[[Add login rate limit]]"
---
Why this task exists, in one to three sentences.

- [ ] a concrete step
- [x] a finished step
```

Links may be `[[wikilinks]]` or plain Markdown; the name must match the file name. Update an existing task before
creating a duplicate, advance `phase` as work progresses, and record a blocker when you find it. A bug is a `type`,
not a phase: it passes through the same phases as any task, and a "bugfix" phase would hide whether it is planned or
in progress.

## Follow-ups become tasks

Any limitation, shortcut, TODO, hard-coded value that deserves a setting, or deferred bug you find becomes its own task
at that moment, not a line in a summary, a code comment or a changelog. It gets `phase: planned`, a priority, the
reason and concrete steps, and `blocked_by` the parent when the parent is not done. The parent records one checked
item linking it (`- [x] handed to [[Follow-up title]]`), so the trail is visible.

## Promises and several points

Before you say "later", create the item (who does it, what starts it, a link to the evidence). Give each point of a
multi-point request its own item when it is raised, and at the end close each as delivered, decided or transferred:
[references/promises-and-closing.md](references/promises-and-closing.md).

## Traps

No task is needed for a fix of a couple of minutes inside the current change.

## Done when

Every checklist item is checked and the proof it names exists (a passing check, a merged change, a link). Set
`phase: done` last. Handing a task to someone: [hand-off-work](../hand-off-work/SKILL.md). Claims on shared work:
[coordinate-with-teammates](../coordinate-with-teammates/SKILL.md).

## Read more

- [references/promises-and-closing.md](references/promises-and-closing.md): when promising something for later, or
  closing a request with several points.
- [references/obsidian-board.md](references/obsidian-board.md): if the person wants the notes as a kanban board in
  Obsidian. The method above does not need Obsidian.
