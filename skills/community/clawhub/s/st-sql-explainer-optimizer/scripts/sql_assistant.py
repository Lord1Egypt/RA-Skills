#!/usr/bin/env python3
"""SQL-ассистент: схема БД + вопрос на естественном языке -> SQL (только SELECT).

Только стандартная библиотека Python 3.
Режим: read-only. Любые INSERT/UPDATE/DELETE/DDL отклоняются.
"""
from __future__ import annotations
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))

import json
import re
import sys
import shutil
import sqlite3
import tempfile
import os
from typing import Any

# ---------------------------------------------------------------- утилиты

def approx_tokens(text: str) -> int:
    """Грубая оценка токенов: ~4 символа на токен."""
    return max(1, len(text) // 4)


FORBIDDEN = {
    "insert": "вставка данных (INSERT)",
    "update": "изменение данных (UPDATE)",
    "delete": "удаление данных (DELETE)",
    "drop": "удаление объекта (DROP)",
    "create": "создание объекта (CREATE)",
    "alter": "изменение схемы (ALTER)",
    "truncate": "очистка таблицы (TRUNCATE)",
    "replace": "замена данных (REPLACE)",
    "grant": "выдача прав (GRANT)",
    "revoke": "отзыв прав (REVOKE)",
    "attach": "подключение файла (ATTACH)",
    "vacuum": "VACUUM",
    "pragma": "PRAGMA",
}

MUTATION_RE = re.compile(
    r"\b(insert|update|delete|drop|create|alter|truncate|replace|grant|revoke|attach|vacuum|pragma)\b",
    re.I,
)


class SqlRejected(Exception):
    """Запрос отклонён: не read-only."""


class Ambiguous(Exception):
    """Вопрос нельзя однозначно превратить в запрос."""


def guard_sql(sql: str) -> str:
    """Проверяет, что запрос только читает данные. Возвращает причину отказа."""
    s = sql.strip().rstrip(";").strip()
    if not s:
        raise SqlRejected("пустой запрос")
    # убираем комментарии и строковые литералы перед проверкой
    stripped = re.sub(r"--[^\n]*", " ", s)
    stripped = re.sub(r"/\*.*?\*/", " ", stripped, flags=re.S)
    stripped = re.sub(r"'[^']*'", "''", stripped)
    first = stripped.split()[0].lower() if stripped.split() else ""
    allowed_first = {"select", "with", "explain", "values", "table"}
    if first not in allowed_first:
        raise SqlRejected(
            "запрос должен начинаться с SELECT/WITH/EXPLAIN, а начинается с %r" % first
        )
    m = MUTATION_RE.search(stripped)
    if m:
        raise SqlRejected("запрещена операция: %s" % FORBIDDEN.get(m.group(1).lower(), m.group(1)))
    return s


# ---------------------------------------------------------------- разбор схемы

DDL_RE = re.compile(
    r"create\s+table\s+(?:if\s+not\s+exists\s+)?[\"`\[]?(?P<name>[A-Za-z_][\w]*)[\"`\]]?\s*\((?P<body>.*?)\)\s*;",
    re.I | re.S,
)
COL_RE = re.compile(
    r"^\s*(?P<name>[\"`\[]?[A-Za-z_][\w]*[\"`\]]?)\s+(?P<type>[A-Za-z][\w ]*?)\s*(?P<rest>.*)$"
)


def parse_schema(ddl: str) -> dict[str, dict[str, Any]]:
    """DDL -> {table: {columns: [...], pk: [...]}}."""
    tables: dict[str, dict[str, Any]] = {}
    for m in DDL_RE.finditer(ddl):
        name = m.group("name").lower()
        cols: list[str] = []
        pk: list[str] = []
        depth = 0
        cur = ""
        parts = []
        for ch in m.group("body"):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
            if ch == "," and depth == 0:
                parts.append(cur)
                cur = ""
            else:
                cur += ch
        if cur.strip():
            parts.append(cur)
        for part in parts:
            part = part.strip()
            if not part:
                continue
            low = part.lower()
            if low.startswith(("primary key", "foreign key", "unique", "constraint", "check", "key ")):
                if low.startswith("primary key"):
                    pk += re.findall(r"[\"`\[]?([A-Za-z_]\w*)[\"`\]]?", part.split("(", 1)[1]) if "(" in part else []
                continue
            cm = COL_RE.match(part)
            if cm:
                cols.append(cm.group("name").strip('"`[]').lower())
        tables[name] = {"columns": cols, "pk": pk}
    if not tables:
        # запасной вариант: список таблиц или CSV
        for line in re.split(r"[\n;]", ddl):
            line = line.strip()
            if not line:
                continue
            if "," in line and "(" not in line:
                for part in line.split(","):
                    part = part.strip().strip('"`[] ')
                    if re.fullmatch(r"[A-Za-z_]\w*", part):
                        tables[part.lower()] = {"columns": [], "pk": []}
    return tables


# ---------------------------------------------------------------- словари синонимов

SYNONYMS = {
    "клиент": ["client", "customer", "buyer", "users", "user"],
    "клиенты": ["client", "customer", "buyer", "users", "user"],
    "пользователь": ["user", "users", "customer"],
    "заказ": ["order", "orders", "purchase"],
    "заказы": ["order", "orders"],
    "покупка": ["order", "orders"],
    "товар": ["product", "item", "goods"],
    "товары": ["product", "items", "goods"],
    "платеж": ["payment", "payments", "transaction"],
    "платежи": ["payment", "payments"],
    "сделка": ["deal", "sale", "order"],
    "сделки": ["deal", "sales"],
    "дата": ["date", "created_at", "day", "dt"],
    "день": ["day", "date"],
    "дни": ["day", "date"],
    "месяц": ["month"],
    "год": ["year"],
    "сумма": ["amount", "sum", "total", "price", "cost"],
    "суммы": ["amount", "sum", "total"],
    "сумму": ["amount", "sum", "total"],
    "цена": ["price", "cost"],
    "цену": ["price"],
    "стоимость": ["cost", "price", "amount"],
    "количество": ["qty", "quantity", "count", "amount"],
    "шт": ["qty", "quantity"],
    "статус": ["status", "state"],
    "имя": ["name", "title", "first_name"],
    "название": ["name", "title"],
    "город": ["city", "town"],
    "регион": ["region"],
    "ид": ["id"],
    "категория": ["category", "cat", "type"],
    "добавить": ["create_at", "created_at"],
    "создан": ["created_at", "created"],
    "выручка": ["revenue", "amount", "total"],
}

COL_WORDS = {
    "id": "id",
    "ид": "id",
    "идентификатор": "id",
    "дата": "date",
    "день": "date",
    "сумма": "amount",
    "сумму": "amount",
    "цена": "price",
    "стоимость": "price",
    "количество": "qty",
    "колво": "qty",
    "шт": "qty",
    "статус": "status",
    "имя": "name",
    "название": "name",
    "город": "city",
    "категория": "category",
    "тип": "type",
    "email": "email",
    "почта": "email",
    "телефон": "phone",
    "телефонный": "phone",
    "описание": "description",
    "комментарий": "comment",
    "комментарии": "comment",
    "создан": "created_at",
    "создана": "created_at",
    "добавлен": "created_at",
    "обновлен": "updated_at",
}


def _norm(tok: str) -> str:
    return re.sub(r"[^a-z0-9а-яё_]", "", tok.lower())


def _tokens(text: str) -> list[str]:
    return [t for t in re.split(r"[^\w]+", text.lower(), flags=re.U) if t]


def find_table(question: str, tables: dict[str, dict[str, Any]]) -> str | None:
    toks = set(_tokens(question))
    hits = []
    for t in tables:
        words = set(_tokens(t))
        overlap = len(words & toks)
        if t in toks or overlap > 0:
            hits.append((overlap, t))
    if hits:
        hits.sort(reverse=True)
        if len(hits) > 1 and hits[0][0] == hits[1][0]:
            raise Ambiguous(
                "Вопрос ссылается сразу на несколько таблиц (%s) — уточните, по какой нужен запрос."
                % ", ".join(h for _, h in hits)
            )
        return hits[0][1]
    for qw in toks:
        for cand in SYNONYMS.get(qw, []):
            for t in tables:
                if cand in _tokens(t):
                    return t
    # совпадение по корню: заказов ~ заказ -> orders
    for key, cands in SYNONYMS.items():
        for qw in toks:
            if qw == key or not qw.startswith(key):
                continue
            for cand in cands:
                for t in tables:
                    for w in _tokens(t):
                        if w == cand or (len(cand) >= 4 and (w.startswith(cand) or cand.startswith(w))):
                            return t
    return None


def _expand_synonyms(q: str) -> list[str]:
    out: list[str] = []
    for cand in SYNONYMS.get(q, []):
        if cand not in out:
            out.append(cand)
    for key, cands in SYNONYMS.items():
        if q != key and q.startswith(key):
            for cand in cands:
                if cand not in out:
                    out.append(cand)
    return out


def find_column(qword: str, cols: list[str]) -> str | None:
    q = _norm(qword)
    if q in COL_WORDS:
        q = COL_WORDS[q]
    for c in cols:
        if c == q:
            return c
    for c in cols:
        if q and (q in c or c in q):
            return c
    for cand in _expand_synonyms(q):
        for c in cols:
            if c == cand or cand in c:
                return c
        for c in cols:
            if len(cand) >= 4 and (c.startswith(cand) or cand.startswith(c)):
                return c
    return None


def _has_word(text: str, pattern: str) -> bool:
    rx = re.compile(pattern)
    return any(rx.match(w) for w in _tokens(text))


def detect_intent(question: str) -> dict[str, Any]:
    q = question.lower()
    intent: dict[str, Any] = {
        "agg": None,
        "agg_col": None,
        "group_by": None,
        "where": [],
        "order": None,
        "limit": None,
        "distinct": False,
    }
    if _has_word(q, r"^(count|сколько|количество|число|cnt)$"):
        intent["agg"] = "COUNT"
    if _has_word(q, r"^(sum|сумма|сумму|суммы|итого|всего|общая)$"):
        intent["agg"] = "SUM"
    if _has_word(q, r"^(avg|average|среднее|средняя|средню)$"):
        intent["agg"] = "AVG"
    if _has_word(q, r"^(max|максимум|максимальная|максимальный|самый|самая)$"):
        intent["agg"] = "MAX"
    if _has_word(q, r"^(min|минимум|минимальный|минимальная)$"):
        intent["agg"] = "MIN"
    if _has_word(q, r"^distinct$") or "уникальн" in q:
        intent["distinct"] = True
    m = re.search(r"\b(?:top|перв\w*|топ)\s*(\d+)", q)
    if m:
        intent["limit"] = int(m.group(1))
        intent["agg"] = intent["agg"] or "COUNT"
    if intent["agg"] in ("SUM", "AVG", "MAX", "MIN"):
        for w in _tokens(question):
            c = COL_WORDS.get(w, w)
            if re.fullmatch(
                r"(сумма|сумму|суммы|выручка|цена|цену|стоимость|количество|колво|шт|amount|price|cost|total|sum|qty|revenue)",
                c,
            ):
                intent["agg_col"] = c
                break
    gm = re.search(r"(?:group\s+by\s+|по\s+|для\s+каждого\s+|в\s+разрезе\s+)([a-zа-яё_]+)", q)
    if gm:
        intent["group_by"] = gm.group(1)
    for m in re.finditer(
        r"(?:где|where|у\s+которых|при)\s+([a-zа-яё_]+)\s*(=|>|<|>=|<=|не\s+равно\s*)?\s*([^\s,;а-яёa-z]+)?",
        q,
    ):
        intent["where"].append((m.group(1), m.group(2), m.group(3)))
    for m in re.finditer(r"(?:в\s+|со\s+)?статус(?:е|ом|а)?\s+([a-zа-яё_0-9-]+)", q):
        intent["where"].append(("status", "=", m.group(1)))
    om = re.search(
        r"(?:sort|sortby|сортир\w*|order\s+by)\s+([a-zа-яё_]+)\s*(asc|desc|возрастающ\w*|убывающ\w*)?", q
    )
    if om:
        intent["order"] = (om.group(1), om.group(2))
    return intent


# ---------------------------------------------------------------- генерация SQL

MUTATION_INTENT = re.compile(
    r"\b(удал\w*|delete|обнов\w*|измен\w*|update|встав\w*|insert|добав\w*|создай\w*|create|drop|очист\w*|truncate|переимен\w*|alter|grant)\b",
    re.I | re.U,
)


def build_sql(question: str, ddl: str, dialect: str = "sqlite") -> dict[str, Any]:
    if MUTATION_INTENT.search(question.lower()):
        raise SqlRejected(
            "вопрос требует изменения данных — SQL-ассистент работает только в режиме "
            "чтения (SELECT). Сформулируйте запрос как выборку."
        )
    tables = parse_schema(ddl)
    if not tables:
        raise Ambiguous("Не удалось разобрать схему: нет ни одной таблицы.")
    tname = find_table(question, tables)
    if not tname:
        raise Ambiguous(
            "Не понял, к какой таблице относится вопрос. В схеме: %s. Уточните таблицу."
            % ", ".join(sorted(tables))
        )
    t = tables[tname]
    cols = t["columns"]
    intent = detect_intent(question)
    if not cols:
        raise Ambiguous("В таблице %s нет разобранных колонок — нужен список колонок или полный DDL." % tname)

    def col_for(word: str) -> str | None:
        return find_column(word, cols)

    sel_cols: list[str] = []
    agg = intent["agg"]
    agg_col = None
    if agg in ("SUM", "AVG", "MAX", "MIN"):
        if intent["agg_col"]:
            agg_col = col_for(intent["agg_col"])
        if not agg_col:
            for c in cols:
                if re.search(r"amount|price|cost|sum|total|qty|count|value", c):
                    agg_col = c
                    break
        if not agg_col:
            raise Ambiguous(
                "Не понял, какую колонку суммировать/усреднять. Колонки таблицы %s: %s."
                % (tname, ", ".join(cols))
            )
        sel_cols = ["%s(%s) AS %s" % (agg, agg_col, agg.lower())]
    elif agg == "COUNT":
        if intent["distinct"]:
            target = None
            for w in _tokens(question):
                target = col_for(w) or target
            sel_cols = ["COUNT(DISTINCT %s) AS count" % target] if target else ["COUNT(*) AS count"]
        else:
            sel_cols = ["COUNT(*) AS count"]
    else:
        # список колонок: упомянутые в вопросе, иначе все
        picked = []
        for w in _tokens(question):
            c = col_for(w)
            if c and c not in picked:
                picked.append(c)
        sel_cols = picked or ["*"]
        if intent["distinct"]:
            sel_cols = ["DISTINCT " + ", ".join(sel_cols)]

    where_parts: list[str] = []
    for w, op, val in intent["where"]:
        c = col_for(w)
        if not c:
            continue
        if op in (None, "=") and val:
            where_parts.append("%s = '%s'" % (c, val.strip("'\"")))
        elif op and val:
            where_parts.append("%s %s %s" % (c, op, val))
    group_by = None
    if intent["group_by"]:
        group_by = col_for(intent["group_by"])
    order_sql = ""
    if intent["order"]:
        oc = col_for(intent["order"][0])
        dir_ = "DESC" if (intent["order"][1] or "").startswith(("desc", "убыва")) else "ASC"
        if oc:
            order_sql = " ORDER BY %s %s" % (oc, dir_)
    limit_sql = ""
    if intent["limit"]:
        limit_sql = " LIMIT %d" % intent["limit"]

    parts = ["SELECT " + ", ".join(sel_cols), "FROM " + tname]
    if where_parts:
        parts.append("WHERE " + " AND ".join(where_parts))
    if group_by:
        parts.append("GROUP BY " + group_by)
    if order_sql:
        parts.append(order_sql.strip())
    if limit_sql:
        parts.append(limit_sql.strip())
    sql = "\n".join(parts) + ";"
    sql = guard_sql(sql)
    return {"sql": sql, "table": tname, "columns": cols, "intent": intent}


# ---------------------------------------------------------------- безопасный DDL

CREATE_ALLOWED_RE = re.compile(
    r"^CREATE\s+(?:TEMP\s+|TEMPORARY\s+)?(?:TABLE|INDEX|VIEW)\b", re.I)
CREATE_INDEX_RE = re.compile(
    r"^CREATE\s+(?:TEMP\s+|TEMPORARY\s+)?(?:UNIQUE\s+)?INDEX\b", re.I)


def split_statements(sql: str) -> list[str]:
    """Разбить SQL на statements по «;», не режа строку внутри кавычек."""
    out: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        if quote:
            buf.append(ch)
            if ch == quote:
                if i + 1 < n and sql[i + 1] == quote:
                    buf.append(sql[i + 1])
                    i += 2
                    continue
                quote = None
            i += 1
            continue
        if ch in ("'", '"', "`"):
            quote = ch
            buf.append(ch)
            i += 1
            continue
        if ch == "-" and i + 1 < n and sql[i + 1] == "-":
            while i < n and sql[i] != "\n":
                buf.append(sql[i])
                i += 1
            continue
        if ch == ";":
            stmt = "".join(buf).strip()
            if stmt:
                out.append(stmt)
            buf = []
            i += 1
            continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        out.append(tail)
    return out


def allowed_ddl(ddl: str) -> str:
    """Оставить только CREATE TABLE / CREATE INDEX / CREATE VIEW. Остальное — отказ.

    Навык исполняет DDL только в своей временной sqlite-базе, поэтому
    разрешён ровно минимальный набор конструкций, нужный для проверки SELECT.
    """
    keep: list[str] = []
    rejected: list[str] = []
    for stmt in split_statements(ddl):
        head = re.sub(r"/\*.*?\*/", " ", stmt, flags=re.S)
        head = re.sub(r"^\s*(--[^\n]*\n)+", " ", head).strip()
        if CREATE_ALLOWED_RE.match(head) or CREATE_INDEX_RE.match(head):
            keep.append(stmt)
        else:
            first = head.split(None, 1)[0].upper() if head.split() else "?"
            rejected.append(first)
    if rejected:
        raise SqlRejected(
            "DDL отклонён: разрешены только CREATE TABLE, CREATE INDEX и CREATE VIEW "
            "(найдено: %s)." % ", ".join(sorted(set(rejected))))
    if not keep:
        raise SqlRejected("DDL отклонён: нет ни одного CREATE TABLE/INDEX/VIEW.")
    return ";\n".join(keep) + ";\n"

# ---------------------------------------------------------------- локальный прогон

SAMPLE_ROWS = {
    "int": [(1,), (2,), (3,), (4,), (5,)],
    "text": [("alpha",), ("beta",), ("gamma",), ("delta",), ("epsilon",)],
}


def run_sqlite(sql: str, ddl: str, seed: bool = True, limit_rows: int = 20) -> dict[str, Any]:
    """Создаёт временную sqlite-базу из DDL, наполняет её и выполняет SELECT в read-only режиме."""
    tables = parse_schema(ddl)
    script = allowed_ddl(ddl)
    tmpdir = tempfile.mkdtemp(prefix="sql-explainer-optimizer-")
    dbpath = os.path.join(tmpdir, "demo.db")
    conn = sqlite3.connect(dbpath)
    try:
        conn.executescript(script)
        if seed:
            for tname, t in tables.items():
                if not t["columns"]:
                    continue
                ncols = len(t["columns"])
                rows = []
                for i in range(5):
                    row = []
                    for ci, col in enumerate(t["columns"]):
                        if re.search(r"id$", col) and ci == 0:
                            row.append(i + 1)
                        elif re.search(r"date|day|_at$", col):
                            row.append("2026-01-%02d" % (i + 1))
                        elif re.search(r"price|amount|cost|sum|total|qty|price", col):
                            row.append((i + 1) * 100)
                        elif re.search(r"status|state", col):
                            row.append("paid" if i % 2 == 0 else "new")
                        else:
                            row.append("val%d" % (i + 1))
                    rows.append(tuple(row))
                ph = ",".join("?" * ncols)
                conn.executemany(
                    "INSERT INTO %s (%s) VALUES (%s)"
                    % (tname, ",".join(t["columns"]), ph),
                    rows,
                )
        conn.commit()
    finally:
        conn.close()
    # read-only подключение к файлу
    ro = sqlite3.connect("file:%s?mode=ro" % dbpath, uri=True)
    try:
        cur = ro.execute(sql)
        cols = [d[0] for d in cur.description] if cur.description else []
        rows = cur.fetchmany(limit_rows)
    finally:
        ro.close()
        shutil.rmtree(tmpdir, ignore_errors=True)
    return {"columns": cols, "rows": [list(r) for r in rows]}


def explain_sqlite(sql: str, ddl: str) -> list[str]:
    tables = parse_schema(ddl)
    script = allowed_ddl(ddl)
    tmpdir = tempfile.mkdtemp(prefix="sql-explainer-optimizer-explain-")
    dbpath = os.path.join(tmpdir, "demo.db")
    conn = sqlite3.connect(dbpath)
    try:
        conn.executescript(script)
        for tname, t in tables.items():
            if not t["columns"]:
                continue
            ncols = len(t["columns"])
            rows = []
            for i in range(3):
                row = []
                for ci, col in enumerate(t["columns"]):
                    row.append((i + 1) if (re.search(r"id$", col) and ci == 0) else "val%d" % (i + 1))
                rows.append(tuple(row))
            ph = ",".join("?" * ncols)
            conn.executemany(
                "INSERT INTO %s (%s) VALUES (%s)" % (tname, ",".join(t["columns"]), ph), rows
            )
        conn.commit()
        plan = conn.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
        return [str(r) for r in plan]
    finally:
        conn.close()
        shutil.rmtree(tmpdir, ignore_errors=True)


# ---------------------------------------------------------------- CLI-логика

DEMO_SCHEMA = """
CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  customer_id INTEGER,
  amount INTEGER,
  price INTEGER,
  status TEXT,
  created_at TEXT,
  city TEXT
);
"""


def do_check(out=print) -> int:
    out("== SQL-ассистент: проверка ==")
    out("")
    out("-- 1. Схема (демо)")
    out(DEMO_SCHEMA.strip())
    out("")
    question = "Сколько заказов в статусе paid по городам?"
    out("-- 2. Вопрос: %s" % question)
    built = build_sql(question, DEMO_SCHEMA, "sqlite")
    out("")
    out("-- 3. Сгенерированный SQL")
    out(built["sql"])
    out("")
    out("-- 4. Локальный прогон (временная sqlite-база, read-only)")
    res = run_sqlite(built["sql"], DEMO_SCHEMA)
    out("Колонки: %s" % ", ".join(res["columns"]))
    for r in res["rows"]:
        out("  " + " | ".join(str(x) for x in r))
    out("")
    out("-- 5. План (EXPLAIN QUERY PLAN)")
    for line in explain_sqlite(built["sql"], DEMO_SCHEMA):
        out("  " + line)
    out("")
    out("-- 6. Read-only защита: попытка изменить данные")
    for bad in (
        "DELETE FROM orders WHERE id = 1;",
        "UPDATE orders SET amount = 0;",
        "DROP TABLE orders;",
        "INSERT INTO orders (id) VALUES (9);",
    ):
        try:
            guard_sql(bad)
            out("  %-40s -> ОШИБКА: мутация не отклонена!" % bad)
        except SqlRejected as e:
            out("  %-40s -> отклонено: %s" % (bad, e))
    out("")
    saving = approx_tokens(DEMO_SCHEMA) - approx_tokens(built["sql"])
    out("Экономия токенов: ~%d (DDL целиком %d токенов -> SQL %d токенов)"
        % (saving, approx_tokens(DEMO_SCHEMA), approx_tokens(built["sql"])))
    out("Готово. Это локальный реальный вызов: временная база создана, SELECT выполнен.")
    return 0


def main(argv: list[str]) -> int:
    import argparse

    p = argparse.ArgumentParser(prog="sql-explainer-optimizer", description="SQL-ассистент: схема + вопрос -> SELECT (read-only)")
    p.add_argument("--schema", help="путь к файлу с DDL/схемой")
    p.add_argument("--question", help="вопрос на естественном языке")
    p.add_argument("--dialect", default="sqlite", choices=["sqlite", "postgres"])
    p.add_argument("--format", default="sql", choices=["sql", "explain", "json"])
    p.add_argument("--execute", action="store_true", help="выполнить SELECT на временной sqlite-базе")
    p.add_argument("--check", action="store_true", help="демо-проверка: реальный локальный вызов")
    p.add_argument("--demo", action="store_true", help="демо-проверка: реальный локальный вызов")
    p.add_argument("--version", action="store_true")
    args = p.parse_args(argv)

    if args.version:
        print(__version__ if "__version__" in globals() else "0.1.0")
        return 0
    if args.check or args.demo:
        return do_check()
    if not args.schema or not args.question:
        p.error("нужны --schema и --question (или --check)")
    ddl = open(args.schema, encoding="utf-8").read()
    try:
        built = build_sql(args.question, ddl, args.dialect)
    except (Ambiguous, SqlRejected) as e:
        if args.format == "json":
            print(json.dumps({"status": "needs_clarification" if isinstance(e, Ambiguous) else "rejected",
                              "message": str(e), "sql": None}, ensure_ascii=False, indent=2))
        else:
            print(str(e))
        return 2
    sql = built["sql"]
    try:
        if args.format == "json":
            payload = {"status": "ok", "sql": sql, "table": built["table"], "dialect": args.dialect}
            if args.execute:
                payload["result"] = run_sqlite(sql, ddl)
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0
        print(sql)
        if args.format == "explain":
            for line in explain_sqlite(sql, ddl):
                print(line)
        if args.execute:
            res = run_sqlite(sql, ddl)
            print("")
            print("Колонки: " + ", ".join(res["columns"]))
            for r in res["rows"]:
                print("  " + " | ".join(str(x) for x in r))
    except SqlRejected as e:
        if args.format == "json":
            print(json.dumps({"status": "rejected", "message": str(e), "sql": None},
                             ensure_ascii=False, indent=2))
        else:
            print(str(e))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
