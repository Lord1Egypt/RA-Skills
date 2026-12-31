# Пример: market-research-report

## Вход

```bash
python3 scripts/market_report.py --demo
```

## Выход

```
# сегмент услуг

Отчёт по анализу рынка. Блоки: competitors, sizing, trends, pricing, plan.

## Сводная таблица

| Показатель | Значение | Ед. | Источник |
|---|---|---|---|
| TAM (полный рынок) | 14 280 000 000,00 | ₽/год | market-sizing |
| SAM (достижимый рынок) | 5 355 000 000,00 | ₽/год | market-sizing |
| SOM (целевой объём) | 160 650 000,00 | ₽/год | market-sizing |
| SOM в месяц | 13 387 500,00 | ₽/мес | market-sizing |
| Конкурентов в анализе | 3 | шт | competitor-deep-dive |
| Лидер по выручке | Альфа |  | competitor-deep-dive |
| Выручка лидера | 1 200,00 | за период | competitor-deep-dive |
| Доля лидера | 28,40 | % | competitor-deep-dive |
| Медиана рынка: выручка | 980,00 | за период | competitor-deep-dive |
| Медиана рынка: цена | 140,00 |  | competitor-deep-dive |
| Направление тренда | растёт |  | demand-trends |
| Изменение тренда за период | 9,40 | за период | demand-trends |
| Суммарный рост ряда | 118,30 | % | demand-trends |
| Волатильность | 12,40 | % | demand-trends |
| Прогноз на след. период | 214,00 |  | demand-trends |
| Медианная цена рынка | 132,00 |  | price-positioning |
| Разброс цен | 44,00 | % | price-positioning |
| Наша цена | 128,00 |  | price-
```

## Что этот навык НЕ делает

- не выходит в сеть и не вызывает внешние API;
- не придумывает факты, которых нет во входных данных;
- не меняет файлы на диске (режим read-only).
