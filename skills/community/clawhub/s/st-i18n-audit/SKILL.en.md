---
name: i18n-audit
description: "Checks localisation: mixed languages, unfilled placeholders, wrong locale, date and number formatting per locale. Deterministic offline audit, it does not invent facts. Keywords: locale, i18n, audit."
license: MIT
---

# Localisation audit (i18n-audit)

## When to use

- Russian and English got mixed in one text block
- the template still has unfilled placeholders
- numbers or dates are formatted not per locale rules
- the configured locale must match the content language

## How to use

```bash
python3 scripts/i18n_audit.py --file page.txt --locale ru
```

```bash
python3 scripts/i18n_audit.py --file page.txt --json
```

```bash
python3 scripts/i18n_audit.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| detects mixed languages in one text block | implemented |
| detects unfilled placeholders like {name} | implemented |
| checks that the configured locale matches the text | implemented |
| checks number format: decimal separator and grouping | implemented |
| checks date order (DMY or MDY) per locale | implemented |
| gives a localisation score and a list of findings | implemented |


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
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

- the text is already translated and checked by a human
- you need spelling or meaning checks, not locale checks
- you need the strings translated, not only audited

## Limits

- works on flat text or HTML-like templates, without a full DOM parser
- Russian locale rules live in scripts/locales.json, not in the code
- does not check facts or the meaning of a translation

Portfolio block: dev — Dev & quality.
