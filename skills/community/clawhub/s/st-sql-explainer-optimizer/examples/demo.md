# Пример: sql-explainer-optimizer

## Вход

```bash
python3 scripts/sql_assistant.py --demo
```

## Выход

```
== SQL-ассистент: проверка ==

-- 1. Схема (демо)
CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER,
  amount INTEGER,
  price INTEGER,
  status TEXT,
  created_at TEXT,
  city TEXT
);

-- 2. Вопрос: Сколько заказов в статусе paid по городам?

-- 3. Сгенерированный SQL
SELECT COUNT(*) AS count
FROM orders
WHERE status = 'paid'
GROUP BY city

-- 4. Локальный прогон (временная sqlite-база, read-only)
Колонки: count
  1
  1
  1

-- 5. План (EXPLAIN QUERY PLAN)
  (6, 0, 216, 'SCAN orders')
  (10, 0, 0, 'USE TEMP B-TREE FOR GROUP BY')

-- 6. Read-only защита: попытка изменить данные
  DELETE FROM orders WHERE id = 1;         -> отклонено: запрос должен начинаться с SELECT/WITH/EXPLAIN, а начинается с 'delete'
  UPDATE orders SET amount = 0;            -> отклонено: запрос должен начинаться с SELECT/WITH/EXPLAIN, а начинается с 'update'
  DROP TABLE orders;                       -> отклонено: запрос должен начинаться с SELECT/WITH/EXPLAIN, а начинается с 'drop'
  INSERT INTO orders (id) VALUES (9);      -> отклонено: запрос должен начинаться с SELECT/WITH/EXPLAIN, а начинается с 'insert'

Экономия токенов: ~21 (DDL целиком 39 токенов -> SQL 18 токенов)
Готово. Это лок
```

## Что этот навык НЕ делает

- не выходит в сеть и не вызывает внешние API;
- не придумывает факты, которых нет во входных данных;
- не меняет файлы на диске (режим read-only).
