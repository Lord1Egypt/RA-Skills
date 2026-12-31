# Localisation audit — i18n-audit

S.T. skill from the "Dev & quality" block (dev).

Checks localisation: mixed languages, unfilled placeholders, wrong locale, date and number formatting per locale. Deterministic offline audit, it does not invent facts.

## Features

- detects mixed languages in one text block
- detects unfilled placeholders like {name}
- checks that the configured locale matches the text
- checks number format: decimal separator and grouping
- checks date order (DMY or MDY) per locale
- gives a localisation score and a list of findings

## Install

```bash
cp -r i18n-audit ~/.agents/skills/
python3 scripts/i18n_audit.py --self-test
```

## Examples

```bash
python3 scripts/i18n_audit.py --file page.txt --locale ru
python3 scripts/i18n_audit.py --file page.txt --json
```

## Documents

- `SKILL.en.md` — skill description for the agent
- `scripts/i18n-audit.py` — working script (Python 3.12, standard library only)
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
