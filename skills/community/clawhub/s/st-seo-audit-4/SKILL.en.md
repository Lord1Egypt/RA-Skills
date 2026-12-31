---
name: seo-audit-4
description: "The SEO audit in 4 steps recipe, built from five S.T. skills: technical audit, page structure and semantics, content check, then a client-ready PDF report. Offline, no API keys, deterministic. Keywords: SEO audit, page audit, SEO report, technical SEO."
license: MIT
---

# SEO audit in 4 steps

## When to use

- a client needs a page breakdown: what to fix and what to rewrite;
- accepting a landing page before ads go live;
- replaces four separate reports with one run and one PDF;
- runs with no network, no keys and no external services.

## Usage

```bash
python3 scripts/seo_audit_4.py --file page.html --out report.pdf
```
```bash
python3 scripts/seo_audit_4.py --file page.html --out report.md --md-only
```
```bash
python3 scripts/seo_audit_4.py --file page.html --keywords "flat, price, mortgage" --json
```
```bash
python3 scripts/seo_audit_4.py --demo
```

## What it does

Four steps, five skills:

1. `seo-audit` — technical markup audit, findings prioritised P0-P2.
2. `landing-page-anatomy` + `keyword-research` — page structure and semantics: what is missing, where density is overused.
3. `content-audit` — readability and keyword density: what to rewrite.
4. `pdf-report-builder` — a PDF report ready to hand to the client.

Returns an overall 0-100 score, the count of critical findings, four steps of findings, a Markdown report and, with `--out`, a finished PDF.


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

0 — no critical findings; 1 — input error; 2 — critical (P0) findings present.

## Limitations

- Python 3.12 standard library only
- Runs offline, no network and no API keys
- Static markup analysis: JavaScript is not executed
- Does not judge meaning or predict rankings
- The PDF uses a built-in minimal generator: complex layout is not supported
