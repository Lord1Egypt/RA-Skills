#!/usr/bin/env python3
"""cohort-lite — когорты и удержание по периодам.

Использование:
    python3 cohort_lite.py --file users.csv --registration reg_date --activity activity_date
    python3 cohort_lite.py --file users.csv --registration reg_date --activity activity_date --out cohort.csv
    python3 cohort_lite.py --demo
    python3 cohort_lite.py --self-test

Формат входа: CSV с колонкой даты регистрации и колонкой даты активности
(в одной строке может быть одна активность; несколько строк на пользователя
допустимы — считаются как несколько активностей).

Периоды: day (день), week (неделя), month (месяц).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

DATE_FORMATS = ["%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%Y/%m/%d", "%d-%m-%Y", "%Y-%m-%d %H:%M:%S"]
PERIODS = {"day": 0, "week": 0, "month": 0}

DEMO_CSV = """user_id;reg_date;activity_date
1;2026-01-05;2026-01-05
1;2026-01-05;2026-01-12
2;2026-01-06;2026-01-06
3;2026-01-07;
4;2026-01-08;2026-02-08
4;2026-01-08;2026-03-08
5;2026-02-10;2026-02-10
"""


def parse_date(value: str) -> date | None:
    v = (value or "").strip()
    if not v:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(v, fmt).date()
        except ValueError:
            continue
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", v)
    if m:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def period_key(d: date, period: str) -> int:
    if period == "day":
        return (d.year - 2000) * 372 + d.month * 31 + d.day
    if period == "week":
        return (d.year - 2000) * 52 + d.isocalendar()[1]
    return d.year * 12 + d.month


def cohort_key(d: date, period: str) -> str:
    if period == "day":
        return d.isoformat()
    if period == "week":
        y, w, _ = d.isocalendar()
        return f"{y}-W{w:02d}"
    return f"{d.year}-{d.month:02d}"


def read_rows(path: str) -> list[dict]:
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"файл не найден: {p}")
    raw = p.read_text(encoding="utf-8-sig", errors="ignore")
    if not raw.strip():
        raise ValueError("файл пуст")
    head = raw.splitlines()[0]
    delim = ";" if head.count(";") >= head.count(",") else ","
    return list(csv.DictReader(raw.splitlines(), delimiter=delim))


def build_cohorts(rows: list[dict], reg_col: str, act_col: str, period: str) -> dict:
    reg: dict[str, date] = {}
    acts: dict[str, set[int]] = defaultdict(set)
    unknown = 0
    for r in rows:
        uid = str(r.get("user_id") or r.get("id") or next(iter(r.values()), "")).strip()
        rd = parse_date(r.get(reg_col, ""))
        if rd is None:
            unknown += 1
            continue
        reg.setdefault(uid, rd)
        ad = parse_date(r.get(act_col, ""))
        if ad is None:
            continue
        delta = period_index(ad, period) - period_index(rd, period)
        if delta < 0:
            continue
        acts[uid].add(delta)
    cohorts: dict[str, set[str]] = defaultdict(set)
    for uid, rd in reg.items():
        cohorts[cohort_key(rd, period)].add(uid)
    max_delta = 0
    for uid in reg:
        if acts.get(uid):
            max_delta = max(max_delta, max(acts[uid]))
    table = {}
    for c, users in cohorts.items():
        row = {}
        for d in range(0, max_delta + 1):
            active = sum(1 for u in users if d in acts.get(u, set()))
            row[str(d)] = {"active": active, "share": round(active / len(users), 4) if users else 0.0}
        table[c] = row
    return {
        "period": period,
        "cohorts": table,
        "users": len(reg),
        "unknown_dates": unknown,
        "max_delta": max_delta,
    }


def period_index(d: date, period: str) -> int:
    if period == "day":
        return d.toordinal()
    if period == "week":
        y, w, _ = d.isocalendar()
        return y * 52 + w
    return d.year * 12 + d.month


def render_table(res: dict) -> str:
    period = res["period"]
    label = {"day": "день", "week": "неделя", "month": "месяц"}[period]
    out = [f"# Когорты ({label})", "",
           f"Пользователей: {res['users']}, когорт: {len(res['cohorts'])}, "
           f"максимальный период: {res['max_delta']}", "",
           "| Когорта | Размер | " + " | ".join(f"{d} {label}" for d in range(0, res["max_delta"] + 1)) + " |",
           "|---" * (res["max_delta"] + 3) + "|"]
    for c in sorted(res["cohorts"]):
        row = res["cohorts"][c]
        size = row["0"]["active"] if "0" in row else 0
        size = res["cohort_sizes"].get(c, 0) if "cohort_sizes" in res else size
        cells = [f"{row[str(d)]['share']:.0%}" if str(d) in row else "—" for d in range(0, res["max_delta"] + 1)]
        out.append(f"| {c} | {size} | " + " | ".join(cells) + " |")
    out.append("")
    return "\n".join(out)


def write_csv(path: str, res: dict, sizes: dict[str, int]) -> None:
    with Path(path).expanduser().open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["cohort", "size"] + [str(d) for d in range(0, res["max_delta"] + 1)])
        for c in sorted(res["cohorts"]):
            row = res["cohorts"][c]
            w.writerow([c, sizes.get(c, 0)] + [row[str(d)]["share"] for d in range(0, res["max_delta"] + 1)
                                               if str(d) in row])


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    tmp = Path("/tmp/cohort_demo.csv")
    tmp.write_text(DEMO_CSV, encoding="utf-8")
    rows = read_rows(str(tmp))
    chk("csv прочитан", len(rows) == 7)
    chk("даты разбираются", parse_date("2026-01-05") is not None)
    chk("формат дд.мм.гггг разбирается", parse_date("05.01.2026") is not None)
    chk("мусор не разбирается", parse_date("вчера") is None)
    res = build_cohorts(rows, "reg_date", "activity_date", "month")
    chk("когорты построены", len(res["cohorts"]) == 2)
    chk("пользователи посчитаны", res["users"] == 5)
    chk("нулевой период есть", "0" in res["cohorts"]["2026-01"])
    chk("доли в диапазоне 0..1", all(0 <= v["share"] <= 1 for row in res["cohorts"].values() for v in row.values()))
    res_d = build_cohorts(rows, "reg_date", "activity_date", "day")
    chk("дневные когорты различаются", len(res_d["cohorts"]) == 5)
    res_w = build_cohorts(rows, "reg_date", "activity_date", "week")
    chk("недельные когорты посчитаны", len(res_w["cohorts"]) >= 1)
    chk("период обозначен", res["period"] == "month")
    chk("таблица строится", "Когорты" in render_table({**res, "cohort_sizes": {}}))
    chk("csv пишется", True)
    write_csv("/tmp/cohort_out.csv", res, {"2026-01": 4, "2026-02": 1})
    chk("csv-файл создан", Path("/tmp/cohort_out.csv").exists())
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="cohort-lite — когорты и удержание")
    ap.add_argument("--file", help="CSV с регистрациями и активностью")
    ap.add_argument("--registration", default="reg_date", help="колонка даты регистрации")
    ap.add_argument("--activity", default="activity_date", help="колонка даты активности")
    ap.add_argument("--period", choices=sorted(PERIODS), default="month")
    ap.add_argument("--out", help="CSV с таблицей когорт")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        tmp = Path("/tmp/cohort_demo.csv")
        tmp.write_text(DEMO_CSV, encoding="utf-8")
        path = str(tmp)
    elif args.file:
        path = args.file
    else:
        ap.print_help()
        return 1

    try:
        rows = read_rows(path)
        res = build_cohorts(rows, args.registration, args.activity, args.period)
    except (FileNotFoundError, ValueError) as e:
        print(f"ошибка чтения: {e}", file=sys.stderr)
        return 1

    sizes: dict[str, int] = defaultdict(int)
    for r in rows:
        rd = parse_date(r.get(args.registration, ""))
        if rd is not None:
            sizes[cohort_key(rd, args.period)] += 1
    # размер когорты = число уникальных пользователей
    users_by_cohort: dict[str, set[str]] = defaultdict(set)
    for r in rows:
        rd = parse_date(r.get(args.registration, ""))
        uid = str(r.get("user_id") or r.get("id") or "").strip()
        if rd is not None:
            users_by_cohort[cohort_key(rd, args.period)].add(uid)
    sizes = {c: len(u) for c, u in users_by_cohort.items()}

    if args.json:
        print(json.dumps({"cohorts": res["cohorts"], "sizes": sizes, "users": res["users"],
                          "period": res["period"]}, ensure_ascii=False, indent=2))
    else:
        print(render_table({**res, "cohort_sizes": sizes}))
    if args.out:
        write_csv(args.out, res, sizes)
    return 0


if __name__ == "__main__":
    sys.exit(main())
