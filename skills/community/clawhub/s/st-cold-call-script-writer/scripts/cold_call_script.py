#!/usr/bin/env python3
"""cold-call-script-writer-writer — скрипт холодного звонка по сегменту.

Использование:
    python3 cold_call_script.py --segment b2b --out script.md
    python3 cold_call_script.py --segment b2c --json
    python3 cold_call_script.py --demo
    python3 cold_call_script.py --self-test

Сегменты: b2b (компании), b2c (частные лица), investor (инвесторы).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SEGMENTS = {
    "b2b": {
        "title": "Звонок компании",
        "greeting": "Добрый день, {company}! Меня зовут {name}, компания S.T. — "
                     "помогаем с продажей квартир в новостройках.",
        "need_questions": [
            "Сколько объектов сейчас в продаже?",
            "Кто отвечает за рекламу и показы?",
            "Есть ли задержка с просмотрами?",
        ],
        "offer": "Мы берём на себя объявление, фотосъёмку и показы, вы — принимаете "
                 "решение по цене.",
        "objections": {
            "дорого": "Давайте посчитаем на цифрах: сколько сейчас стоит один показ "
                      "и сколько из них доходит до сделки.",
            "не интересно": "Достаточно двух минут: покажу, как выглядит объект "
                            "в объявлении, и вы скажете, нужно ли это вам.",
            "у нас есть агентство": "Мы не заменяем агентство, а закрываем часть задач, "
                                   "которые у него не решаются.",
        },
        "close": "Давайте я пришлю короткий расчёт на два объекта, а вы посмотрите "
                 "до конца недели.",
    },
    "b2c": {
        "title": "Звонок собственнику",
        "greeting": "Здравствуйте! Это {name}, брокер по новостройкам S.T. "
                     "Звоню по вашей квартире.",
        "need_questions": [
            "Какая цена сейчас устроит?",
            "В какой срок хотите продать?",
            "Нужна ли рассрочка или ипотека?",
        ],
        "offer": "Мы снимаем объявление, делаем фото, показываем и отвечаем на звонки — "
                 "вы только подписываете договор.",
        "objections": {
            "дорого": "Комиссия зависит от результата, а не от цены квартиры: "
                      "обсуждаем процент после продажи.",
            "не интересно": "Это не занимает вашего времени: приедем на показ, "
                            "всё сделаем сами.",
            "я не хочу торговаться": "Тогда зафиксируем цену в объявлении и будем "
                                     "работать только с теми, кто готов на неё.",
        },
        "close": "Давайте сделаем фото в ближайшие два дня, чтобы объявление "
                 "уже стояло на сайте.",
    },
    "investor": {
        "title": "Звонок инвестору",
        "greeting": "Добрый день, {name}! Компания S.T. подбирает объекты "
                     "в новостройках под инвестицию.",
        "need_questions": [
            "Какой горизонт по доходности?",
            "Нужен ли готовый бизнес или только объект?",
            "Как быстро планируете зайти в сделку?",
        ],
        "offer": "Даём три объекта с расчётом доходности и отдельно — "
                 "варианты с более ранней сдачей.",
        "objections": {
            "дорого": "Считаем на чистой доходности после всех расходов, "
                      "без скрытых доплат.",
            "не интересно": "Достаточно десяти минут: покажу расчёт по трём объектам.",
            "а если не сдадут": "По каждому объекту смотрим заполняемость "
                                "и динамику цен в районе.",
        },
        "close": "Соберу подборку из трёх объектов с расчётом и пришлю сегодня.",
    },
}

STAGES = [
    ("Приветствие", 20),
    ("Выявление потребности", 60),
    ("Предложение", 40),
    ("Работа с возражением", 45),
    ("Договорённость", 20),
]

FOLLOWUP = [
    ("Звонок через 2 дня", "Напомнить о договорённости и уточнить, что ответили."),
    ("Сообщение через 5 дней", "Прислать материалы, о которых договорились."),
    ("Звонок через 14 дней", "Предложить альтернативу или снять вопрос."),
]

DEMO_SEGMENT = "b2b"


def build_script(segment: str, name: str = "Стас") -> dict:
    if segment not in SEGMENTS:
        raise ValueError(f"неизвестный сегмент: {segment}")
    s = SEGMENTS[segment]
    greeting = s["greeting"].format(name=name, company="вашей компании")
    steps = []
    for i, (stage, sec) in enumerate(STAGES, 1):
        steps.append({"n": i, "stage": stage, "seconds": sec, "lines": []})
    steps[0]["lines"].append(greeting)
    steps[0]["lines"].append("Удобно сейчас говорить?")
    steps[1]["lines"].extend(s["need_questions"])
    steps[2]["lines"].append(s["offer"])
    steps[3]["lines"].append("Что вас смущает?")
    steps[4]["lines"].append(s["close"])
    return {
        "segment": segment,
        "title": s["title"],
        "steps": steps,
        "objections": [{"text": k, "answer": v} for k, v in s["objections"].items()],
        "followup": [{"when": w, "action": a} for w, a in FOLLOWUP],
        "total_seconds": sum(x[1] for x in STAGES),
        "checklist": [
            "представиться и назвать компанию",
            "спросить разрешение на разговор",
            "задать минимум три вопроса о потребности",
            "озвучить предложение одной фразой",
            "зафиксировать договорённость словами",
            "напомнить, когда перезвонить",
        ],
    }


def render_script(s: dict) -> str:
    out = [f"# {s['title']}", "", f"Сегмент: {s['segment']} · ориентировочная длительность: "
           f"{s['total_seconds']} с", "",
           "## Структура разговора", ""]
    for st in s["steps"]:
        out += [f"### {st['n']}. {st['stage']} (~{st['seconds']} с)", ""]
        for line in st["lines"]:
            out.append(f"- {line}")
        out.append("")
    out += ["## Возражения", "", "| Возражение | Ответ |", "|---|---|"]
    for o in s["objections"]:
        out.append(f"| {o['text']} | {o['answer']} |")
    out += ["", "## Follow-up", "", "| Когда | Действие |", "|---|---|"]
    for f in s["followup"]:
        out.append(f"| {f['when']} | {f['action']} |")
    out += ["", "## Чек-лист", ""]
    for c in s["checklist"]:
        out.append(f"- [ ] {c}")
    out.append("")
    return "\n".join(out)


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    s = build_script("b2b")
    chk("скрипт построен", len(s["steps"]) == 5)
    chk("шаги пронумерованы", s["steps"][0]["n"] == 1)
    chk("есть вопросы", len(s["steps"][1]["lines"]) >= 3)
    chk("есть возражения", len(s["objections"]) >= 3)
    chk("есть follow-up", len(s["followup"]) == 3)
    chk("есть чек-лист", len(s["checklist"]) >= 5)
    chk("длительность посчитана", s["total_seconds"] == sum(x["seconds"] for x in s["steps"]))
    chk("markdown строится", "Структура разговора" in render_script(s))
    chk("b2c отличается", build_script("b2c")["steps"][0]["lines"][0] != s["steps"][0]["lines"][0])
    chk("сегмент investor работает", len(build_script("investor")["objections"]) >= 3)
    try:
        build_script("unknown")
        ok = False
    except ValueError:
        ok = True
    chk("неизвестный сегмент — ошибка", ok)
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="cold-call-script-writer-writer — скрипт холодного звонка")
    ap.add_argument("--segment", choices=sorted(SEGMENTS), default="b2b")
    ap.add_argument("--name", default="Стас", help="имя менеджера")
    ap.add_argument("--out", help="файл для скрипта")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    segment = args.segment or DEMO_SEGMENT
    try:
        s = build_script(segment, args.name)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(s, ensure_ascii=False, indent=2))
    else:
        print(render_script(s))
    if args.out:
        Path(args.out).expanduser().write_text(render_script(s), encoding="utf-8")
    return 0


if __name__ == "__main__":
    import os
    sys.exit(main())
