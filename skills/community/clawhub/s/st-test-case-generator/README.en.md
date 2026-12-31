# Test case generator — test-case-generator

S.T. skill from the "Dev & quality" block (dev).

Generates test cases from a specification or fixture: given/when/then, a checklist and edge cases. Deterministic offline parsing, it does not invent facts.

## Features

- splits a specification into requirement sentences
- classifies requirements: rule, branch, negative, error, boundary, deadline
- generates cases in given / when / then form
- picks boundary values for numeric requirements
- builds a pre-release checklist
- numbers the cases and keeps a stable output order

## Install

```bash
cp -r test-case-generator ~/.agents/skills/
python3 scripts/test_gen.py --self-test
```

## Examples

```bash
python3 scripts/test_gen.py --spec spec.md
python3 scripts/test_gen.py --spec spec.md --json
```

## Documents

- `SKILL.en.md` — skill description for the agent
- `scripts/test-case-generator.py` — working script (Python 3.12, standard library only)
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
