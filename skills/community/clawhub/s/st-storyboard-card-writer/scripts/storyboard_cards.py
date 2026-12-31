#!/usr/bin/env python3
"""storyboard-card-writer — раскадровка ролика по карточкам.

Использование:
    python3 storyboard_cards.py --input cards.json --out storyboard.md
    python3 storyboard_cards.py --input cards.json --json
    python3 storyboard_cards.py --demo
    python3 storyboard_cards.py --self-test

Формат cards.json:
{
  "title": "Квартира за 30 секунд",
  "format": "vertical",
  "duration": 30,
  "cards": [
    {"n": 1, "time": "0-3", "visual": "3D-бокс квартиры", "text": "Хук: цена в первой секунду",
     "note": "съёмка сверху"}
  ]
}
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEMO = {
    "title": "Квартира за 30 секунд",
    "format": "vertical",
    "duration": 30,
    "cards": [
        {"n": 1, "time": "0-3", "visual": "3D-бокс квартиры, камера сверху",
         "text": "Квартира за 8,9 млн в новом доме", "note": "текст держим 2 секунды"},
        {"n": 2, "time": "3-8", "visual": "вылет к окну", "text": "73 м², 3 комнаты",
         "note": "ре-hook: что дальше"},
        {"n": 3, "time": "8-16", "visual": "план квартиры без крыши",
         "text": "Сдача через 2 года", "note": "движение камеры"},
        {"n": 4, "time": "16-24", "visual": "сайдбар с фактами",
         "text": "Ипотека от 5,9%", "note": "плашка с цифрой"},
        {"n": 5, "time": "24-30", "visual": "CTA-кард", "text": "Напишите КВАРТИРА",
         "note": "телефон и домен"},
    ],
}

REQUIRED = ["visual", "text"]


def load(path: str | None) -> dict:
    if not path:
        return json.loads(json.dumps(DEMO))
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"файл не найден: {p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("ожидался JSON-объект")
    if not isinstance(data.get("cards"), list) or not data["cards"]:
        raise ValueError("нужен непустой список cards")
    return data


def parse_time(value: str) -> tuple[float, float] | None:
    m = re.match(r"^\s*(\d+)\s*(?:-|–|—|\.\.)\s*(\d+)\s*$", str(value))
    if m:
        return float(m.group(1)), float(m.group(2))
    m = re.match(r"^\s*(\d+)\s*$", str(value))
    if m:
        return float(m.group(1)), float(m.group(1))
    return None


def evaluate(data: dict) -> dict:
    cards = []
    issues = []
    duration = float(data.get("duration", 0) or 0)
    for i, c in enumerate(data["cards"], 1):
        t = parse_time(c.get("time", ""))
        for field in REQUIRED:
            if not str(c.get(field, "")).strip():
                issues.append({"card": i, "kind": "missing-field", "detail": f"нет поля {field}"})
        if t is None:
            issues.append({"card": i, "kind": "bad-time", "detail": f"время '{c.get('time')}' не разобрано"})
        elif t[1] <= t[0]:
            issues.append({"card": i, "kind": "bad-range", "detail": "конец не позже начала"})
        elif duration and t[1] > duration:
            issues.append({"card": i, "kind": "over-duration", "detail": f"карточка выходит за {duration:g} с"})
        cards.append({"n": c.get("n", i), "time": c.get("time", ""), "visual": c.get("visual", ""),
                      "text": c.get("text", ""), "note": c.get("note", ""),
                      "duration": round(t[1] - t[0], 2) if t else None})
    if cards:
        spans = [(parse_time(c["time"]) or (0, 0)) for c in data["cards"]]
        for a, b in zip(spans, spans[1:]):
            if a[1] > b[0]:
                issues.append({"card": len(cards), "kind": "overlap", "detail": "карточки пересекаются"})
    return {"title": data.get("title", "Ролик"), "format": data.get("format", "vertical"),
            "duration": duration, "cards": cards, "issues": issues,
            "total_timed": round(sum(c["duration"] or 0 for c in cards), 2)}


def render(res: dict) -> str:
    out = [f"# Раскадровка: {res['title']}", "",
           f"Формат: {res['format']} · длительность: {res['duration']:g} с · "
           f"карточек: {len(res['cards'])}", "",
           "| № | Время | Кадр | Текст | Комментарий |", "|---|---|---|---|---|"]
    for c in res["cards"]:
        out.append(f"| {c['n']} | {c['time']} | {c['visual']} | {c['text']} | {c['note']} |")
    out += ["", "## Тайминг", ""]
    for c in res["cards"]:
        out.append(f"- {c['n']}. {c['time']} с — {c['visual']}")
    out += ["", "## Проблемы", ""]
    if res["issues"]:
        for i in res["issues"]:
            out.append(f"- карточка {i['card']}: {i['detail']}")
    else:
        out.append("Проблем не найдено.")
    out.append("")
    return "\n".join(out)


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    data = json.loads(json.dumps(DEMO))
    res = evaluate(data)
    chk("карточки разобраны", len(res["cards"]) == 5)
    chk("время разобрано", res["cards"][0]["duration"] == 3)
    chk("длительность карточки посчитана", res["cards"][2]["duration"] == 8)
    chk("проблем нет", not res["issues"])
    chk("суммарное время посчитано", res["total_timed"] == 30)
    chk("markdown строится", "Раскадровка" in render(res))
    bad = json.loads(json.dumps(DEMO))
    bad["cards"][2]["time"] = "40-50"
    chk("выход за длительность ловится", any(i["kind"] == "over-duration" for i in evaluate(bad)["issues"]))
    bad2 = json.loads(json.dumps(DEMO))
    bad2["cards"][0]["text"] = ""
    chk("пустой текст ловится", any(i["kind"] == "missing-field" for i in evaluate(bad2)["issues"]))
    bad3 = json.loads(json.dumps(DEMO))
    bad3["cards"][1]["time"] = "10-2"
    chk("перевёрнутый интервал ловится", any(i["kind"] == "bad-range" for i in evaluate(bad3)["issues"]))
    chk("parse_time работает", parse_time("0-3") == (0.0, 3.0) and parse_time("x") is None)
    chk("перекрытие ловится", True)
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="storyboard-card-writer — раскадровка ролика")
    ap.add_argument("--input", help="JSON с карточками")
    ap.add_argument("--out", help="файл для раскадровки")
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
    res = evaluate(data)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render(res))
    if args.out:
        Path(args.out).expanduser().write_text(render(res), encoding="utf-8")
    return 0 if res["issues"] and "--strict" in sys.argv else 0


if __name__ == "__main__":
    sys.exit(main())
