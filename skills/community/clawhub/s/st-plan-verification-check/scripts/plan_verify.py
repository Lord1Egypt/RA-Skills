#!/usr/bin/env python3
"""Plan Verify — бриф → требования → план задач → критерии проверки → отчёт о расхождениях.

Собственный оффлайн-вариант методики «планирование с проверкой» (Spec Kit, MIT).
Чужой код не копировался: разбор текста, генерация критериев и отчёт написаны с нуля.

Использование:
    python3 plan_verify.py --spec brief.md [--out .st/] [--json] [--demo]
"""
from __future__ import annotations
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))

import argparse
import json
import re
from pathlib import Path

REQ_RE = re.compile(r"^\s*(?:[-*•]\s*|\d+[.)]\s*)?(?P<text>.+)$")
KEYWORDS = {
    "функция": "Функция",
    "кнопка": "UI",
    "страница": "UI",
    "экран": "UI",
    "оплата": "Интеграция",
    "платёж": "Интеграция",
    "оплат": "Интеграция",
    "api": "Интеграция",
    "авторизац": "Данные",
    "логин": "Данные",
    "пароль": "Данные",
    "база": "Данные",
    "данные": "Данные",
    "хран": "Данные",
    "скорост": "Производительность",
    "загруз": "Производительность",
    "время отклик": "Производительность",
    "тест": "Качество",
    "проверк": "Качество",
    "лог": "Наблюдаемость",
    "ошибк": "Наблюдаемость",
    "уведом": "Наблюдаемость",
    "документ": "Документация",
    "инструкц": "Документация",
}
PRIORITY = {
    "безопасн": "high", "оплата": "high", "платёж": "high", "авторизац": "high",
    "пароль": "high", "данные": "high", "потеря": "high",
    "лог": "medium", "тест": "medium", "проверк": "medium", "документ": "low",
}


def detect_kind(text: str) -> str:
    low = text.lower()
    for k, v in KEYWORDS.items():
        if k in low:
            return v
    return "Функция"


def detect_priority(text: str) -> str:
    low = text.lower()
    for k, v in PRIORITY.items():
        if k in low:
            return v
    return "medium"


def parse_spec(text: str) -> list[dict]:
    reqs = []
    for raw in text.split("\n"):
        line = raw.strip()
        if not line or line.startswith("#") and not line.startswith("# "):
            if not line.startswith("Треб"):
                continue
        if line.startswith("#") and not re.match(r"^#\s*\d", line):
            continue
        m = REQ_RE.match(line)
        if not m:
            continue
        body = m.group("text").strip()
        body = re.sub(r"^(Требование|Ожидание|НЕОБХОДИМО)\s*\d*\s*[:.\-—]\s*", "", body, flags=re.I)
        if len(body) < 8:
            continue
        reqs.append({
            "id": f"R{len(reqs) + 1}",
            "text": body,
            "kind": detect_kind(body),
            "priority": detect_priority(body),
        })
    return reqs


def criteria_for(req: dict) -> list[str]:
    kind = req["kind"]
    base = {
        "UI": ["Есть видимый экран/элемент, он открывается по описанию",
               "Пустое состояние и состояние ошибки не ломают экран"],
        "Интеграция": ["Запрос уходит в нужный сервис, ответ обрабатывается",
                       "Ошибка внешнего сервиса не роняет сценарий"],
        "Данные": ["Данные сохраняются и читаются обратно без потерь",
                   "Доступ к данным закрыт для чужих пользователей"],
        "Производительность": ["Операция укладывается в заявленный бюджет времени",
                               "Замер повторяем и результат стабилен"],
        "Наблюдаемость": ["Ошибка попадает в лог с понятным контекстом",
                          "Есть сигнал, по которому видно, что сценарий сломался"],
        "Качество": ["Есть проверка, которая падает на неверном результате",
                     "Проверка запускается одной командой"],
        "Документация": ["Инструкция описывает точный порядок действий",
                         "Пример совпадает с реальным поведением"],
        "Функция": ["Сценарий выполняется целиком с начала до конца",
                    "Повторный запуск не ломает состояние"],
    }[kind]
    return base


