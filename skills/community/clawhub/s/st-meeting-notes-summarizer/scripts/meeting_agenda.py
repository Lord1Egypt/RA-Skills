#!/usr/bin/env python3
"""meeting-agenda — таймингованная повестка встречи.

Формат CSV: topic,minutes[,owner]
    topic,minutes,owner
    Планирование объектов,30,Стас

Использование:
    python3 meeting_agenda.py --input agenda.csv --start 10:00
    python3 meeting_agenda.py --input agenda.csv --start 10:00 --break-after 3 --break-minutes 10
    python3 meeting_agenda.py --demo
    python3 meeting_agenda.py --self-test
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

TIME_RE = re.compile(r"^(\d{1,2}):(\d{2})$")


def to_minutes(value: str) -> int:
    try:
        return int(float((value or "0").strip()))
    except ValueError:
        return 0


def parse_time(value: str) -> int:
    m = TIME_RE.match((value or "").strip())
    if not m:
        raise ValueError(f"Неверное время: {value} (нужен формат ЧЧ:ММ)")
    return int(m.group(1)) * 60 + int(m.group(2))


def fmt_time(minutes: int) -> str:
    m = minutes % (24 * 60)
    return f"{m // 60:02d}:{m % 60:02d}"


def read_rows(path: str) -> tuple[list[dict], list[str]]:
    with Path(path).open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        header = [(h or "").strip() for h in (reader.fieldnames or [])]
        rows = [{k.strip(): (v.strip() if isinstance(v, str) else v)
                 for k, v in raw.items()} for raw in reader]
    return rows, header


def build(rows: list[dict], start: str, break_after: int, break_minutes: int,
          total_limit: int | None = None) -> dict:
    start_min = parse_time(start)
    items = []
    cursor = start_min
    spoken = 0
    breaks = 0
    for idx, rec in enumerate(rows, 1):
        topic = (rec.get("topic") or rec.get("тема") or "").strip()
        mins = to_minutes(rec.get("minutes", rec.get("минуты", "")))
        if not topic:
            continue
        if break_after and breaks < 1 and spoken >= break_after and break_minutes > 0:
            items.append({"kind": "break", "topic": "Перерыв",
                          "start": fmt_time(cursor), "end": fmt_time(cursor + break_minutes),
                          "minutes": break_minutes})
            cursor += break_minutes
            breaks += 1
        items.append({"kind": "item", "topic": topic, "owner": rec.get("owner", ""),
                      "start": fmt_time(cursor), "end": fmt_time(cursor + mins),
                      "minutes": mins})
        cursor += mins
        spoken += 1
    end = cursor
    limit = total_limit
    overflow = bool(limit and (end - start_min) > limit)
    return {
        "start": fmt_time(start_min),
        "end": fmt_time(end),
        "items": items,
        "items_total": len([i for i in items if i["kind"] == "item"]),
        "total_minutes": end - start_min,
        "speaking_minutes": sum(i["minutes"] for i in items if i["kind"] == "item"),
        "break_minutes": sum(i["minutes"] for i in items if i["kind"] == "break"),
        "overflow": overflow,
        "limit_minutes": limit,
    }


def render(a: dict) -> str:
    lines = [f"# Повестка встречи ({a['start']}–{a['end']})", "",
             f"Всего: {a['total_minutes']} мин, из них перерывы: {a['break_minutes']} мин",
             f"Пунктов: {a['items_total']}"]
    if a["overflow"]:
        lines.append(f"⚠️ Превышен лимит {a['limit_minutes']} мин")
    lines += ["", "| Время | Пункт | Минут | Ответственный |", "|---|---|---:|---|"]
    for i in a["items"]:
        lines.append(f"| {i['start']}–{i['end']} | {i['topic']} | {i['minutes']} | "
                     f"{i.get('owner', '') or '—'} |")
    return "\n".join(lines)


DEMO_CSV = """topic,minutes,owner
План на неделю,20,Стас
Подбор объектов под запрос,35,Анна
Разбор воронки,25,Стас
Согласование скидок,20,Анна
"""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def chk(name, cond):
        checks.append((name, bool(cond)))

    tmp = Path("/tmp/meeting_agenda_self_test.csv")
    tmp.write_text(DEMO_CSV, encoding="utf-8")
    rows, header = read_rows(str(tmp))
    chk("строки прочитаны", len(rows) == 4)
    chk("колонка темы есть", "topic" in header)

    a = build(rows, "10:00", 0, 0)
    chk("пункты собраны", a["items_total"] == 4)
    chk("начало посчитано", a["start"] == "10:00")
    chk("конец посчитан", a["end"] == "11:40")
    chk("общее время", a["total_minutes"] == 100)
    chk("время на пункты", a["speaking_minutes"] == 100)
    chk("владелец сохранён", a["items"][0]["owner"] == "Стас")
    b = build(rows, "10:00", 2, 10)
    chk("перерыв вставлен", any(i["kind"] == "break" for i in b["items"]))
    chk("время перерыва учтено", b["total_minutes"] == 110)
    chk("нет переполнения", b["overflow"] is False)
    c = build(rows, "10:00", 0, 0, 60)
    chk("переполнение найдено", c["overflow"] is True)
    chk("рендер — таблица", "| Время |" in render(a))
    chk("json сериализуется", isinstance(json.dumps(a, ensure_ascii=False), str))
    chk("время разобрано", parse_time("09:30") == 570)
    chk("формат времени", fmt_time(570) == "09:30")
    chk("пустые темы пропущены",
        build([{"topic": "", "minutes": "10"}], "10:00", 0, 0)["items_total"] == 0)
    tmp.unlink()
    ok = all(c[1] for c in checks)
    for name, r in checks:
        print(("PASS " if r else "FAIL ") + name)
    print(f"{'PASS' if ok else 'FAIL'} {sum(c[1] for c in checks)}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="meeting-agenda — таймингованная повестка")
    ap.add_argument("--input", "-i", help="CSV с пунктами topic,minutes[,owner]")
    ap.add_argument("--start", default="10:00", help="время начала ЧЧ:ММ")
    ap.add_argument("--break-after", type=int, default=0, help="после скольких пунктов — перерыв")
    ap.add_argument("--break-minutes", type=int, default=0, help="длительность перерыва")
    ap.add_argument("--limit", type=int, default=None, help="лимит общего времени, мин")
    ap.add_argument("--out", help="файл для повестки")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        tmp = Path("/tmp/meeting_agenda_demo.csv")
        tmp.write_text(DEMO_CSV, encoding="utf-8")
        rows, _ = read_rows(str(tmp))
        a = build(rows, args.start, args.break_after, args.break_minutes, args.limit)
        tmp.unlink()
    else:
        if not args.input:
            ap.print_help()
            return 1
        p = Path(args.input)
        if not p.is_file():
            print(f"Файл не найден: {p}", file=sys.stderr)
            return 1
        rows, _ = read_rows(args.input)
        try:
            a = build(rows, args.start, args.break_after, args.break_minutes, args.limit)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1

    text = json.dumps(a, ensure_ascii=False, indent=2) if args.json else render(a)
    if args.out:
        op = Path(args.out).expanduser()
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(text + "\n", encoding="utf-8")
        print(f"Повестка записана: {op}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
