---
name: redirect-map
description: Builds and validates a redirect map: finds duplicate sources, loops, long chains, self-redirects and unsupported status codes, and produces .htaccess rules plus a rule table. Use when moving pages or restructuring a site. Works offline.
license: MIT
---

# Redirect Map — redirect map

## When to use

- настроить редиректы при переезде страниц;
- найти циклы в правилах редиректов;
- выгрузить правила в .htaccess;

## Usage

```bash
python3 scripts/redirect_map.py --file redirects.json --base https://example.ru
```
```bash
python3 scripts/redirect_map.py --file redirects.json --out redirects.htaccess
```
```bash
python3 scripts/redirect_map.py --demo
```

## What it does

- Проверяет дубли источников и пустые адреса
- Находит циклы и строит цепочки редиректов
- Проверяет код ответа: 301, 302, 307, 308
- Отмечает редирект на самого себя
- Генерирует файл .htaccess с правилами Redirect


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

0 — ошибок нет; 2 — в правилах есть ошибки; 1 — ошибка ввода

## Limitations

- Только стандартная библиотека Python 3.12
- Работает офлайн, без сети и API-ключей
- Проверяет сами правила, а не ответы сервера
