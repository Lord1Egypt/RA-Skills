#!/usr/bin/env python3
"""sql-migration-planner — план миграции схемы: шаги up/down, обратная совместимость,
оценка блокировок.

Использование:
    python3 sql_migrate.py --spec migration.md
    python3 sql_migrate.py --spec migration.md --json
    python3 sql_migrate.py --demo
    python3 sql_migrate.py --self-test

Скрипт не соединяется с базой и ничего не выполняет: он только строит
план и печатает его. Работает офлайн, только стандартная библиотека.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# Порядок операций по риску блокировки: чем выше индекс, тем опаснее.
LOCK_RISK = {
    "create_index": ("низкий", "индекс создаётся без переписывания таблицы в PostgreSQL"),
    "add_column_nullable": ("низкий", "колонка добавляется без переписывания таблицы"),
    "add_column_not_null": ("высокий", "NOT NULL требует полного переписывания таблицы"),
    "drop_index": ("низкий", "удаление индекса не трогает данные"),
    "rename_column": ("средний", "переименование ломает старый код, который пишет в колонку"),
    "change_type": ("высокий", "смена типа требует переписывания и блокировки таблицы"),
    "drop_column": ("средний", "данные в колонке теряются безвозвратно"),
    "add_constraint": ("средний", "проверка существующих строк блокирует запись"),
    "drop_table": ("высокий", "удаление таблицы уничтожает данные"),
}

OP_PATTERNS = [
    (r"create\s+(unique\s+)?index|добавить\s+индекс|индекс", "create_index"),
    (r"drop\s+index|удалить\s+индекс", "drop_index"),
    (r"add\s+column|добавить\s+колонку|добавить\s+поле", "add_column_nullable"),
    (r"rename\s+(column|table)|переимен", "rename_column"),
    (r"alter\s+.*type|сменить\s+тип|изменить\s+тип", "change_type"),
    (r"drop\s+column|удалить\s+колонку|удалить\s+поле", "drop_column"),
    (r"drop\s+table|удалить\s+таблиц", "drop_table"),
    (r"add\s+constraint|добавить\s+ограничен", "add_constraint"),
]

NOT_NULL_RE = re.compile(r"not\s+null|не\s+null|обязательн", re.I)
SENT_SPLIT = re.compile(r"(?<=[.!?;])\s+")


def parse_ops(spec: str) -> list[dict]:
    ops: list[dict] = []
    for block in spec.splitlines():
        line = block.strip()
        if not line or line.startswith(("#", "```", "|", "<!--")):
            continue
        line = re.sub(r"^([-*]|\d+[.)])\s*", "", line)
        low = line.lower()
        op = None
        for pattern, name in OP_PATTERNS:
            if re.search(pattern, low):
                op = name
                break
        if not op:
            continue
        if op == "add_column_nullable" and NOT_NULL_RE.search(line):
            op = "add_column_not_null"
        risk, note = LOCK_RISK[op]
        ops.append({"op": op, "statement": line, "risk": risk, "note": note})
    return ops


def down_migration(op: dict) -> str:
    mapping = {
        "create_index": "DROP INDEX IF EXISTS <индекс>;",
        "add_column_nullable": "ALTER TABLE <таблица> DROP COLUMN IF EXISTS <колонка>;",
        "add_column_not_null": "ALTER TABLE <таблица> DROP COLUMN IF EXISTS <колонка>;",
        "drop_index": "CREATE INDEX <индекс> ...;",
        "rename_column": "ALTER TABLE <таблица> RENAME COLUMN <колонка> TO <старое_имя>;",
        "change_type": "ALTER TABLE <таблица> ALTER COLUMN <колонка> TYPE <старый_тип>;",
        "drop_column": "-- восстановление данных из дампа (автоматической отмены нет)",
        "add_constraint": "ALTER TABLE <таблица> DROP CONSTRAINT <ограничение>;",
        "drop_table": "-- восстановление таблицы из бэкапа (автоматической отмены нет)",
    }
    return mapping.get(op["op"], "-- отмена вручную")


def backward_compatible(op: dict, ops: list[dict]) -> tuple[bool, str]:
    """Проверяем, что откат шага не ломает более поздние шаги."""
    reasons = []
    ok = True
    if op["op"] in {"drop_column", "drop_table"}:
        ok = False
        reasons.append("шаг необратим: откат требует бэкапа")
    idx = ops.index(op)
    later = [o for o in ops[idx + 1:] if o["op"] in {"add_column_nullable",
                                                    "add_column_not_null", "add_constraint"}]
    for nxt in later:
        if "добавить" in nxt["statement"].lower() and op["op"] == "drop_column":
            ok = False
            reasons.append(f"следующий шаг использует удалённый объект: {nxt['statement'][:50]}")
    return ok, "; ".join(reasons) or "откат не ломает более поздние шаги"


def estimate_lock(ops: list[dict]) -> dict:
    total = 0.0
    per_op = []
    for op in ops:
        minutes = {"низкий": 0.5, "средний": 2.0, "высокий": 10.0}[op["risk"]]
        op = dict(op)
        op["lock_minutes"] = minutes
        total += minutes
        per_op.append(op)
    return {"operations": per_op, "total_lock_minutes": round(total, 1),
            "requires_window": any(o["risk"] == "высокий" for o in per_op)}


def build_plan(spec: str) -> dict:
    ops = parse_ops(spec)
    steps = []
    for i, op in enumerate(ops, 1):
        ok, reason = backward_compatible(op, ops)
        steps.append({
            "step": i,
            "op": op["op"],
            "statement": op["statement"],
            "up": op["statement"],
            "down": down_migration(op),
            "risk": op["risk"],
            "lock_note": op["note"],
            "backward_compatible": ok,
            "compatibility_note": reason,
        })
    lock = estimate_lock(ops)
    return {
        "steps": steps,
        "count": len(steps),
        "lock_minutes": lock["total_lock_minutes"],
        "requires_window": lock["requires_window"],
        "irreversible": [s["step"] for s in steps if not s["backward_compatible"]],
    }


def render_report(plan: dict) -> str:
    lines = [f"Шагов миграции: {plan['count']}",
             f"Оценка блокировки: {plan['lock_minutes']} мин",
             f"Нужно окно обслуживания: {'да' if plan['requires_window'] else 'нет'}", ""]
    if plan["irreversible"]:
        lines.append(f"Необратимые шаги: {', '.join(str(s) for s in plan['irreversible'])}")
        lines.append("")
    for s in plan["steps"]:
        lines.append(f"## Шаг {s['step']} — {s['op']} (риск: {s['risk']})")
        lines.append(f"- up: {s['up']}")
        lines.append(f"- down: {s['down']}")
        lines.append(f"- блокировка: {s['lock_note']}")
        lines.append(f"- обратная совместимость: "
                     f"{'да' if s['backward_compatible'] else 'нет'} — {s['compatibility_note']}")
        lines.append("")
    return "\n".join(lines).rstrip()


DEMO_SPEC = """# План миграции

