---
name: seo-audit
description: "Audits an HTML page for technical SEO issues: title, description, canonical, robots, viewport, Open Graph, lang, heading order, image alt and anchor text. Returns findings prioritised P0-P2. Keywords: technical SEO, seo audit, on-page seo check."
license: MIT
---

# SEO Audit — technical page audit

## When to use

- check an HTML page before publishing: title, description, canonical, viewport, alt;
- get technical findings with a priority order: what to fix first;
- check heading hierarchy, Open Graph and page language;
- feed a page into the SEO audit recipe.

## Usage

```bash
python3 scripts/seo_audit.py --file page.html
```
```bash
python3 scripts/seo_audit.py --file page.html --json
```
```bash
python3 scripts/seo_audit.py --demo
```

## What it does

- `--file FILE` — HTML file to check;
- `--out FILE` — save a Markdown report;
- `--json` — JSON output;
- `--demo` — offline example;
- `--self-test` — self test.

Checks title presence and length, description, canonical, robots, viewport, Open Graph, lang attribute, a single H1, heading order, alt on every image and non-empty anchor text. Returns findings with priority P0 (breaks indexing), P1 (hurts ranking) and P2 (minor), plus an overall score.


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

0 — success; 1 — input error; 2 — critical (P0) findings.

## Limitations

- Python 3.12 standard library only
- Runs offline, no network and no API keys
- Static markup analysis only: no JavaScript execution, no server response checks
- Does not check speed, links or crawler behaviour
