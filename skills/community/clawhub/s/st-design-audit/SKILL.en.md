---
name: design-audit
description: "Находит в HTML/CSS типичные признаки сгенерированного дизайна: градиентный текст, glassmorphism, пустые секции, одинаковые CTA, стены одинаковых карточек, теневой спам, мелкий шрифт. Перед публикацией страницы, когда вёрстка выглядит «как из шаблона». Keywords: design audit, html linter, ui review, вёрстка, проверка лендинга."
license: MIT
---

# Design Audit — ревью вёрстки на шаблонные паттерны

Находит в HTML/CSS типичные признаки сгенерированного дизайна: градиентный текст, glassmorphism, пустые секции, одинаковые CTA, стены одинаковых карточек, теневой спам, мелкий шрифт.

## When to apply

Перед публикацией страницы, когда вёрстка выглядит «как из шаблона».

## How to use

```bash
python3 skills/design-audit/scripts/design_audit.py --help
python3 skills/design-audit/scripts/design_audit.py --demo
```

Алгоритм:

1. Собрать страницу (HTML/CSS) локально.
2. Прогнать design_audit.py по файлу или каталогу.
3. Разобрать находки по уровням high/medium/low.
4. Исправить high, затем medium, перепроверить.

## Options and output

- Скрипт работает офлайн: только стандартная библиотека Python 3.12, без сети, ключей и внешних пакетов.
- `--demo` даёт детерминированный пример — его можно показать клиенту и проверить установку.
- Коды возврата: `0` — успех, `2` — неверные аргументы или нет файла, `3` — превышен бюджет (где применимо).

| Правило | Что значит | Что делать |
|---|---|---|
| gradient-text | текст с градиентом | один акцентный цвет |
| duplicate-cta | три одинаковые кнопки | развести формулировки по шагам |
| card-wall | три одинаковые карточки | одна крупная + две разные |
| tiny-font | шрифт 10px | минимум 14px |

Ограничения: только статический разбор HTML/CSS, JS-рендер и картинки не анализируются; спорные находки помечай low.

## Common mistakes

- Запустили без `--demo` на несуществующем файле — будет код `2`, так и задумано.
- Windows: команда `python3` может называться `python`.
- JSON печатается в stdout, его удобно перенаправлять в файл.

## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** none — the skill writes nothing to disk;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.
