---
name: newsletter-draft-writer
description: Собирает черновик email-рассылки или дайджеста из структурированного JSON: тема, преамбула, блоки новостей, финальный призыв. Use it for tasks from the "Контент и текст" block.
license: MIT
---

# Черновик рассылки (newsletter-draft-writer)

## When to use

- есть список материалов недели, надо оформить рассылку
- нужен черновик письма с блоками и CTA в двух форматах (Markdown и HTML)
- проверка готовности письма: длина темы, наличие CTA, ссылок

## How to use

```bash
python3 scripts/newsletter_draft.py --input issue.json --out letter.md
```

```bash
python3 scripts/newsletter_draft.py --input issue.json --html letter.html --check
```

```bash
python3 scripts/newsletter_draft.py --self-test
```

## What it does

| Feature | Status |
|---|---|
| сборка письма из JSON с блоками | implemented |
| контроль длины темы и преамбулы | implemented |
| автогенерация HTML-версии без внешних библиотек | implemented |
| чек-лист готовности: тема, преамбула, CTA, ссылки, контакты | implemented |


## Permissions

- **Read:** only the text passed by the caller (`--text`) and files named in explicit arguments;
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

- учитывает только структуру, не читает картинки и не проверяет факты
- HTML-шаблон простой, без CSS-фреймворков
- данные подаются JSON-файлом

Portfolio block: content — Контент и текст.
