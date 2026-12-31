#!/usr/bin/env python3
"""lead-scoring-rubric — оценка и приоритизация лидов по входящим данным.

Использование:
    python3 lead_score.py --leads leads.json
    python3 lead_score.py --leads leads.json --threshold 60 --out score.md
    python3 lead_score.py --leads leads.json --json
    python3 lead_score.py --demo

Что делает:
  1) Читает лидов (JSON-список или объект с ключом leads) с полями: name,
     phone, message, budget, source, object, created.
  2) Считает балл по прозрачным правилам: бюджет, интерес к объекту, полнота
     заявки, скорость ответа по времени обращения, источник.
  3) Присваивает уровень: горячий (>=70), тёплый (40–69), холодный (<40).
  4) Ранжирует лидов и печатает таблицу с разбором баллов.
  5) При --out пишет Markdown-разбор, при --json — JSON.
  Код выхода: 0 — успех, 2 — есть горячие лиды (нужна обработка), 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

RULES = [
    ("budget", "Бюджет в заявке", 25),
    ("object_interest", "Конкретный интерес к объекту", 20),
    ("contact", "Телефон или мессенджер", 15),
    ("completeness", "Заполнено сообщение", 15),
    ("speed", "Свежая заявка (до 24 ч)", 15),
    ("source", "Ценный источник", 10),
]

HOT, WARM = 70, 40


def load_leads(path: str) -> list[dict]:
    p = Path(path).expanduser()
    if not p.is_file():
        raise FileNotFoundError(f"Файл не найден: {p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Файл не является JSON: {exc}") from exc
    if isinstance(data, dict):
        data = data.get("leads") or data.get("items") or []
    if not isinstance(data, list):
        raise ValueError("Ожидался список лидов")
    return [d for d in data if isinstance(d, dict)]


def has_budget(lead: dict) -> bool:
    b = lead.get("budget")
    if b not in (None, "", 0):
        return True
    msg = str(lead.get("message") or "")
    if re.search(r"бюджет\s*[:=]?\s*[\d\s\u00a0]+", msg, re.I):
        return True
    m = re.search(r"\d[\d\s\u00a0]{5,}", msg)
    return bool(m)


def object_interest(lead: dict) -> bool:
    obj = str(lead.get("object") or "")
    msg = str(lead.get("message") or "").lower()
    if obj.strip():
        return True
    keys = ["квартир", "студи", "комнат", "м2", "этаж", "жк", "дом"]
    return any(k in msg for k in keys)


def has_contact(lead: dict) -> bool:
    phone = str(lead.get("phone") or "").strip()
    if len(phone.replace(" ", "").replace("-", "")) >= 10:
        return True
    return bool(str(lead.get("telegram") or lead.get("whatsapp") or "").strip())


def completeness(lead: dict) -> bool:
    return len(str(lead.get("message") or "").strip()) >= 30


def parse_dt(value) -> datetime | None:
    if not value:
        return None
    s = str(value).replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def fresh(lead: dict, now: datetime) -> bool:
    dt = parse_dt(lead.get("created"))
    if dt is None:
        return False
    delta = (now - dt).total_seconds() / 3600
    return 0 <= delta <= 24


def good_source(lead: dict) -> bool:
    src = str(lead.get("source") or "").strip().lower()
    return src in {"instagram", "telegram", "whatsapp", "avito", "лендинг", "referral"}


def score_lead(lead: dict, now: datetime) -> dict:
    checks = {
        "budget": has_budget(lead),
        "object_interest": object_interest(lead),
        "contact": has_contact(lead),
        "completeness": completeness(lead),
        "speed": fresh(lead, now),
        "source": good_source(lead),
    }
    reasons: list[str] = []
    total = 0
    for key, label, weight in RULES:
        if checks[key]:
            total += weight
            reasons.append(f"+{weight} {label}")
    level = "горячий" if total >= HOT else ("тёплый" if total >= WARM else "холодный")
    return {
        "name": str(lead.get("name") or "Без имени"),
        "phone": str(lead.get("phone") or lead.get("telegram") or ""),
        "object": str(lead.get("object") or ""),
        "source": str(lead.get("source") or ""),
        "score": total,
        "level": level,
        "max_score": sum(w for _, _, w in RULES),
        "reasons": reasons,
        "checks": checks,
    }


def rank(leads: list[dict], now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    scored = [score_lead(l, now) for l in leads]
    scored.sort(key=lambda s: (-s["score"], s["name"]))
    return {
        "leads": scored,
        "total": len(scored),
        "hot": sum(1 for s in scored if s["level"] == "горячий"),
        "warm": sum(1 for s in scored if s["level"] == "тёплый"),
        "cold": sum(1 for s in scored if s["level"] == "холодный"),
        "avg_score": round(sum(s["score"] for s in scored) / len(scored), 1) if scored else 0,
    }


def render(res: dict) -> str:
    out = ["# Приоритизация лидов", ""]
    out.append(f"Лидов: {res['total']}. Горячих: {res['hot']}, тёплых: {res['warm']}, "
               f"холодных: {res['cold']}. Средний балл: {res['avg_score']}.")
    out.append("")
    out.append("| # | Лид | Объект | Источник | Балл | Уровень | Почему |")
    out.append("|---|---|---|---|---|---|---|")
    for i, s in enumerate(res["leads"], 1):
        out.append(f"| {i} | {s['name']} | {s['object'] or '—'} | {s['source'] or '—'} | "
                   f"{s['score']} | {s['level']} | {'; '.join(s['reasons'])} |")
    out.append("")
    out.append("Правила начисления:")
    for key, label, weight in RULES:
        out.append(f"- {label}: +{weight}")
    out.append("")
    return "\n".join(out)


def _self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    now = datetime(2026, 2, 1, 12, 0, tzinfo=timezone.utc)
    leads = [
        {"name": "Анна", "phone": "+7 999 123 45 67", "message":
         "Хочу посмотреть квартиру 46,9 м2 в ЖК, бюджет 9 млн", "source": "telegram",
         "object": "ЖК Крокус 46,9 м2", "created": "2026-02-01T09:00:00+00:00"},
        {"name": "Борис", "phone": "89991234567", "message": "Интересует студия",
         "source": "instagram", "created": "2026-02-01T10:00:00+00:00"},
        {"name": "Вика", "message": "просто смотрю", "created": "2026-01-20T10:00:00+00:00"},
    ]
    res = rank(leads, now)
    check("лидов три", res["total"] == 3)
    check("горячий лид найден", res["hot"] == 1)
    check("средний балл посчитан", res["avg_score"] > 0)
    check("порядок по убыванию балла",
          all(res["leads"][i]["score"] >= res["leads"][i + 1]["score"]
              for i in range(len(res["leads"]) - 1)))
    top = res["leads"][0]
    check("топ — Анна", top["name"] == "Анна")
    check("бюджет засчитан", top["checks"]["budget"])
    check("интерес к объекту засчитан", top["checks"]["object_interest"])
    check("контакт засчитан", top["checks"]["contact"])
    check("свежесть засчитана", top["checks"]["speed"])
    check("источник засчитан", top["checks"]["source"])
    check("максимум 100", top["max_score"] == 100)

    check("бюджет в тексте найден", has_budget({"message": "бюджет 8500000"}))
    check("бюджет не найден", not has_budget({"message": "просто вопрос"}))
    check("интерес по ключу слова", object_interest({"message": "нужна квартира"}))
    check("телефон засчитан", has_contact({"phone": "+7 999 123 45 67"}))
    check("телефон короткий не засчитан", not has_contact({"phone": "123"}))
    check("сообщение длинное", completeness({"message": "а" * 30}))
    check("сообщение короткое", not completeness({"message": "а"}))
    check("старый лид не свежий", not fresh({"created": "2026-01-01T00:00:00+00:00"}, now))
    check("источник ценный", good_source({"source": "telegram"}))
    check("источник случайный", not good_source({"source": "случайно"}))

    check("рендер работает", "Приоритизация лидов" in render(res))
    check("json сериализуется", isinstance(json.dumps(res, ensure_ascii=False), str))
    check("пустой список не падает", rank([], now)["total"] == 0)

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="lead-scoring-rubric — оценка и приоритизация лидов")
    ap.add_argument("--leads", help="JSON-файл с лидами")
    ap.add_argument("--threshold", type=int, default=HOT, help="порог горячего лида")
    ap.add_argument("--out", help="файл для Markdown-разбора")
    ap.add_argument("--json", action="store_true", help="вывести JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        now = datetime(2026, 2, 1, 12, 0, tzinfo=timezone.utc)
        leads = [
            {"name": "Анна", "phone": "+7 999 123 45 67", "message":
             "Хочу посмотреть квартиру 46,9 м2 в ЖК, бюджет 9 млн", "source": "telegram",
             "object": "ЖК Крокус 46,9 м2", "created": "2026-02-01T09:00:00+00:00"},
            {"name": "Борис", "phone": "89991234567", "message": "Интересует студия",
             "source": "instagram", "created": "2026-02-01T10:00:00+00:00"},
            {"name": "Вика", "message": "просто смотрю", "created": "2026-01-20T10:00:00+00:00"},
        ]
    else:
        if not args.leads:
            ap.print_help()
            return 1
        try:
            leads = load_leads(args.leads)
        except (FileNotFoundError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1

    res = rank(leads)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render(res))
    if args.out:
        op = Path(args.out).expanduser()
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(render(res), encoding="utf-8")
        print(f"Разбор записан: {op}")

    if args.demo:
        return 0
    return 2 if res["hot"] >= args.threshold and res["hot"] > 0 else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
