---
name: price-monitoring-tracker
description: "Ведёт историю цен по ссылкам, считает изменение в процентах, минимум и максимум, флагирует скачки, умеет выгружать CSV. Сеть используется только по флагу --check. Нужно видеть, как менялась цена, и ловить резкие скачки. Keywords: price tracking, price history, мониторинг цен, изменение цены."
license: MIT
---

# Price Tracker — мониторинг цен

Ведёт историю цен по ссылкам, считает изменение в процентах, минимум и максимум, флагирует скачки, умеет выгружать CSV. Сеть используется только по флагу --check.

## When to apply

Нужно видеть, как менялась цена, и ловить резкие скачки.

## How to use

```bash
python3 skills/price-monitoring-tracker/scripts/price-tracker.py --help
python3 skills/price-monitoring-tracker/scripts/price-tracker.py --demo
```

Алгоритм:

1. Описать объекты в links.json.
2. Запустить price-tracker.py --links links.json --data prices.json.
3. Смотреть колонку изменения %.
4. Обновлять цены по --check (нужен интернет).

## Options and output

- Скрипт работает офлайн: только стандартная библиотека Python 3.12, без сети, ключей и внешних пакетов.
- `--demo` даёт детерминированный пример — его можно показать клиенту и проверить установку.
- Коды возврата: `0` — успех, `2` — неверные аргументы или нет файла, `3` — превышен бюджет (где применимо).

links.json: {"id":"obj1","url":"https://...","name":"Объект","currency":"₽"}; prices.json: {"obj1":{"price":100,"ts":"2026-12-29"}}.

Ограничения: --check требует интернета и может не сработать на сложных страницах; порог скачка по умолчанию 5%.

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