Добавить колонку lead_score в таблицу leads.
Создать индекс idx_leads_score на колонке lead_score.
Удалить колонку legacy_flag из таблицы leads.
Переименовать колонку phone в phone_number.
Сменить тип колонки amount на numeric.
Добавить ограничение уникальности на email."""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def chk(name: str, ok: bool) -> None:
        checks.append((name, bool(ok)))

    ops = parse_ops(DEMO_SPEC)
    chk("операции распознаны", len(ops) == 6)
    chk("добавление колонки — create_index нет",
        ops[0]["op"] == "add_column_nullable")
    chk("индекс распознан", ops[1]["op"] == "create_index")
    chk("удаление колонки распознано", ops[2]["op"] == "drop_column")
    chk("переименование распознано", ops[3]["op"] == "rename_column")
    chk("смена типа распознана", ops[4]["op"] == "change_type")
    chk("ограничение распознано", ops[5]["op"] == "add_constraint")

    chk("NOT NULL повышает риск",
        parse_ops("Добавить колонку price not null")[0]["op"] == "add_column_not_null")
    chk("риск индекса низкий", LOCK_RISK["create_index"][0] == "низкий")
    chk("риск удаления таблицы высокий", LOCK_RISK["drop_table"][0] == "высокий")

    plan = build_plan(DEMO_SPEC)
    chk("шаг 1 имеет up", plan["steps"][0]["up"].startswith("Добавить"))
    chk("шаг 1 имеет down", "DROP COLUMN" in plan["steps"][0]["down"])
    chk("шаг с drop column помечен необратимым", 3 in plan["irreversible"])
    chk("сумма блокировки посчитана", plan["lock_minutes"] > 0)
    chk("нужно окно обслуживания", plan["requires_window"] is True)
    chk("отчёт содержит шаги", "Шаг 1" in render_report(plan))
    chk("пустая спецификация даёт 0 шагов", build_plan("")["count"] == 0)
    chk("пустая спецификация не падает", build_plan("")["requires_window"] is False)
    chk("отмена индекса корректна", "DROP INDEX" in down_migration({"op": "create_index"}))
    chk("заголовки не попадают в шаги",
        all("План миграции" not in s["statement"] for s in plan["steps"]))

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="sql-migration-planner — план миграции схемы")
    ap.add_argument("--spec", help="файл с описанием изменений")
    ap.add_argument("--json", action="store_true", help="JSON в stdout")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        spec = DEMO_SPEC
    elif args.spec:
        p = Path(args.spec).expanduser()
        if not p.exists():
            print(f"файл не найден: {p}", file=sys.stderr)
            return 1
        spec = p.read_text(encoding="utf-8", errors="ignore")
    else:
        ap.print_help()
        return 1

    plan = build_plan(spec)
    if args.json:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
    else:
        print(render_report(plan))
    return 0


if __name__ == "__main__":
    sys.exit(main())
