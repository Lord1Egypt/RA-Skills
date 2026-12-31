---
name: semver-check
description: Validates SemVer: parses a version string, compares versions, checks ranges like '>=1.2.0 <2.0.0', finds duplicates and invalid versions in a list, and computes the next bump (major, minor, patch). Use in release checks. Works offline.
license: MIT
---

# SemVer Check — version checking

## When to use

- проверить версии перед релизом;
- сравнить две версии SemVer;
- посчитать следующий bump;

## Usage

```bash
python3 scripts/semver_check.py --check 1.2.3 2.0.0
```
```bash
python3 scripts/semver_check.py --file versions.txt --range ">=1.2.0 <2.0.0"
```
```bash
python3 scripts/semver_check.py --version 1.2.3 --bump minor
```

## What it does

- Разбирает версию на major, minor, patch и пре-релизную часть
- Сравнивает версии с корректным порядком (pre-release ниже релизной)
- Проверяет диапазоны с операторами >, >=, <, <=, =
- Находит дубли и некорректные версии в списке
- Считает следующий bump: major, minor, patch


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** none — the skill writes nothing to disk;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

0 — успех; 2 — найдены некорректные версии; 1 — ошибка ввода

## Limitations

- Только стандартная библиотека Python 3.12
- Работает офлайн, без сети и API-ключей
- Поддерживается SemVer 2.0.0 без build-метаданных
