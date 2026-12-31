---
name: plan-verification-check
description: "Разбирает бриф на требования, строит план задач и критерии приёмки, показывает расхождения между требованиями и проверками. Собственный оффлайн-слой над нашими скиллами. Use when you need to turn an idea into a verifiable plan: requirements → tasks → acceptance criteria → gap report. Keywords: plan, requirements, acceptance criteria, spec."
license: MIT
---

# Plan Verify — plan with acceptance checks

Our own offline layer on top of our skills: a brief becomes requirements, requirements become tasks
with acceptance criteria, and the run ends with a gap report. The "spec-driven planning" idea
(Spec Kit, MIT) was used as a reference; all code and text here are original.

## When to apply

- There is a brief and starting feels risky: it is unclear what to actually do.
- You need to break a task into verifiable pieces without losing a part of it.
- Before delivery: show that every requirement has an acceptance criterion.
- You want the planning skills tied to verification, not to a to-do list.

## Options

```bash
python3 skills/plan-verification-check/scripts/plan_verify.py --spec brief.md [--out .st/] [--json]
python3 skills/plan-verification-check/scripts/plan_verify.py --demo
```

- `--spec` — the brief (md/txt). Lines with list markers, numbering or the prefixes
  "Требование", "Ожидание", "НЕОБХОДИМО" are treated as requirements.
- `--out` — artifacts directory (default `.st/`): `plan.md` and `plan.json`.
- `--json` — print JSON to stdout.
- `--demo` — offline sample on a built-in brief.

Exit codes: `0` — plan built, `2` — file not found or missing arguments,
`3` — no requirements recognised (empty brief or unexpected format).

## How it works

1. Parse the brief into requirements: strip list markers, numbering and hint prefixes.
2. Classify each requirement by type — UI, Integration, Data, Performance, Observability,
   Quality, Documentation, Feature — from keywords.
3. Set the priority: high (security, payments, access, data loss), medium, low.
4. Build one task per requirement with acceptance criteria (two, chosen by requirement type).
5. Summarise: tasks per type, tasks per priority.
6. Find gaps: no requirements at all, fewer than two criteria for a requirement.
7. Emit the plan (markdown or JSON) plus the gap list.

## Rules and why

- **The requirement type drives the criteria**: for UI the empty state and the error matter, for data
  the round-trip and other users, for an integration the call and the degradation.
- **A criterion must be checkable**: "it works" is not a criterion, "the request goes out and the
  error does not break the flow" is.
- **Priority follows risk, not volume**: payments and security rank above convenience.
- **Gaps are shown, not hidden**: an empty plan signals that the brief was not parsed.


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Limitations

- The brief is parsed as text: requirements are worded, not tagged.
- Criteria are templates per type; concrete numbers and APIs must be added by hand.
- The plan does not check whether tasks are done — that is the next layer (build and run checks).

## Common mistakes

- A brief that mixes tasks and requirements — move tasks to their own section.
- A requirement shorter than 8 characters is skipped.
- Running without `--spec` and without `--demo` — exit code `2`.
