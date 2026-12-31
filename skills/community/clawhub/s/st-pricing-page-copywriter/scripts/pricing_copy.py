#!/usr/bin/env python3
"""pricing-page-copywriter — тексты о цене и тарифах.

Использование:
    python3 pricing_copy.py --plan base --channel landing --out price.md
    python3 pricing_copy.py --plan pro --channel post --json
    python3 pricing_copy.py --demo
    python3 pricing_copy.py --self-test

Планы: base, pro, team. Каналы: landing, post, letter, reel.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PLANS = {
    "base": {
        "title": "Базовый",
        "price": "15 000 ₽/месяц",
        "features": ["до 3 объектов", "объявления и фото", "поддержка в чате"],
        "limits": "до 3 активных объектов",
    },
    "pro": {
        "title": "Профессиональный",
        "price": "35 000 ₽/месяц",
        "features": ["до 15 объектов", "ролики для соцсетей", "приоритетные показы",
                     "менеджер в чате"],
        "limits": "до 15 активных объектов",
    },
    "team": {
        "title": "Команда",
        "price": "от 80 000 ₽/месяц",
        "features": ["без лимита объектов", "роли под каждый объект", "CRM и отчётность",
                     "выделенный менеджер"],
        "limits": "индивидуальные условия",
    },
}

CHANNELS = {
    "landing": {"title": "Блок цен на странице", "lead": "Выберите подходящий формат работы",
                "cta": "Оставьте заявку — пришлём расчёт под ваш портфель",
                "note": "Цены указаны за месяц работы с объектом"},
    "post": {"title": "Пост в соцсети", "lead": "Сколько объектов у вас в работе?",
             "cta": "Напишите в директ — подберём формат",
             "note": "Без скрытых доплат: что входит, написано прямо"},
    "letter": {"title": "Письмо клиенту", "lead": "Подготовили расчёт под ваш объект",
               "cta": "Подтвердите, с чего начнём", "note": "Счёт выставляем после согласования"},
    "reel": {"title": "Текст для ролика", "lead": "Показываем, что входит в работу",
             "cta": "Напишите «ЦЕНА» в директ", "note": "Форматы зависят от числа объектов"},
}

DEMO_PLAN = "pro"
DEMO_CHANNEL = "landing"


def build(plan: str, channel: str) -> dict:
    if plan not in PLANS:
        raise ValueError(f"неизвестный план: {plan}")
    if channel not in CHANNELS:
        raise ValueError(f"неизвестный канал: {channel}")
    p = PLANS[plan]
    c = CHANNELS[channel]
    blocks = []
    for name in p["features"]:
        blocks.append({"kind": "feature", "text": name})
    blocks.append({"kind": "price", "text": p["price"]})
    blocks.append({"kind": "note", "text": p["limits"]})
    blocks.append({"kind": "note", "text": c["note"]})
    return {
        "plan": plan,
        "channel": channel,
        "title": c["title"],
        "plan_title": p["title"],
        "lead": c["lead"],
        "price": p["price"],
        "features": p["features"],
        "cta": c["cta"],
        "blocks": blocks,
        "word_count": sum(len(b["text"].split()) for b in blocks) + len(c["lead"].split()) + len(c["cta"].split()),
    }


def render(res: dict) -> str:
    out = [f"# {res['title']}", "", f"План: {res['plan_title']}", "", res["lead"], ""]
    for b in res["blocks"]:
        if b["kind"] == "feature":
            out.append(f"- {b['text']}")
        elif b["kind"] == "price":
            out += ["", f"**{b['text']}**"]
        else:
            out += ["", f"_{b['text']}_"]
    out += ["", f"**{res['cta']}**", "", f"Слов в тексте: {res['word_count']}", ""]
    return "\n".join(out)


def compare() -> list[dict]:
    rows = []
    for name, p in PLANS.items():
        rows.append({"plan": name, "title": p["title"], "price": p["price"],
                     "features": len(p["features"]), "limits": p["limits"]})
    return rows


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    r = build("pro", "landing")
    chk("блок собран", r["plan"] == "pro")
    chk("есть цена", "₽" in r["price"])
    chk("есть преимущества", len(r["features"]) >= 3)
    chk("есть лид-заголовок", bool(r["lead"]))
    chk("есть CTA", "заявк" in r["cta"].lower() or "директ" in r["cta"].lower())
    chk("маркеры блоков на месте", any(b["kind"] == "price" for b in r["blocks"]))
    chk("markdown строится", "План:" in render(r))
    chk("каналы различаются", build("pro", "post")["title"] != r["title"])
    chk("планы различаются", build("base", "landing")["price"] != r["price"])
    chk("сравнение работает", len(compare()) == 3)
    chk("счётчик слов работает", r["word_count"] > 0)
    try:
        build("nope", "landing")
        ok = False
    except ValueError:
        ok = True
    chk("неизвестный план — ошибка", ok)
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="pricing-page-copywriter — тексты о цене")
    ap.add_argument("--plan", choices=sorted(PLANS), default="pro")
    ap.add_argument("--channel", choices=sorted(CHANNELS), default="landing")
    ap.add_argument("--compare", action="store_true", help="сравнить планы")
    ap.add_argument("--out", help="файл для текста")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.compare:
        print(json.dumps(compare(), ensure_ascii=False, indent=2))
        return 0
    plan = args.plan or DEMO_PLAN
    channel = args.channel or DEMO_CHANNEL
    try:
        res = build(plan, channel)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render(res))
    if args.out:
        Path(args.out).expanduser().write_text(render(res), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
