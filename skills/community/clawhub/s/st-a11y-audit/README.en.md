# Accessibility audit — a11y-audit

S.T. skill from the "Dev & quality" block (dev).

Checks markup accessibility: image alt, field labels, contrast for reference pairs, heading order, focus, 44 px touch targets. Deterministic offline audit, it does not invent facts.

## Features

- detects images without alt and with an empty alt
- detects form fields without label or aria-label
- computes contrast for reference colour pairs
- checks heading order and the number of h1
- checks visible focus and the :focus style
- checks touch target size from 44 px

## Install

```bash
cp -r a11y-audit ~/.agents/skills/
python3 scripts/a11y_audit.py --self-test
```

## Examples

```bash
python3 scripts/a11y_audit.py --file page.html
python3 scripts/a11y_audit.py --file page.html --json
```

## Documents

- `SKILL.en.md` — skill description for the agent
- `scripts/a11y-audit.py` — working script (Python 3.12, standard library only)
- `examples/demo.md` — input and output example


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** none — the skill writes nothing to disk;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## License

MIT
