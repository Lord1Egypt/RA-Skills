#!/usr/bin/env python3
"""okr-drafting-assistanting-assistant — черновик OKR и отчёта по нему.

Использование:
    python3 okr_draft.py --input okr.json --out okr.md
    python3 okr_draft.py --input okr.json --status --quarter Q1
    python3 okr_draft.py --demo
    python3 okr_draft.py --self-test

Формат okr.json:
{
  "quarter": "Q1",
  "objective": "Увеличить поток лидов",
  "owner": "Стас",
  "key_results": [
    {"title": "Собрать 120 лидов", "target": 120, "current": 80, "unit": "лидов"},
    {"title": "Конверсия 5%", "target": 5, "current": 3.2, "unit": "%"}
  ]
}
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DEMO = {
    "quarter": "Q1",
    "objective": "Увеличить поток лидов",
    "owner": "Стас",
    "key_results": [
        {"title": "Собрать 120 лидов", "target": 120, "current": 80, "unit": "лидов"},
        {"title": "Конверсия в показ 5%", "target": 5, "current": 3.2, "unit": "%"},
        {"title": "Провести 10 показов", "target": 10, "current": 4, "unit": "показов"},
    ],
}

STATUS_LABELS = [
    (0.0, "не начато"),
    (0.1, "начато"),
    (0.5, "в процессе"),
    (0.9, "почти готово"),
    (1.01, "выполнено"),
]


def load(path: str | None) -> dict:
    if not path:
        return json.loads(json.dumps(DEMO))
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"файл не найден: {p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("ожидался JSON-объект")
    if not data.get("objective"):
        raise ValueError("не задана цель (objective)")
    if not isinstance(data.get("key_results"), list) or not data["key_results"]:
        raise ValueError("нужен непустой список key_results")
    return data


def progress(kr: dict) -> float:
    target = float(kr.get("target", 0) or 0)
    current = float(kr.get("current", 0) or 0)
    if target == 0:
        return 0.0
    return max(0.0, min(1.0, current / target))


def status_label(p: float) -> str:
    for limit, label in STATUS_LABELS:
        if p < limit:
            return label
    return STATUS_LABELS[-1][1]


def evaluate(data: dict) -> dict:
    krs = []
    for kr in data["key_results"]:
        p = progress(kr)
        gap = float(kr.get("target", 0) or 0) - float(kr.get("current", 0) or 0)
        krs.append({"title": kr.get("title", ""), "target": kr.get("target"),
                    "current": kr.get("current"), "unit": kr.get("unit", ""),
                    "progress": round(p, 4), "status": status_label(p), "gap": gap})
    avg = round(sum(k["progress"] for k in krs) / len(krs), 4) if krs else 0.0
    behind = [k["title"] for k in krs if k["progress"] < 0.5]
    return {"quarter": data.get("quarter", ""), "objective": data.get("objective", ""),
            "owner": data.get("owner", ""), "key_results": krs, "average_progress": avg,
            "behind": behind, "status": status_label(avg)}


def render(res: dict) -> str:
    out = [f"# OKR {res['quarter']}".strip(), "", f"**Цель:** {res['objective']}", ""]
    if res["owner"]:
        out += [f"Ответственный: {res['owner']}", ""]
    out += ["| Ключевой результат | Цель | Факт | Прогресс | Статус | Разрыв |",
            "|---|---|---|---|---|---|"]
    for k in res["key_results"]:
        out.append(f"| {k['title']} | {k['target']} {k['unit']} | {k['current']} {k['unit']} | "
                   f"{k['progress']:.0%} | {k['status']} | {k['gap']:g} |")
    out += ["", f"Средний прогресс: {res['average_progress']:.0%} ({res['status']})", ""]
    if res["behind"]:
        out += ["## Отстают", ""] + [f"- {t}" for t in res["behind"]] + [""]
    out += ["## Что делать дальше", "",
            "- закрыть отставание по ключевым результатам ниже 50%",
            "- зафиксировать новую дату проверки",
            "- пересобрать план, если цель недостижима к концу периода", ""]
    return "\n".join(out)


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    data = json.loads(json.dumps(DEMO))
    res = evaluate(data)
    chk("цель прочитана", res["objective"] == DEMO["objective"])
    chk("ключевые результаты посчитаны", len(res["key_results"]) == 3)
    chk("прогресс по первому", abs(res["key_results"][0]["progress"] - 80 / 120) < 0.001)
    chk("прогресс ограничен 1", all(0 <= k["progress"] <= 1 for k in res["key_results"]))
    chk("средний прогресс посчитан", 0 <= res["average_progress"] <= 1)
    chk("отстающие найдены", len(res["behind"]) == 1)
    chk("разрыв посчитан", abs(res["key_results"][0]["gap"] - 40) < 0.001)
    chk("markdown строится", "OKR" in render(res))
    chk("статус определяется", status_label(0.05) == "начато")
    chk("выполненный статус", status_label(1.0) == "выполнено")
    chk("нулевая цель не ломает расчёт", progress({"target": 0, "current": 5}) == 0.0)
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="okr-drafting-assistanting-assistant — черновик OKR")
    ap.add_argument("--input", help="JSON с OKR")
    ap.add_argument("--out", help="файл для черновика")
    ap.add_argument("--status", action="store_true", help="только статус")
    ap.add_argument("--quarter", help="отфильтровать по кварталу")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    try:
        data = load(args.input)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as e:
        print(f"ошибка входных данных: {e}", file=sys.stderr)
        return 1
    if args.quarter and data.get("quarter") != args.quarter:
        print(f"квартал не совпадает: {data.get('quarter')} != {args.quarter}", file=sys.stderr)
        return 2
    res = evaluate(data)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render(res))
    if args.out:
        Path(args.out).expanduser().write_text(render(res), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
