---
name: landing-page-anatomy
description: "Даёт структуру страницы под задачу с лимитами слов, набор мета-тегов и чек-лист из 14 пунктов перед публикацией: SEO, доступность, производительность, форма, адаптив. Перед сдачей страницы: быстро проверить, что забыли. Keywords: page structure, seo checklist, content outline, структура страницы, чек-лист."
license: MIT
---

# Page Anatomy — карта страницы и чек-лист

Даёт структуру страницы под задачу с лимитами слов, набор мета-тегов и чек-лист из 14 пунктов перед публикацией: SEO, доступность, производительность, форма, адаптив.

## When to apply

Перед сдачей страницы: быстро проверить, что забыли.

## How to use

```bash
python3 skills/landing-page-anatomy/scripts/page_anatomy.py --help
python3 skills/landing-page-anatomy/scripts/page_anatomy.py --demo
```

Алгоритм:

1. Описать задачу страницы.
2. Получить карту блоков и чек-лист (--json).
3. Пройти чек-лист по пунктам.
4. Отметить непроверенное.

## Options and output

- Скрипт работает офлайн: только стандартная библиотека Python 3.12, без сети, ключей и внешних пакетов.
- `--demo` даёт детерминированный пример — его можно показать клиенту и проверить установку.
- Коды возврата: `0` — успех, `2` — неверные аргументы или нет файла, `3` — превышен бюджет (где применимо).

Чек-лист: title ≤ 60, description ≤ 160, canonical, og:image 1200×630, alt у картинок, один H1, нет градиентного текста, контраст ≥ 4.5:1, CTA на первом экране, форма с одним полем, проверка на 375px, prefers-reduced-motion, 404 и privacy, schema.org.

Ограничения: чек-лист — напоминание, а не аудит.

## Common mistakes

- Запустили без `--demo` на несуществующем файле — будет код `2`, так и задумано.
- Windows: команда `python3` может называться `python`.
- JSON печатается в stdout, его удобно перенаправлять в файл.

## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.
