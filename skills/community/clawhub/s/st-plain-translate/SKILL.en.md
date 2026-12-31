---
name: plain-translate
description: Rewrites text in plain language: swaps complex words for simple ones, splits long sentences, removes bureaucratic turns. Works offline, Python 3.12 standard library only.
license: MIT
---

# Plain Translate — plain language rewrite

## When to use

- rewrites text in plain language: swaps complex words for simple ones, splits long sentences, removes bureaucratic turns.

## Usage

```bash
python3 scripts/plain_translate.py --text doc.md
```
```bash
python3 scripts/plain_translate.py --text doc.md --level 3 --max-sentence 15 --out simple.md
```
```bash
python3 scripts/plain_translate.py --demo
```

## What it does

- `-h, --help            show this help message and exit`
- `--text TEXT           файл с исходным текстом`
- `--level {1,2,3}       глубина упрощения (1-3)`
- `--max-sentence MAX_SENTENCE`
- `--out OUT             файл для упрощённого текста`
- `--json`
- `--demo`
- `--self-test`


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

0 — success; 1 — input error (file not found or wrong options); 2 — violations or overflow, when the skill checks them.

## Limitations

- Python 3.12 standard library only
- Runs offline, no network, no API keys
- Text analysis is statistical, no language model call

## Example data

See `examples/demo.md`.
