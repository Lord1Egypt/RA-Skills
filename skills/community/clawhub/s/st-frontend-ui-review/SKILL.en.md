---
name: frontend-ui-review
description: "Static HTML/CSS review without a browser: accessibility, contrast, responsiveness, semantics. Keywords: frontend, accessibility, a11y, html, css, ui."
license: MIT
---

# Frontend UI — interface and accessibility review

## What it does

Takes an HTML file (plus optional CSS) and parses it with the built-in `html.parser`: language
attribute, heading order, image alternatives, form labels, accessible names for links and
buttons, contrast computed from `style` blocks and inline attributes, fixed widths and small
font sizes.

- `--strict` — non-zero exit code on critical findings.
- `--json` — machine-readable report.
- `--demo` — offline example on a built-in HTML sample.

## Запуск

```bash
python3 skills/frontend-ui-review/scripts/frontend_ui.py page.html
python3 skills/frontend-ui-review/scripts/frontend_ui.py page.html --json --strict
python3 skills/frontend-ui-review/scripts/frontend_ui.py --demo
```

## Демо

Разбирает готовый HTML: находит отсутствие lang, недоступные изображения, поля формы без подписей, низкий контраст и фиксированную ширину.

## Notes

The code and the texts of this skill are original and written from scratch; the licence is MIT. The skill works fully offline: standard library only, no API keys, no network calls.

## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.
