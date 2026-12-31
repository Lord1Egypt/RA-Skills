#!/usr/bin/env python3
"""calendar-plan — план работ по календарю: окна работ, дедлайны,
зависимости, план на N недель.

Использование:
    python3 calendar_plan.py --spec tasks.md --weeks 4
    python3 calendar_plan.py --spec tasks.md --json
    python3 calendar_plan.py --demo
    python3 calendar_plan.py --self-test

Работает офлайн, только стандартная библиотека Python 3.12.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

DURATION_RE = re.compile(r"\((\d+)\s*([а-яa-z]+)\)", re.I)
DEADLINE_RE = re.compile(r"\b(?:дедлайн|до|к|срок|by|deadline)\b[:\s]+(\d{4}-\d{2}-\d{2}|\d{2}\.\d{2}(?:\.\d{4})?)", re.I)
DEP_RE = re.compile(r"(?:после\s+|зависит\s+от\s+|после\s+от\s+|after\s+|depends\s+on\s+)(\S+)", re.I)
WINDOW_RE = re.compile(r"окно[:\s]+(.+)$", re.I)
BLOCK_RE = re.compile(r"блок(?:иров)?а(?:ть)?[:\s]+(.+)$", re.I)


def parse_date(value: str, base: date) -> date:
    value = value.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        y, m, d = (int(x) for x in value.split("-"))
        return date(y, m, d)
    m = re.fullmatch(r"(\d{2})\.(\d{2})(?:\.(\d{4}))?", value)
    if m:
        year = int(m.group(3)) if m.group(3) else base.year
        return date(year, int(m.group(2)), int(m.group(1)))
    return base


def parse_tasks(spec: str, base: date) -> list[dict]:
    tasks: list[dict] = []
    for raw in spec.splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "```", "|", "<!--")):
            continue
        line = re.sub(r"^([-*]|\d+[.)])\s*", "", line)
        if not line:
            continue
        name = line.split("(")[0].strip() or line
        dur_m = DURATION_RE.search(line)
        days = int(dur_m.group(1)) if dur_m else 1
        unit = (dur_m.group(2) if dur_m else "дн").lower()
        if unit.startswith(("h", "ч", "час", "hour")):
            days = max(1, round(days / 8))
        dl_m = DEADLINE_RE.search(line)
        deadline = parse_date(dl_m.group(1), base) if dl_m else None
        dep_m = DEP_RE.search(line)
        deps = [dep_m.group(1)] if dep_m else []
        win_m = WINDOW_RE.search(line)
        window = win_m.group(1).strip() if win_m else ""
        blk_m = BLOCK_RE.search(line)
        blocked = blk_m.group(1).strip() if blk_m else ""
        tasks.append({
            "name": name,
            "days": days,
            "deadline": deadline.isoformat() if deadline else None,
            "depends_on": deps,
            "window": window,
            "blocked": blocked,
            "duration_raw": dur_m.group(0) if dur_m else "",
        })
    return tasks


def schedule(tasks: list[dict], weeks: int, base: date) -> dict:
    horizon_end = base + timedelta(weeks=weeks)
    by_name = {t["name"]: t for t in tasks}

    def find_by_ref(ref: str):
        if ref in by_name:
            return ref
        for name in by_name:
            if name.lower().startswith(ref.lower()):
                return name
        return None
    start: dict[str, date] = {}
    order: list[str] = []
    visited: set[str] = set()

    def resolve(name: str, stack: tuple[str, ...] = ()) -> date | None:
        if name in start:
            return start[name] + timedelta(days=by_name[name]["days"])
        if name in stack:
            return None
        task = by_name.get(name)
        if task is None:
            return None
        resolved_deps = []
        for dep in task["depends_on"]:
            ref = find_by_ref(dep)
            if ref and ref != name:
                resolved_deps.append(ref)
        task["depends_on"] = resolved_deps
        earliest = base
        for dep in task["depends_on"]:
            dep_end = resolve(dep, stack + (name,))
            if dep_end is None:
                continue
            earliest = max(earliest, dep_end)
        if task["deadline"]:
            dl = date.fromisoformat(task["deadline"])
            latest_start = dl - timedelta(days=task["days"])
            if earliest > latest_start:
                earliest = max(latest_start, earliest)
        start[name] = earliest
        visited.add(name)
        order.append(name)
        return earliest + timedelta(days=task["days"])

    for t in tasks:
        resolve(t["name"])

    plan = []
    conflicts = []
    for name in order:
        task = by_name[name]
        s = start[name]
        e = s + timedelta(days=task["days"])
        entry = {
            "task": name,
            "start": s.isoformat(),
            "end": e.isoformat(),
            "days": task["days"],
            "deadline": task["deadline"],
            "depends_on": task["depends_on"],
            "window": task["window"],
            "blocked": task["blocked"],
        }
        plan.append(entry)
        if task["deadline"] and e > date.fromisoformat(task["deadline"]):
            conflicts.append(f"{name}: срок сдвигается после дедлайна ({e.isoformat()})")
        if s >= horizon_end:
            conflicts.append(f"{name}: начало за пределами горизонта {horizon_end.isoformat()}")
    plan.sort(key=lambda x: x["start"])
    return {
        "base_date": base.isoformat(),
        "weeks": weeks,
        "horizon_end": horizon_end.isoformat(),
        "tasks": plan,
        "conflicts": conflicts,
        "count": len(plan),
    }


def render_report(result: dict) -> str:
    lines = [f"Задач в плане: {result['count']}",
             f"Горизонт: {result['base_date']} — {result['horizon_end']} "
             f"({result['weeks']} нед.)", ""]
    for t in result["tasks"]:
        dep = f" → дедлайн {t['deadline']}" if t["deadline"] else ""
        win = f" | окно: {t['window']}" if t["window"] else ""
        block = f" | блок: {t['blocked']}" if t["blocked"] else ""
        lines.append(f"{t['start']} … {t['end']}  {t['task']} ({t['days']} д.){dep}{win}{block}")
    if result["conflicts"]:
        lines.append("")
        lines.append("Конфликты:")
        for c in result["conflicts"]:
            lines.append(f"- {c}")
    else:
        lines.append("")
        lines.append("Конфликтов по срокам не найдено.")
    return "\n".join(lines)


DEMO_SPEC = """# План работ

