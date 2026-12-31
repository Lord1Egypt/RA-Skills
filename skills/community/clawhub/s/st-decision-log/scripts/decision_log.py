#!/usr/bin/env python3
"""decision-log — журнал решений в JSONL: добавление, история по ключу, поиск конфликтов.

Формат записи (одна строка JSON):
    {"key": "срок", "date": "2026-01-15", "context": "...", "options": ["a", "b"],
     "decision": "...", "owner": "Стас"}

Использование:
    python3 decision_log.py --log decisions.jsonl --key срок --context "..." \
        --option "вариант А" --option "вариант Б" --decision "выбрали А" --owner Стас
    python3 decision_log.py --log decisions.jsonl --list
    python3 decision_log.py --log decisions.jsonl --key срок
    python3 decision_log.py --demo
    python3 decision_log.py --self-test
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path


def now_date() -> str:
    return date.today().isoformat()


def read_log(path: Path) -> list[dict]:
    if not path.exists():
        return []
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return entries


def write_entry(path: Path, entry: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return path


def make_entry(key: str, context: str, options: list[str], decision: str, owner: str,
               entry_date: str) -> dict:
    return {
        "key": key.strip(),
        "date": entry_date or now_date(),
        "context": context.strip(),
        "options": [o.strip() for o in options if o.strip()],
        "decision": decision.strip(),
        "owner": owner.strip(),
    }


def find_conflicts(entries: list[dict]) -> list[dict]:
    """Одно и то же решение по одному ключу в одну дату с разным текстом."""
    buckets: dict[tuple[str, str], set[str]] = {}
    for e in entries:
        key = (e.get("key", ""), e.get("date", ""))
        buckets.setdefault(key, set()).add(e.get("decision", ""))
    conflicts = []
    for (key, day), decisions in buckets.items():
        if len(decisions) > 1:
            conflicts.append({"key": key, "date": day, "decisions": sorted(decisions)})
    return conflicts


def by_key(entries: list[dict], key: str) -> list[dict]:
    return [e for e in entries if e.get("key") == key]


def render(entries: list[dict], key: str | None = None, conflicts: list[dict] | None = None) -> str:
    lines = []
    if key:
        found = by_key(entries, key)
        lines.append(f"История по ключу «{key}»: записей {len(found)}")
        for e in found:
            lines.append(f"  {e.get('date', '?')} — {e.get('decision', '')}"
                         + (f" ({e.get('owner', '')})" if e.get("owner") else ""))
    else:
        lines.append(f"Записей: {len(entries)}")
        for e in entries:
            lines.append(f"  {e.get('date', '?')} · {e.get('key', '?')} — {e.get('decision', '')}")
    if conflicts:
        lines.append("")
        lines.append(f"Конфликты: {len(conflicts)}")
        for c in conflicts:
            lines.append(f"  {c['date']} · {c['key']}: " + " | ".join(c["decisions"]))
    return "\n".join(lines)


DEMO_LOG = """{"key": "срок", "date": "2026-01-15", "context": "Выбрали темп", "options": ["быстро", "средне"], "decision": "Средний темп", "owner": "Стас"}
{"key": "срок", "date": "2026-02-01", "context": "Пересмотрели", "options": ["быстро"], "decision": "Быстрый темп", "owner": "Стас"}
"""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    tmp = Path("/tmp/decision_log_self_test.jsonl")
    if tmp.exists():
        tmp.unlink()
    entry = make_entry("срок", "Выбрали темп", ["быстро", "средне"], "Средний темп", "Стас", "2026-01-15")
    check("ключ сохранён", entry["key"] == "срок")
    check("опции почищены", entry["options"] == ["быстро", "средне"])
    check("дата передана", entry["date"] == "2026-01-15")
    write_entry(tmp, entry)
    entries = read_log(tmp)
    check("запись прочитана", len(entries) == 1)
    check("JSONL валиден", entries[0]["decision"] == "Средний темп")

    write_entry(tmp, make_entry("срок", "Пересмотрели", ["быстро"], "Быстрый темп", "Стас", "2026-02-01"))
    entries = read_log(tmp)
    check("две записи", len(entries) == 2)
    check("история по ключу", len(by_key(entries, "срок")) == 2)
    check("другой ключ пуст", by_key(entries, "цена") == [])

    tmp.write_text(DEMO_LOG, encoding="utf-8")
    demo_entries = read_log(tmp)
    check("демо-лог прочитан", len(demo_entries) == 2)
    conflicts = find_conflicts(demo_entries)
    check("конфликтов нет (разные даты)", len(conflicts) == 0)

    same_day = [make_entry("к", "ctx", ["a"], "первое", "С", "2026-03-01"),
                make_entry("к", "ctx", ["b"], "второе", "С", "2026-03-01")]
    check("конфликт найден", len(find_conflicts(same_day)) == 1)
    check("в конфликте два решения", len(find_conflicts(same_day)[0]["decisions"]) == 2)

    tmp.write_text("не json\n{\"key\": \"a\"}\n", encoding="utf-8")
    check("битые строки пропущены", len(read_log(tmp)) == 1)
    tmp.unlink()

    check("рендер", "Записей" in render(entries))
    check("рендер по ключу", "История по ключу" in render(entries, "срок"))
    check("json сериализуется", json.dumps(entries, ensure_ascii=False) is not None)
    check("дата по умолчанию", len(make_entry("k", "c", [], "d", "o", "")["date"]) == 10)

    failed = [n for n, ok in checks if not ok]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{'PASS' if not failed else 'FAIL'} {len(checks) - len(failed)}/{len(checks)}")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="decision-log — журнал решений в JSONL")
    ap.add_argument("--log", "-l", default="decisions.jsonl", help="файл журнала")
    ap.add_argument("--key", "-k", help="ключ решения")
    ap.add_argument("--context", help="контекст")
    ap.add_argument("--option", action="append", default=[], help="вариант (можно повторять)")
    ap.add_argument("--decision", "-d", help="принятое решение")
    ap.add_argument("--owner", "-o", help="владелец")
    ap.add_argument("--date", help="дата в формате ГГГГ-ММ-ДД")
    ap.add_argument("--list", action="store_true", help="показать все записи")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        tmp = Path("/tmp/decision_log_demo.jsonl")
        tmp.write_text(DEMO_LOG, encoding="utf-8")
        entries = read_log(tmp)
        print(render(entries))
        print()
        print(render(entries, "срок"))
        tmp.unlink()
        return 0

    path = Path(args.log)
    if args.list or (not args.key and not args.decision):
        entries = read_log(path)
        if not entries:
            print(f"Журнал пуст или не найден: {path}", file=sys.stderr)
            return 1
        conflicts = find_conflicts(entries)
        if args.json:
            print(json.dumps({"entries": entries, "conflicts": conflicts},
                             ensure_ascii=False, indent=2))
        else:
            print(render(entries, conflicts=conflicts))
        return 2 if conflicts else 0

    if not args.key or not args.decision:
        print("Нужны --key и --decision (см. --help)", file=sys.stderr)
        return 1
    entry = make_entry(args.key, args.context or "", args.option, args.decision,
                       args.owner or "", args.date or "")
    write_entry(path, entry)
    print(f"Записано в {path}: {entry['key']} — {entry['decision']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
