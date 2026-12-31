#!/usr/bin/env python3
"""log-parser — разбор текстового лога: уровни, частота сообщений, таймлайн, фильтры.

Использование:
    python3 log_parser.py --file app.log
    python3 log_parser.py --file app.log --level ERROR --top 10 --json
    python3 log_parser.py --file app.log --timeline hour --out report.txt
    python3 log_parser.py --demo
    python3 log_parser.py --self-test

Что делает:
  1) Разбирает строки лога вида «2026-01-15 10:23:45 LEVEL сообщение»
     (поддерживает ISO-время с 'T' и уровни ERROR/WARN/WARNING/INFO/DEBUG/TRACE/FATAL).
  2) Считает количество строк по уровням, собирает частые сообщения (нормализуя числа и id),
     строит таймлайн по часам/дням.
  3) Умеет фильтровать по уровню и по тексту (--contains), искать исключения (--errors-only).
  4) Печатает отчёт или JSON, при --out пишет отчёт в файл.
  Код выхода: 0 — успех, 1 — ошибка ввода, 2 — в логе не найдено подходящих строк.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

TS_RE = re.compile(r"^(?P<ts>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2})?)")
LEVEL_RE = re.compile(r"\b(FATAL|ERROR|WARN|WARNING|INFO|DEBUG|TRACE|CRITICAL)\b", re.I)
LEVEL_ALIASES = {"WARNING": "WARN", "CRITICAL": "FATAL"}
ORDER = ["FATAL", "ERROR", "WARN", "INFO", "DEBUG", "TRACE"]
NUM_RE = re.compile(r"\d+")


def normalize_level(raw: str) -> str:
    level = raw.upper()
    return LEVEL_ALIASES.get(level, level)


def parse_line(line: str) -> dict:
    entry = {"timestamp": None, "level": None, "message": line.strip(), "raw": line.rstrip()}
    ts = TS_RE.match(line.strip())
    if ts:
        entry["timestamp"] = ts.group("ts")
        rest = line.strip()[ts.end():].strip()
    else:
        rest = line.strip()
    lvl = LEVEL_RE.search(rest)
    if lvl:
        entry["level"] = normalize_level(lvl.group(1))
        rest = (rest[:lvl.start()] + rest[lvl.end():]).strip()
    entry["message"] = rest
    return entry


def normalize_message(message: str) -> str:
    text = NUM_RE.sub("N", message.strip())
    return re.sub(r"\s+", " ", text)


def parse_log(text: str) -> list[dict]:
    entries = []
    for line in text.splitlines():
        if not line.strip():
            continue
        entries.append(parse_line(line))
    return entries


def filter_entries(entries: list[dict], level: str | None, contains: str | None,
                   errors_only: bool) -> list[dict]:
    out = []
    for e in entries:
        if level and (e["level"] or "").upper() != level.upper():
            continue
        if errors_only and e["level"] not in ("ERROR", "FATAL"):
            continue
        if contains and contains.lower() not in e["message"].lower():
            continue
        out.append(e)
    return out


def build_report(entries: list[dict], top: int, timeline: str) -> dict:
    levels = Counter(e["level"] or "UNKNOWN" for e in entries)
    messages = Counter(normalize_message(e["message"]) for e in entries if e["message"])
    buckets: Counter = Counter()
    for e in entries:
        ts = e["timestamp"]
        if not ts:
            continue
        if timeline == "hour":
            buckets[ts[:13].replace("T", " ")] += 1
        elif timeline == "day":
            buckets[ts[:10]] += 1
        else:
            buckets[ts[:10]] += 1
    ordered_levels = {lvl: levels.get(lvl, 0) for lvl in ORDER if levels.get(lvl)}
    for lvl, cnt in levels.items():
        ordered_levels.setdefault(lvl, cnt)
    return {
        "total": len(entries),
        "levels": ordered_levels,
        "errors": levels.get("ERROR", 0) + levels.get("FATAL", 0),
        "top_messages": [{"message": m, "count": c} for m, c in messages.most_common(top)],
        "timeline": [{"bucket": b, "count": c} for b, c in sorted(buckets.items())],
        "parsed_levels": sum(1 for e in entries if e["level"]),
    }


def render(report: dict, entries: list[dict], show_lines: int) -> str:
    lines = [f"Строк в логе: {report['total']}",
             f"С уровнем: {report['parsed_levels']}, ошибок (ERROR+FATAL): {report['errors']}",
             "", "Уровни:"]
    for lvl, cnt in report["levels"].items():
        lines.append(f"  {lvl:<8} {cnt}")
    lines.append("")
    lines.append("Частые сообщения:")
    for item in report["top_messages"]:
        lines.append(f"  {item['count']:>5}  {item['message'][:90]}")
    if report["timeline"]:
        lines.append("")
        lines.append("Таймлайн:")
        for item in report["timeline"]:
            lines.append(f"  {item['bucket']}  {'#' * min(item['count'], 40)} {item['count']}")
    if show_lines and entries:
        lines.append("")
        lines.append("Последние строки:")
        for e in entries[-show_lines:]:
            lines.append(f"  [{e['timestamp'] or '—'}] {e['level'] or '—'}: {e['message'][:100]}")
    return "\n".join(lines)


DEMO_LOG = """2026-01-15 10:00:01 INFO service started on port 8080
2026-01-15 10:00:05 INFO request id=1001 handled in 12ms
2026-01-15 10:01:12 WARN queue depth 87 near limit
2026-01-15 10:02:44 ERROR timeout calling api.example.com after 30s
2026-01-15 10:03:10 ERROR timeout calling api.example.com after 31s
2026-01-15 11:00:00 INFO request id=1002 handled in 9ms
2026-01-15 11:04:20 FATAL database connection lost
2026-01-15 11:05:00 ERROR database connection lost
"""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    entries = parse_log(DEMO_LOG)
    check("строки разобраны", len(entries) == 8)
    check("время извлечено", entries[0]["timestamp"] == "2026-01-15 10:00:01")
    check("уровень извлечён", entries[0]["level"] == "INFO")
    check("сообщение без метки", entries[0]["message"] == "service started on port 8080")
    check("WARNING нормализован", normalize_level("WARNING") == "WARN")
    rep = build_report(entries, 3, "hour")
    check("всего строк", rep["total"] == 8)
    check("ошибки и фатал посчитаны", rep["errors"] == 4)
    check("уровни посчитаны", rep["levels"]["INFO"] == 3 and rep["levels"]["ERROR"] == 3 and rep["levels"]["FATAL"] == 1)
    check("частое сообщение", rep["top_messages"][0]["count"] == 2)
    check("нормализация чисел", "N" in rep["top_messages"][0]["message"])
    check("таймлайн по часам", len(rep["timeline"]) == 2)
    errs = filter_entries(entries, None, None, True)
    check("только ошибки", len(errs) == 4)
    warns = filter_entries(entries, "WARN", None, False)
    check("фильтр по уровню", len(warns) == 1)
    found = filter_entries(entries, None, "timeout", False)
    check("фильтр по тексту", len(found) == 2)
    check("рендер не пустой", "Уровни" in render(rep, entries, 2))
    check("json сериализуется", json.dumps(rep, ensure_ascii=False) is not None)
    check("пустой лог", parse_log("") == [])

    failed = [n for n, ok in checks if not ok]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{'PASS' if not failed else 'FAIL'} {len(checks) - len(failed)}/{len(checks)}")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="log-parser — разбор текстового лога")
    ap.add_argument("--file", "-f", help="файл лога")
    ap.add_argument("--level", help="оставить только этот уровень (ERROR, WARN, INFO...)")
    ap.add_argument("--contains", help="оставить только строки с этой подстрокой")
    ap.add_argument("--errors-only", action="store_true", help="только ERROR и FATAL")
    ap.add_argument("--top", type=int, default=5, help="сколько частых сообщений показать")
    ap.add_argument("--timeline", default="hour", choices=("hour", "day"), help="шаг таймлайна")
    ap.add_argument("--show-lines", type=int, default=0, help="показать последние N строк")
    ap.add_argument("--json", action="store_true", help="вывод в JSON")
    ap.add_argument("--out", help="файл для записи отчёта")
    ap.add_argument("--demo", action="store_true", help="демо-пример")
    ap.add_argument("--self-test", action="store_true", help="самопроверка")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        print("Демо: разбор лога сервиса")
        entries = parse_log(DEMO_LOG)
        rep = build_report(entries, args.top, args.timeline)
        print(render(rep, entries, 3))
        return 0

    if not args.file:
        ap.error("нужен --file (см. --help)")
    path = Path(args.file)
    if not path.exists():
        print(f"Файл не найден: {path}", file=sys.stderr)
        return 1
    entries = parse_log(path.read_text(encoding="utf-8", errors="replace"))
    if not entries:
        print("Лог пуст", file=sys.stderr)
        return 2
    filtered = filter_entries(entries, args.level, args.contains, args.errors_only)
    if not filtered:
        print("Не найдено строк под фильтр", file=sys.stderr)
        return 2
    rep = build_report(filtered, args.top, args.timeline)
    text = json.dumps(rep, ensure_ascii=False, indent=2) if args.json else render(rep, filtered, args.show_lines)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"Записано: {out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