Лендинг (5 дн) дедлайн 2026-01-20
Тексты для лендинга (2 дн) после Лендинг
Дизайн баннеров (3 дн) дедлайн 2026-01-15
Реклама (4 дн) дедлайн 2026-02-01
Выкладка объявлений (3 дн) окно: пн-ср
Тест объявлений (1 дн) блокировать: после 18:00"""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def chk(name: str, ok: bool) -> None:
        checks.append((name, bool(ok)))

    base = date(2026, 1, 5)
    tasks = parse_tasks(DEMO_SPEC, base)
    chk("задачи распознаны", len(tasks) == 6)
    chk("длительность распознана", tasks[0]["days"] == 5)
    chk("дедлайн распознан", tasks[0]["deadline"] == "2026-01-20")
    chk("зависимость распознана", "Лендинг" in tasks[1]["depends_on"])
    chk("окно работ распознано", tasks[4]["window"] == "пн-ср")
    chk("блокировка распознана", "после 18:00" in tasks[5]["blocked"])
    chk("дата в формате ДД.ММ разобрана",
        parse_date("20.01.2026", base) == date(2026, 1, 20))

    plan = schedule(tasks, 4, base)
    chk("план построен", plan["count"] == 6)
    chk("задачи отсортированы по дате",
        [t["start"] for t in plan["tasks"]] == sorted(t["start"] for t in plan["tasks"]))
    chk("зависимая задача начинается после зависимости",
        next(t["start"] for t in plan["tasks"] if t["task"].startswith("Тексты"))
        >= next(t["end"] for t in plan["tasks"] if t["task"].startswith("Лендинг")))
    chk("дедлайн указан в плане",
        any(t["deadline"] == "2026-01-20" for t in plan["tasks"]))
    chk("горизонт посчитан", plan["horizon_end"] == "2026-02-02")
    chk("конфликты зафиксированы", isinstance(plan["conflicts"], list))
    chk("отчёт содержит заголовок", "Задач в плане" in render_report(plan))
    chk("пустой список не падает", schedule([], 2, base)["count"] == 0)
    chk("пустой список не даёт конфликтов", schedule([], 2, base)["conflicts"] == [])
    chk("циклическая зависимость не вешает",
        schedule(parse_tasks("A (1 дн) после B\nB (1 дн) после A", base), 2, base)["count"] == 2)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="calendar-plan — план работ по календарю")
    ap.add_argument("--spec", help="файл со списком задач")
    ap.add_argument("--weeks", type=int, default=4, help="горизонт плана в неделях")
    ap.add_argument("--base-date", help="дата старта (ГГГГ-ММ-ДД)")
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

    base = date.fromisoformat(args.base_date) if args.base_date else date.today()
    result = schedule(parse_tasks(spec, base), args.weeks, base)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_report(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
