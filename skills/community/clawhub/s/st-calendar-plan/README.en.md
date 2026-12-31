# Calendar plan — calendar-plan

S.T. skill from the "Ops & processes" block (ops).

Builds a calendar plan: work windows, deadlines, dependencies and a plan for N weeks. Deterministic offline parsing, it does not invent facts.

## Features

- parses a task list: duration, deadline, dependency
- schedules tasks with dependencies respected
- takes work windows and blocks into account
- builds a plan for N weeks from a base date
- finds conflicts with deadlines
- handles cyclic dependencies without hanging

## Install

```bash
cp -r calendar-plan ~/.agents/skills/
python3 scripts/calendar_plan.py --self-test
```

## Examples

```bash
python3 scripts/calendar_plan.py --spec tasks.md --weeks 4
python3 scripts/calendar_plan.py --spec tasks.md --json
```

## Documents

- `SKILL.en.md` — skill description for the agent
- `scripts/calendar-plan.py` — working script (Python 3.12, standard library only)
- `examples/demo.md` — input and output example


## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** none — the skill writes nothing to disk;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT
