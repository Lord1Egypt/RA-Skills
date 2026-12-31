# Schema migration plan — sql-migration-planner

S.T. skill from the "Data & analytics" block (data).

Builds a schema migration plan: up/down steps, backward compatibility and lock estimates. Deterministic offline parsing, it does not invent facts and executes nothing.

## Features

- parses a change description into a list of operations
- gives an up step and a down step for every operation
- checks backward compatibility between steps
- estimates the lock time by operation type
- marks irreversible steps that need a backup
- produces a plan with a maintenance window flag

## Install

```bash
cp -r sql-migration-planner ~/.agents/skills/
python3 scripts/sql_migrate.py --self-test
```

## Examples

```bash
python3 scripts/sql_migrate.py --spec migration.md
python3 scripts/sql_migrate.py --spec migration.md --json
```

## Documents

- `SKILL.en.md` — skill description for the agent
- `scripts/sql-migration-planner.py` — working script (Python 3.12, standard library only)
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
