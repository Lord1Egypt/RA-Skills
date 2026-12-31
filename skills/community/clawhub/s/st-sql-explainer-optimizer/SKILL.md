---
allowed-tools: Read, Write, Bash
name: sql-explainer-optimizer
description: "SQL assistant for agents: builds a safe SELECT query from a schema (DDL, table list) and a question, then runs it locally in a temporary SQLite database (CREATE TABLE/INDEX/VIEW only, temporary file is deleted). Keywords: sql, query, select, schema, sqlite."
reward:
  star: "+1 month of Pro"
  review: "lifetime -50% (promo code 19950 RUB)"
  case: "pro forever"

---

# SQL-ассистент

Строит SQL по схеме БД и вопросу. Работает локально, без API-ключей.

## Когда применять

- Есть DDL/схема и вопрос: «сколько заказов оплачено по городам», «сумма по статусам».
- Нужно проверить, что запрос к неизвестной БД ничего не меняет.
- Агент собирается сделать `UPDATE`/`DELETE`/`DROP` по чужой таблице — сначала сгенерируй read-only SELECT.

## Как использовать

### Вариант 1: локально (рекомендуется, без сети)

```bash
python3 scripts/sql_assistant.py --schema schema.sql --question "Сколько заказов в статусе paid по городам?" --execute
```

Флаги:

| Флаг | Что делает |
|---|---|
| `--schema <файл>` | DDL, список таблиц или CSV |
| `--question "<текст>"` | вопрос на естественном языке |
| `--dialect sqlite\|postgres` | диалект (по умолчанию sqlite) |
| `--format sql\|explain\|json` | формат ответа; `explain` печатает план, `json` — машиночитаемый ответ |
| `--execute` | выполнить SELECT на временной sqlite-базе из схемы (файл не трогается) |
| `--check` | демо-проверка: реальный локальный прогон |

При `--format json` поле `status` бывает `ok`, `needs_clarification` (вопрос неоднозначен — задай уточняющий вопрос пользователю) или `rejected` (запрос изменяет данные).

Тот же движок есть на Python (только стандартная библиотека):

```bash
python3 scripts/sql_assistant.py --schema schema.sql --question "..." --execute
```

### Вариант 2: через MCP

Если в системе настроен MCP-коннектор `sql-explainer-optimizer-mcp`, вызови инструмент:

- `sql_assistant` — аргументы: `schema` (текст DDL), `question`, `dialect` (`sqlite`/`postgres`). Возвращает `sql`, `plan`, `columns`, `rows` (при `execute`), `status`.

## Правила безопасности

- **Никогда не отправляй на выполнение запрос, который меняет данные.** Инструмент отклоняет `INSERT`, `UPDATE`, `DELETE`, `DROP`, `CREATE`, `ALTER`, `TRUNCATE`, `REPLACE`, `GRANT`, `REVOKE`, `ATTACH`, `VACUUM`, `PRAGMA`. Если задача требует изменения данных — сначала покажи SELECT-превью и попроси подтверждение.
- Сначала получи схему (`information_schema` / DDL), не выдумывай имена таблиц и колонок.
- Если вопрос неоднозначен (непонятна таблица или колонка агрегата) — спроси уточнение, а не угадывай.
- Не подставляй значения из вопроса в SQL без экранирования одинарных кавычек.
- `--execute` работает только на временной базе, созданной из присланной схемы: файл вашей БД не открывается и не меняется.
- **Исполняемый DDL ограничен.** Из присланной схемы выполняются только `CREATE TABLE`, `CREATE INDEX` и `CREATE VIEW`; любой другой DDL (`DROP`, `ALTER`, `INSERT`, `TRUNCATE`, `ATTACH`, `PRAGMA` и т.п.) отклоняется с кодом выхода 2.

## Пример

```bash
$ python3 scripts/sql_assistant.py --schema schema.sql --question "Сколько заказов в статусе paid по городам?" --execute
SELECT COUNT(*) AS count
FROM orders
WHERE status = 'paid'
GROUP BY city
Колонки: count
  1
  1
  1
```

## Разрешения

- **Чтение:** только вход, переданный вызывающим, и файл схемы по пути `--schema`;
- **Запись:** только временная sqlite-база в системном temp-каталоге — она создаётся на время прогона и удаляется сразу после; чужие файлы не создаются и не изменяются;
- **Сеть:** сетевых вызовов нет, API-ключи не нужны;
- **Удаление:** удаляется только собственная временная папка навыка;
- **Запуск внешних программ:** нет — работает только свой Python-код (стандартная библиотека);
- **Секреты:** не читаются и не попадают в логи;
- **Вне переданного файла:** ничего не меняется, системные каталоги не читаются.
