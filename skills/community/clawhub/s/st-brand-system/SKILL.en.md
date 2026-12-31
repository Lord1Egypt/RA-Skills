---
name: brand-system
description: "Собирает из референсов набор дизайн-токенов: палитра с выбором основного цвета по контрасту, типографическая шкала, шаг отступов, радиусы, тени — и выдаёт tokens.json и tokens.css. Перед большим редизайном или когда в проекте разные значения одного цвета. Keywords: design tokens, brand system, палитра, типографика, css variables, дизайн-система."
license: MIT
---

# Brand System — дизайн-токены бренда

Собирает из референсов набор дизайн-токенов: палитра с выбором основного цвета по контрасту, типографическая шкала, шаг отступов, радиусы, тени — и выдаёт tokens.json и tokens.css.

## When to apply

Перед большим редизайном или когда в проекте разные значения одного цвета.

## How to use

```bash
python3 skills/brand-system/scripts/brand_system.py --help
python3 skills/brand-system/scripts/brand_system.py --demo
```

Алгоритм:

1. Собрать референсы (цвета, шрифты) в JSON.
2. Запустить brand_system.py и получить токены.
3. Заменить «магические» значения в CSS на переменные.
4. Проверить контраст текста.

## Options and output

- Скрипт работает офлайн: только стандартная библиотека Python 3.12, без сети, ключей и внешних пакетов.
- `--demo` даёт детерминированный пример — его можно показать клиенту и проверить установку.
- Коды возврата: `0` — успех, `2` — неверные аргументы или нет файла, `3` — превышен бюджет (где применимо).

Состав токенов: colors (primary, surface, ink, muted, accent, danger), type (шкала xs…3xl, база 16px, интерлиньяж 1.5), space (шаг 8px), radius (8/12/16/pill), shadow (sm, md).

Ограничения: цвета по умолчанию — заглушки; свои референсы передавай в JSON.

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