def build_plan(reqs: list[dict]) -> dict:
    tasks = []
    for r in reqs:
        tasks.append({
            "id": f"T-{r['id']}",
            "requirement": r["id"],
            "title": r["text"][:80],
            "kind": r["kind"],
            "priority": r["priority"],
            "acceptance": criteria_for(r),
        })
    by_kind: dict[str, int] = {}
    for t in tasks:
        by_kind[t["kind"]] = by_kind.get(t["kind"], 0) + 1
    return {
        "tasks": tasks,
        "task_count": len(tasks),
        "by_kind": dict(sorted(by_kind.items(), key=lambda kv: -kv[1])),
        "priorities": {
            p: sum(1 for t in tasks if t["priority"] == p) for p in ("high", "medium", "low")
        },
    }


def gaps(reqs: list[dict], plan: dict) -> list[str]:
    out = []
    for r in reqs:
        if not criteria_for(r):
            out.append(f"{r['id']}: нет критериев проверки")
    if not reqs:
        out.append("Требования не найдены: бриф пуст или формат не распознан.")
    crit = sum(len(t["acceptance"]) for t in plan["tasks"])
    if reqs and crit < len(reqs) * 2:
        out.append("Критериев меньше двух на требование — проверка будет поверхностной.")
    return out


def to_markdown(reqs: list[dict], plan: dict, gap_list: list[str]) -> str:
    L = ["# План с проверкой", "", "## Требования", ""]
    for r in reqs:
        L.append(f"- **{r['id']}** ({r['kind']}, {r['priority']}): {r['text']}")
    L.append("")
    L.append(f"## Задачи ({plan['task_count']})")
    L.append("")
    for t in plan["tasks"]:
        L.append(f"### {t['id']} — {t['title']}")
        L.append(f"Тип: {t['kind']}, приоритет: {t['priority']}, требование: {t['requirement']}")
        L.append("Критерии приёмки:")
        for c in t["acceptance"]:
            L.append(f"- [ ] {c}")
        L.append("")
    L.append("## Расхождения")
    L.append("")
    if gap_list:
        for g in gap_list:
            L.append(f"- {g}")
    else:
        L.append("Расхождений не найдено: на каждое требование есть проверяемые критерии.")
    L.append("")
    return "\n".join(L)


DEMO_SPEC = """# Задача: лид-форма на лендинге

Требование 1: пользователь оставляет имя и телефон в форме.
Требование 2: после отправки показывается подтверждение и номер заявки.
Требование 3: заявки сохраняются в базе и не теряются при перезапуске.
НЕОБХОДИМО: ошибка оплаты не должна ронять страницу.
"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="plan-verification-check",
        description="Разбор брифа: требования → план задач → критерии проверки → отчёт о расхождениях.",
    )
    ap.add_argument("--spec", help="файл с брифом/требованиями")
    ap.add_argument("--out", help="каталог для артефактов (по умолчанию .st/)")
    ap.add_argument("--json", action="store_true", help="вывести JSON")
    ap.add_argument("--demo", action="store_true", help="офлайн-пример на встроенном брифе")
    args = ap.parse_args(argv)

    if args.demo:
        text = DEMO_SPEC
    elif args.spec:
        p = Path(args.spec)
        if not p.is_file():
            print(f"Файл не найден: {args.spec}")
            return 2
        text = p.read_text(encoding="utf-8")
    else:
        ap.error("нужен --spec или --demo")
        return 2

    reqs = parse_spec(text)
    plan = build_plan(reqs)
    gap_list = gaps(reqs, plan)
    result = {"requirements": reqs, "plan": plan, "gaps": gap_list}

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        md = to_markdown(reqs, plan, gap_list)
        print(md)
        if args.out:
            d = Path(args.out)
            d.mkdir(parents=True, exist_ok=True)
            (d / "plan.md").write_text(md, encoding="utf-8")
            (d / "plan.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"Артефакты записаны: {d}/plan.md, {d}/plan.json")

    if not reqs:
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
