---
name: trust-signal-auditor
description: "Cross-checks prices, areas, dates, phone numbers and links in a finished text against the original sources. Use when a listing, post or commercial proposal is ready but contains numbers and contacts. Keywords: fact check, numbers, prices, before publishing."
license: MIT
---

# Trust Check — pre-send verification

## When to use

- A listing, post or proposal is ready but contains prices, areas, dates and contacts.
- The text was written or rewritten by a model — the risk of a foreign number.
- Before sending a link or file, verify that the text matches the source.
- You need to know exactly what is not ready to publish.

## How to use

```bash
python3 scripts/trust_check.py --text draft.md --sources obj.txt price.json
python3 scripts/trust_check.py --text draft.md --sources src/ --out report/
```

Sources may be a file, a folder or a list of files. Extensions: `.txt .md .csv .json .html`.

Full report is written to `report.md` and `report.json`.

## Rules

- Every number is compared with the source, not with memory.
- Unverified values are flagged, never corrected by guesswork.
- A report lists what mismatches and what is missing.

## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.
