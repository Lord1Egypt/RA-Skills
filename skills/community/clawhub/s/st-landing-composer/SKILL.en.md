---
name: landing-composer
description: "Собирает одностраничный лендинг из брифа (ключ: значение): hero → обещание → доказательства → как работает → что входит → тарифы → FAQ → форма с одним полем. Нужно быстро собрать продающую страницу под продукт. Keywords: landing page generator, лендинг, посадочная страница, бриф, html."
license: MIT
---

# Landing Composer — сборка лендинга из брифа

Собирает одностраничный лендинг из брифа (ключ: значение): hero → обещание → доказательства → как работает → что входит → тарифы → FAQ → форма с одним полем.

## When to apply

Нужно быстро собрать продающую страницу под продукт.

## How to use

```bash
python3 skills/landing-composer/scripts/landing_composer.py --help
python3 skills/landing-composer/scripts/landing_composer.py --demo
```

Алгоритм:

1. Описать продукт в брифе: product, headline, subheadline, cta, price, features.
2. Получить план секций (--plan) и проверить порядок.
3. Сгенерировать index.html (--out).
4. Прогнать design-audit и page-anatomy по результату.

## Options and output

- Скрипт работает офлайн: только стандартная библиотека Python 3.12, без сети, ключей и внешних пакетов.
- `--demo` даёт детерминированный пример — его можно показать клиенту и проверить установку.
- Коды возврата: `0` — успех, `2` — неверные аргументы или нет файла, `3` — превышен бюджет (где применимо).

| # | Секция | Что внутри |
|---|---|---|
| 01 | hero | заголовок, подзаголовок, 1 CTA, 1 визуал |
| 02 | promise | результат одной строкой + 3–4 выгоды |
| 03 | proof | цифры, кейсы, логотипы |
| 04 | how | 3 шага |
| 05 | features | 4–6 пунктов |
| 06 | pricing | 2–3 тарифа |
| 07 | faq | 6–8 пар вопрос/ответ |
| 08 | cta | форма + контакты |

Ограничения: тексты не выдумываются — пустые места заполняй фактами; это каркас, дизайн добавляй сам.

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
