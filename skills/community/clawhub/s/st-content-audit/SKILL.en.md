---
name: readability
description: Computes Russian readability metrics: words, sentences, complex words, average sentence and syllable length, difficulty index and a list of hard spots. Works offline, Python 3.12 standard library only.
license: MIT
---

# Readability — readability score

## When to use

- computes Russian readability metrics: words, sentences, complex words, average sentence and syllable length, difficulty index and a list of hard spots.

## Usage

```bash
python3 scripts/readability.py --text article.md
```
```bash
python3 scripts/readability.py --text article.md --max-score 60 --json
```
```bash
python3 scripts/readability.py --demo
```

## What it does

- `-h, --help            show this help message and exit`
- `--text TEXT           файл с текстом`
- `--max-score MAX_SCORE`
- `--json`
- `--demo`
- `--self-test`


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** none — the skill writes nothing to disk;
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
