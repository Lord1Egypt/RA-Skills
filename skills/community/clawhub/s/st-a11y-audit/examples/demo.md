# Пример: a11y-audit

## Вход

```bash
python3 scripts/a11y_audit.py --demo
```

## Выход

```
Оценка доступности: 56/100
Проблем: 5

| Тип | Важность | Где |
|---|---|---|
| missing_alt | high | plan.jpg |
| missing_label | high | input#phone |
| empty_alt | medium | decor.jpg |
| heading_order | medium | h1 → h3 |
| small_touch_target | medium | button 32x32 |
```

## Что этот навык НЕ делает

- не выходит в сеть и не вызывает внешние API;
- не придумывает факты, которых нет во входных данных;
- не меняет файлы на диске (режим read-only).
