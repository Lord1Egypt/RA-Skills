# Пример: log-parser

## Вход

```bash
python3 scripts/log_parser.py --demo
```

## Выход

```
Демо: разбор лога сервиса
Строк в логе: 8
С уровнем: 8, ошибок (ERROR+FATAL): 4

Уровни:
  FATAL    1
  ERROR    3
  WARN     1
  INFO     3

Частые сообщения:
      2  request id=N handled in Nms
      2  timeout calling api.example.com after Ns
      2  database connection lost
      1  service started on port N
      1  queue depth N near limit

Таймлайн:
  2026-01-15 10  ##### 5
  2026-01-15 11  ### 3

Последние строки:
  [2026-01-15 11:00:00] INFO: request id=1002 handled in 9ms
  [2026-01-15 11:04:20] FATAL: database connection lost
  [2026-01-15 11:05:00] ERROR: database connection lost
```

## Что этот навык НЕ делает

- не выходит в сеть и не вызывает внешние API;
- не придумывает факты, которых нет во входных данных;
- не меняет файлы на диске (режим read-only).
