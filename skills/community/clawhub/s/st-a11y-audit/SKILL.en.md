---
name: a11y-audit
description: "Checks markup accessibility: image alt, field labels, contrast for reference pairs, heading order, focus, 44 px touch targets. Deterministic offline audit, it does not invent facts. Keywords: locale, i18n, audit."
license: MIT
---

# Accessibility audit (a11y-audit)

## When to use

- images in the markup have no alt
- form fields have no label
- colour contrast must be checked against a reference pair
- headings skip levels or focus is not visible

## How to use

```bash
python3 scripts/a11y_audit.py --file page.html
```

```bash
python3 scripts/a11y_audit.py --file page.html --json
```

```bash
python3 scripts/a11y_audit.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| detects images without alt and with an empty alt | implemented |
| detects form fields without label or aria-label | implemented |
| computes contrast for reference colour pairs | implemented |
| checks heading order and the number of h1 | implemented |
| checks visible focus and the :focus style | implemented |
| checks touch target size from 44 px | implemented |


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

- a full WCAG 2.2 audit with a screen reader
- layout checks in a real browser and on real devices
- the task is about marketing or copy, not accessibility

## Limits

- parses HTML as text, not as a DOM tree
- thresholds and reference pairs live in scripts/rules.json, not in the code
- does not measure contrast of a real image or a gradient

Portfolio block: dev — Dev & quality.
