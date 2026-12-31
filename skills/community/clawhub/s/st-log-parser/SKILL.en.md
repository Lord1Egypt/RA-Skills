---
name: log-parser
description: Parses a text log: ERROR/WARN/INFO levels, frequent messages, hourly and daily timeline, filters by level and text. Use it in the "Данные и аналитика" block for the "Log Parser — log file analyzer" task on local files.
license: MIT
---

# Log Parser — log file analyzer

## When to use

- a task from the "Данные и аналитика" block: log parser — log file analyzer;
- the input is a local file, no network or API keys needed;
- you need a clear report and an exit code, not a black box.

## Usage

```bash
python3 scripts/log_parser.py --file app.log
```
```bash
python3 scripts/log_parser.py --file app.log --errors-only --top 10
```
```bash
python3 scripts/log_parser.py --file app.log --timeline day --json
```

```bash
python3 scripts/log_parser.py --demo
```

```bash
python3 scripts/log_parser.py --self-test
```

## What it does

- извлечение времени и уровня из строки лога
- подсчёт строк по уровням, отдельно считаются ERROR и FATAL
- частые сообщения с нормализацией чисел и id
- таймлайн по часам или по дням
- фильтры: по уровню, по подстроке, только ошибки


## Permissions

- **Read:** only the file passed by the caller (`--file`), read-only;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.

## Exit codes

- `0` — success, output produced;
- `1` — input error (missing file, wrong arguments);
- `2` — problems found in the data or input (depends on the skill).

## Limitations

- Работает с текстовыми логами, JSON-логи не разбираются.
- Уровень распознаётся по списку слов (FATAL, ERROR, WARN, INFO, DEBUG, TRACE).
- Файлы только локальные.
