---
name: market-research-report
description: "Собирает рыночное досье и сводит его в отчёт с источником по каждой строке: структура, таблица источников, ключевые факты, расчёты, риски. Применяй, когда нужен один документ по рынку: от выгрузок конкурентов до выводов и рекомендаций. Keywords: market research, market report, research brief, due diligence, рынок, ресёрч, отчёт, сводка."
license: MIT
reward:
  star: "+1 month of Pro"
  review: "lifetime -50% (promo code 19950 RUB)"
  case: "pro forever"

---

# Market Research Report — рыночное досье и итоговый отчёт

## Когда применять
- нужен сводный отчёт по рынку из готовых выгрузок: таблицы, выводы, рекомендации;
- выгрузки конкурентов, спроса и цен уже собраны, а нужен один документ;
- готовится материал для партнёра, инвестора или внутреннего решения;
- нужно видеть источник каждой строки, чтобы цифры можно было проверить.

## Как использовать

```bash
python3 scripts/market_report.py --competitors comp.json --sizing sizing.json --trends trends.json --pricing pricing.json --plan plan.json --out report/
```
```bash
python3 scripts/market_report.py --competitors comp.json --json
```
```bash
python3 scripts/market_report.py --demo
```

Полный список ключей: `python3 scripts/market_report.py --help`.
Демо (данные генерируются внутри, файлы не нужны): `python3 scripts/market_report.py --demo`.
Самопроверка: `python3 scripts/market_report.py --self-test`.

## Что делает

- Сводная таблица показателей с указанием источника по каждой строке
- Сквозные выводы: доля рынка против медианы игрока, тренд, ценовая позиция, срок достижения цели
- Рекомендации с приоритетом и объяснением «почему»
- Блок рисков: из плана плюс собственные проверки (разброс цен, волатильность, отсутствие расчёта объёма)
- Любой блок можно не передавать — отчёт соберётся по тому, что есть
- Markdown-отчёт, готовый к конвертации в PDF, плюс TSV-сводки
- Код выхода 3, если нечего собирать

## Вход

На вход — JSON-выгрузки (те же структуры, что отдаёт ключ `--json`) навыков:

- `competitor-deep-dive` → `--competitors`
- `market-sizing` → `--sizing`
- `demand-trends` → `--trends`
- `price-positioning` → `--pricing`
- `growth-plan-fast` → `--plan`

Типичный прогон:

```
python3 scripts/competitor_deep_dive.py --input competitors.json --json > comp.json
python3 scripts/market_sizing.py --input market.json --json > sizing.json
python3 scripts/demand_trends.py --input demand.csv --json > trends.json
python3 scripts/research-brief.py --input prices.json --json > pricing.json
python3 scripts/growth_plan_fast.py --input plan.json --json > plan.json
python3 scripts/market_report.py --competitors comp.json --sizing sizing.json \
    --trends trends.json --pricing pricing.json --plan plan.json --out report/
```

Все блоки необязательны: отсутствующие просто не попадут в отчёт, а пропуск будет отмечен в stderr.

## Выход

report.md (сводка, выводы, рекомендации, риски, примечание о данных), summary.tsv, findings.tsv, recommendations.tsv, risks.tsv

При `--out` создаётся папка с TSV-таблицами (разделитель табуляция, числа в колонках —
открываются в Excel напрямую) и Markdown-отчётом.


## Разрешения

- **Чтение:** только вход, переданный вызывающим, и файлы из явных аргументов;
- **Запись:** только файл отчёта по пути из `--out` (путь задаёт вызывающий); иные файлы не создаются и не изменяются;
- **Сеть:** запрещена — навык не делает сетевых запросов и не требует API-ключей;
- **Удаление:** нет — ничего не удаляется;
- **Запуск внешних программ:** нет.
- **Секреты:** не читаются и не попадают в логи;
- **Вне переданного файла:** ничего не меняется, системные каталоги не читаются.

## Ограничения
- Отчёт не пересчитывает цифры: он сводит и интерпретирует то, что посчитали другие навыки. Если блок отсутствует, соответствующая строка в выводах будет пропущена. Сеть не используется.
- Офлайн: только стандартная библиотека Python 3.12, без сети и API-ключей.

## Код выхода
`0` — успех, `1` — ошибка ввода, `2` — цель не достигнута (для плана роста), `3` — нечего собирать (для отчёта).
