---
name: deliverability
description: "Offline deliverability audit: parses SPF/DKIM/DMARC, scores bounce risk, lists fixes. Keywords: email, spf, dkim, dmarc, bounce, доставляемость."
license: MIT
---

# Deliverability — SPF, DKIM, DMARC and bounce risk

## What it does

Reads DNS answers or a config given as text and parses SPF, DKIM and DMARC: mechanisms, DNS
lookup count, `+all` instead of `-all`, key length, `p=` policy, `adkim`/`aspf`, `pct`. It
scores bounce risk separately: list size, hard/soft bounce, presence of `list-unsubscribe`,
PTR and engagement tracking. The result is a 0–100 score and a prioritised list of fixes.

Return codes: `0` — no critical issues, `1` — critical issues found (missing SPF or DMARC).

## Запуск

```bash
python3 skills/deliverability/scripts/deliverability.py --records dig.txt --mailboxes 12000 --hard-bounce 4.2
python3 skills/deliverability/scripts/deliverability.py --records-text "v=spf1 ... ~all" --json
python3 skills/deliverability/scripts/deliverability.py --demo
```

## Демо

Разбирает тестовые записи SPF/DMARC/DKIM и считает риск баунса: 43/100, высокий риск, план из шести пунктов.

## Notes

The code and the texts of this skill are original and written from scratch; the licence is MIT. The skill works fully offline: standard library only, no API keys, no network calls.

## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
- **Write:** none — the skill writes nothing to disk;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.
