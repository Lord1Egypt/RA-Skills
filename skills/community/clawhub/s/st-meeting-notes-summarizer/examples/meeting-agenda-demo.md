# Демо: Meeting Agenda — повестка встречи

## Запуск

```bash
python3 scripts/meeting_agenda.py --demo
```

Скрипт печатает демонстрационный разбор: обработанный вход, найденные находки и итог.
Сеть не используется.

## Примеры запуска

```bash
python3 scripts/meeting_agenda.py --input agenda.csv --start 10:00
```
```bash
python3 scripts/meeting_agenda.py --input agenda.csv --break-after 3 --break-minutes 10 --limit 60
```
```bash
python3 scripts/meeting_agenda.py --demo
```

## Пример входных данных

Описание формата входа — в разделе «Как использовать» файла `SKILL.md`
и в `--help` скрипта.

## Код выхода

0 — успех; 1 — ошибка ввода; 2 — нарушения или переполнение, если навык их проверяет.
