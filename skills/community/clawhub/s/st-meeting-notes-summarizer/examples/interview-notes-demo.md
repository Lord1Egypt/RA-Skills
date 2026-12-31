# Демо: Interview Notes — конспект интервью

## Запуск

```bash
python3 scripts/interview_notes.py --demo
```

Скрипт печатает демонстрационный разбор: обработанный вход, найденные находки и итог.
Сеть не используется.

## Примеры запуска

```bash
python3 scripts/interview_notes.py --text interview.txt
```
```bash
python3 scripts/interview_notes.py --text interview.txt --out notes.md
```
```bash
python3 scripts/interview_notes.py --demo
```

## Пример входных данных

Описание формата входа — в разделе «Как использовать» файла `SKILL.md`
и в `--help` скрипта.

## Код выхода

0 — успех; 1 — ошибка ввода; 2 — нарушения или переполнение, если навык их проверяет.
