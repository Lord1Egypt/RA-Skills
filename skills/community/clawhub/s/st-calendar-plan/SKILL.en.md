---
name: calendar-plan
description: "Builds a calendar plan: work windows, deadlines, dependencies and a plan for N weeks. Deterministic offline parsing, it does not invent facts. Keywords: locale, i18n, audit."
license: MIT
---

# Calendar plan (calendar-plan)

## When to use

- tasks with deadlines must be spread over weeks
- there are dependencies between tasks and the order matters
- you need to see what does not fit into the deadline
- work happens in windows: Mon-Wed, evenings

## How to use

```bash
python3 scripts/calendar_plan.py --spec tasks.md --weeks 4
```

```bash
python3 scripts/calendar_plan.py --spec tasks.md --json
```

```bash
python3 scripts/calendar_plan.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| parses a task list: duration, deadline, dependency | implemented |
| schedules tasks with dependencies respected | implemented |
| takes work windows and blocks into account | implemented |
| builds a plan for N weeks from a base date | implemented |
| finds conflicts with deadlines | implemented |
| handles cyclic dependencies without hanging | implemented |


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** none — the skill writes nothing to disk;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | success |
| 1 | bad input or missing file |
| 2 | problems found |

## When NOT to use

- real meetings and calendar invitations are needed
- you work with tasks in a tracker: Trello, Jira, Notion
- you need workload per person and team allocation

## Limits

- works with a text task list, without tracker integration
- working days and holidays are not taken into account, the calendar counts plain days
- does not optimise the plan by cost or priority

Portfolio block: ops — Ops & processes.
