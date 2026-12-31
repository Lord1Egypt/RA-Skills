---
name: pii-redactor
description: Находит и маскирует персональные данные в тексте и выгрузках: телефоны, e-mail, паспортные данные, карты, СНИЛС, ИНН и адреса. Use it for tasks from the "Разработка" block.
license: MIT
---

# Маскировка персональных данных (pii-redactor)

## When to use

- текст или выгрузка идёт клиенту или вовне компании
- нужно проверить, не осталось ли личных данных в документе
- логи или переписку надо обезличить перед передачей

## How to use

```bash
python3 scripts/pii_redactor.py --file text.md --mode mask --out clean.md
```

```bash
python3 scripts/pii_redactor.py --file text.md --mode detect --json
```

```bash
python3 scripts/pii_redactor.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| детект телефонов, e-mail, паспорта РФ, карт, СНИЛС, ИНН, адресов и имён-в-паспорте | implemented |
| маскирование с сохранением формата (первые и последние цифры) | implemented |
| разные режимы: mask, detect, hash (замена на хэш) | implemented |
| JSON-вывод списка найденных совпадений | implemented |
| замена в файлах и вывод в stdout | implemented |


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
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

## Limits

- имена без документов не распознаются — только шабонные серии документов
- адреса определяются эвристикой по улицам и номерам домов
- не является юридической гарантией обезличивания

Portfolio block: dev — Разработка.
