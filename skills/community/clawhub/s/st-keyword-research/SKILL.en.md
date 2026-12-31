---
name: keyword-research
description: "Builds page semantics from the visible text: unigram and bigram frequency, weighting for title, H1, headings and description, keyword density and recommendations on what to move into the title. Keywords: keyword research, page semantics, keyword density, search terms."
license: MIT
---

# Keyword Research — page semantics

## When to use

- see which terms a page really contains, without any external service;
- find keyword stuffing;
- decide what to move into title and description;
- build the core query set before rewriting text.

## Usage

```bash
python3 scripts/keyword_research.py --file page.html
```
```bash
python3 scripts/keyword_research.py --file page.html --json
```
```bash
python3 scripts/keyword_research.py --demo
```

## What it does

- `--file FILE` — HTML file to parse;
- `--out FILE` — save a Markdown report;
- `--json` — JSON output;
- `--demo` — offline example;
- `--self-test` — self test.

Extracts visible text, counts unigrams and bigrams, weights occurrences in title, H1, H2-H3 and description, computes density per term, flags stuffing and recommends what to add to the title.


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

0 — success; 1 — input error; 2 — critical findings.

## Limitations

- Python 3.12 standard library only
- Runs offline, no network and no API keys
- No external demand data: only the text of the page itself
- Does not forecast demand and does not check competitors
