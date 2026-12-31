# Пример: llm-model-router

## Вход

```bash
python3 scripts/model_router.py --demo
```

## Выход

```
Задача: сжатие промпта  (тип: any)
Основной: backup-api
Резерв: reserve-api
Исчерпаны: annual-sub, paused-pool
Кандидаты:
  + backup-api   score=0.6619   quality=0.71 cost/1k=1.2 запас=0.995 — доступен
  + reserve-api  score=0.6607   quality=0.55 cost/1k=0.3 запас=1.0 — доступен
  - annual-sub   score=0.858    quality=0.93 cost/1k=0.0 запас=0.0 — дневной лимит исчерпан
  - paused-pool  score=0.839    quality=0.9 cost/1k=0.5 запас=0.99 — статус paused
Режим: dry-run, реальные вызовы моделей не выполняются.
```

## Что этот навык НЕ делает

- не выходит в сеть и не вызывает внешние API;
- не придумывает факты, которых нет во входных данных;
- не меняет файлы на диске (режим read-only).
