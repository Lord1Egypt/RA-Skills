#!/usr/bin/env python3
"""dev-workflow-planner — «паспорт задачи» для системной разработки.

Что делает: берёт текст постановки (или файл спецификации) и выдаёт
детерминированный разбор:
  * уточняющие вопросы по незаполненным обязательным разделам;
  * шаги с проверяемым результатом;
  * чек-лист «тест сначала»;
  * граничные случаи;
  * критерии готовности (definition of done);
  * чек-лист ревью перед сдачей.

Использование:
    python3 dev_flow.py --spec task.md
    python3 dev_flow.py --text "..." --format json
    python3 dev_flow.py --checklist test-first
    python3 dev_flow.py --spec task.md --out report.md
    python3 dev_flow.py --demo
    python3 dev_flow.py --self-test

Работает офлайн, только стандартная библиотека Python 3.12.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# --- разделы спецификации -------------------------------------------------

# Ключ -> (человеческое имя, простой вопрос, обязателен ли)
# Вопросы короткие: их читают люди, которые только начинают разбираться.
SECTION_DEFS: list[tuple[str, str, str, bool]] = [
    ("goal", "Цель", "Что нужно сделать и что считается результатом?", True),
    ("requirements", "Требования", "Что именно должно работать? Перечислите пунктами.", True),
    ("constraints", "Ограничения",
     "Что ограничивает: сроки, стек, доступы, бюджет?", True),
    ("acceptance", "Критерии приёмки",
     "Как вы поймёте, что задача сделана?", True),
    ("out_of_scope", "Вне объёма", "Что точно НЕ делаем в этой задаче?", False),
    ("risks", "Риски", "Что может пойти не так и что с этим делать?", False),
    ("interfaces", "Интерфейсы и данные",
     "Какие внешние системы, API и форматы данных задействованы?", False),
]

# Максимум уточняющих вопросов: новичку нужен короткий список, а не анкета.
MAX_QUESTIONS = 5

# Зачем нужен каждый раздел — простыми словами, для шага «уточнить».
SECTION_WHY: dict[str, str] = {
    "goal": "без цели непонятно, когда остановиться",
    "requirements": "требования превращаются в шаги",
    "constraints": "чтобы не обещать того, что сделать нельзя",
    "acceptance": "чтобы сдать задачу и не спорить о готовности",
    "out_of_scope": "чтобы не расползалась работа",
    "risks": "чтобы знать, где остановиться, если пошло не так",
    "interfaces": "чтобы понимать, откуда берутся данные и куда уходят",
}

# синонимы заголовков -> ключ раздела
SECTION_ALIASES: dict[str, str] = {
    "цель": "goal",
    "цели": "goal",
    "задача": "goal",
    "goal": "goal",
    "purpose": "goal",
    "требования": "requirements",
    "requirements": "requirements",
    "функциональные требования": "requirements",
    "пользовательские требования": "requirements",
    "ограничения": "constraints",
    "constraints": "constraints",
    "нефункциональные требования": "constraints",
    "критерии приёмки": "acceptance",
    "критерии приемки": "acceptance",
    "критерии готовности": "acceptance",
    "acceptance criteria": "acceptance",
    "definition of done": "acceptance",
    "вне объёма": "out_of_scope",
    "вне объема": "out_of_scope",
    "не входит в объём": "out_of_scope",
    "out of scope": "out_of_scope",
    "риски": "risks",
    "risks": "risks",
    "интерфейсы и данные": "interfaces",
    "интерфейсы": "interfaces",
    "api": "interfaces",
    "интеграции": "interfaces",
    "данные": "interfaces",
    "data": "interfaces",
}

# --- классификация требований ---------------------------------------------

NUM_RE = re.compile(r"\d+")
BRANCH_RE = re.compile(r"\bесли\b|\bкогда\b|\bпри\b|\bif\b|\bwhen\b", re.I)
NEG_RE = re.compile(r"\bне должен\b|\bне должна\b|\bнельзя\b|\bзапрещ", re.I)
ERROR_RE = re.compile(r"\bошибк|\bотказ|\bисключен|\bfail|\berror\b", re.I)
BOUND_RE = re.compile(r"\bне более\b|\bне меньше\b|\bне менее\b|\bмаксимум\b|\bминимум\b|"
                       r"\bдо \d|\bот \d|\bmax\b|\bmin\b|"
                       r"\bup to\b|\bat most\b|\bno more than\b|\bmaximum\b|"
                       r"\bminimum\b|\bat least\b|\bnot less than\b", re.I)
# «нижняя» граница — когда ограничение снизу, берём меньшее число
LOWER_BOUND_RE = re.compile(r"\bне меньше\b|\bне менее\b|\bминимум\b|\bmin\b|"
                            r"\bminimum\b|\bat least\b|\bnot less than\b", re.I)
TIME_RE = re.compile(r"\bсрок\b|\bдедлайн\b|\bв течение\b|\bне позднее\b|"
                     r"\bdeadline\b", re.I)

# --- готовые чек-листы ----------------------------------------------------

TEST_FIRST_ITEMS = [
    "для каждого шага сначала написана проверка, и до кода она падает",
    "падение проверки означает «пока не работает», а не «сломалось окружение»",
    "после кода проверка сразу становится зелёной",
    "если вернуть старый код, проверка снова падает (значит, она ловит ошибку)",
    "нет проверок, написанных после кода: сначала красная, потом зелёная",
    "на каждое требование есть хотя бы одна проверка",
    "проверка не зависит от порядка запуска и от внешних сервисов",
    "проверены отказные случаи, а не только удачный сценарий",
    "один и тот же результат не проверяется дважды",
]

REVIEW_ITEMS = [
    "каждый шаг закрыт результатом, который можно проверить, а не описанием",
    "нет шагов «на будущее»: каждый шаг нужен для этой задачи",
    "нет повторяющегося кода: общее вынесено в одно место",
    "изменения не выходят за рамки задачи",
    "граничные случаи закрыты проверками, а не только описаны",
    "ошибки понятны: известный код или текст, состояние не меняется наполовину",
    "имена и структура кода читаются без комментария автора",
    "все уточняющие вопросы закрыты до сдачи",
    "итог соответствует критериям готовности из паспорта задачи",
]

DONE_STATIC_ITEMS = [
    "все шаги паспорта выполнены и закрыты результатом",
    "проверки проходят на чистом окружении",
    "критерии приёмки из спецификации выполнены",
    "не осталось открытых вопросов к заказчику",
    "изменения зафиксированы в описании задачи",
]

# Подсказка для тех, кто уже опытный: большой задаче полный разбор не нужен.
EXPERIENCED_NOTE = ("Если вы уже опытный и задача большая: полный разбор не обязателен — "
                    "достаточно пройти чек-лист ревью перед сдачей.")


# --- разбор входа ---------------------------------------------------------

HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s*(.+?)\s*$")
COLON_HEADING_RE = re.compile(r"^\s*([А-ЯЁA-Z][^:]{2,40}?)\s*:\s*(.*)$")
BULLET_RE = re.compile(r"^\s*(?:[-*+•]|\d+[.)])\s+(.*)$")
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")


def normalize_heading(text: str) -> str:
    """Привести заголовок к ключу: без решёток, звёздочек, точек в конце."""
    t = text.strip().strip("*_# ").strip()
    t = t.rstrip(":").strip().lower()
    t = re.sub(r"\s+", " ", t)
    return t


def section_key(text: str) -> str | None:
    """Определить ключ раздела по заголовку, иначе None."""
    t = normalize_heading(text)
    if t in SECTION_ALIASES:
        return SECTION_ALIASES[t]
    # мягкое совпадение: заголовок начинается с известного синонима
    for alias, key in sorted(SECTION_ALIASES.items(), key=lambda kv: -len(kv[0])):
        if t.startswith(alias):
            return key
    return None


def parse_sections(text: str) -> tuple[dict[str, list[str]], str]:
    """Разложить текст на разделы. Возвращает (разделы, заголовок верхнего уровня)."""
    sections: dict[str, list[str]] = {}
    current: str | None = None
    title = ""
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        h = HEADING_RE.match(line)
        if h:
            head = h.group(2)
            key = section_key(head)
            if key:
                current = key
                sections.setdefault(current, [])
                continue
            if len(h.group(1)) <= 2 and not title:
                title = head.strip()
            current = None
            continue
        ch = COLON_HEADING_RE.match(line)
        if ch and section_key(ch.group(1)):
            current = section_key(ch.group(1))
            sections.setdefault(current, [])
            rest = ch.group(2).strip()
            if rest:
                sections[current].append(rest)
            continue
        if current:
            sections[current].append(line)
    return sections, title


def clean_lines(lines: list[str]) -> list[str]:
    """Убрать пустые и служебные строки, привести к списку пунктов."""
    out = []
    for line in lines:
        s = line.strip()
        if not s or s.startswith(("<!--", "```", "|", "---", "===")):
            continue
        b = BULLET_RE.match(s)
        if b:
            s = b.group(1).strip()
        if s:
            out.append(s)
    return out


def requirements_of(sections: dict[str, list[str]]) -> list[str]:
    """Пункты раздела «Требования»: списки или предложения."""
    items = clean_lines(sections.get("requirements", []))
    out: list[str] = []
    for item in items:
        parts = [p.strip() for p in SENT_SPLIT.split(item) if p.strip()]
        if len(parts) > 1 and len(parts[0]) < 60:
            out.extend(parts)
        else:
            out.append(item)
    return out


def classify(requirement: str) -> str:
    """Тип требования: branch, negative, error, boundary, time, rule."""
    if NEG_RE.search(requirement):
        return "negative"
    if ERROR_RE.search(requirement):
        return "error"
    if BOUND_RE.search(requirement):
        return "boundary"
    if TIME_RE.search(requirement):
        return "time"
    if BRANCH_RE.search(requirement):
        return "branch"
    return "rule"


def numbers_in(text: str) -> list[int]:
    return sorted({int(n) for n in NUM_RE.findall(text)})


def bound_number(text: str, nums: list[int]) -> int:
    """Число, вокруг которого строится проверка границы.

    Если ограничение снизу («не меньше 10») — берём меньшее число,
    иначе («до 1000», «от 10 до 1000») — большее: в диапазоне проверяют
    верхнюю границу, а не начало.
    """
    if not nums:
        return 0
    if LOWER_BOUND_RE.search(text):
        return nums[0]
    return nums[-1]


# --- сборка паспорта задачи ------------------------------------------------

def build_questions(sections: dict[str, list[str]]) -> list[dict]:
    """Короткий список вопросов по незаполненным обязательным разделам.

    Ничего не додумываем: нет раздела — задаём вопрос.
    Вопросов не больше MAX_QUESTIONS, чтобы список оставался простым.
    """
    questions: list[dict] = []
    for key, human, question, required in SECTION_DEFS:
        if not required:
            continue
        filled = bool(clean_lines(sections.get(key, [])))
        why = SECTION_WHY.get(key, "")
        if not filled:
            questions.append({
                "section": human,
                "kind": "missing" if key not in sections else "empty",
                "question": question,
                "why": why,
            })
    return questions[:MAX_QUESTIONS]


def check_text(requirement: str) -> str:
    """Формулировка проверки под тип требования."""
    kind = classify(requirement)
    nums = numbers_in(requirement)
    if kind == "boundary" and nums:
        n = bound_number(requirement, nums)
        return f"проверить границу: {n - 1}, {n}, {n + 1}"
    if kind == "negative":
        return "проверить, что действие не выполняется и виден понятный отказ"
    if kind == "error":
        return "проверить, что ошибка известна и данные не меняются наполовину"
    if kind == "time":
        return "проверить, что до срока и после срока поведение разное"
    if kind == "branch":
        return "проверить обе ветки условия"
    return "проверить основной сценарий по требованию"


def build_steps(requirements: list[str]) -> list[dict]:
    """Шаги с проверяемым результатом."""
    steps = []
    for i, req in enumerate(requirements, 1):
        steps.append({
            "id": f"S{i}",
            "requirement": req,
            "type": classify(req),
            "result": "проверяемый результат: есть зелёная проверка, подтверждающая требование",
            "check": check_text(req),
            "order": "сначала пишем проверку (она падает), потом пишем код (она зеленеет)",
        })
    return steps


def build_edge_cases(requirements: list[str]) -> list[str]:
    """Граничные случаи: из требований плюс общие."""
    edges: list[str] = []
    for req in requirements:
        kind = classify(req)
        nums = numbers_in(req)
        if kind == "boundary" and nums:
            n = bound_number(req, nums)
            edges.append(f"граница {n}: значения {n - 1}, {n}, {n + 1} — «{req}»")
        elif kind == "negative":
            edges.append(f"отказ: «{req}»")
        elif kind == "error":
            edges.append(f"ошибка: «{req}»")
        elif kind == "branch":
            edges.append(f"ветви: «{req}»")
    edges.append("пустой ввод: на пустых данных программа не падает")
    edges.append("большой ввод: больше данных, чем в примере, обрабатывается так же")
    edges.append("повторный запуск: результат не удваивается и не дублируется")
    # порядок стабильный, дубликаты убраны
    seen = set()
    uniq = []
    for e in edges:
        if e not in seen:
            seen.add(e)
            uniq.append(e)
    return uniq


def build_done(sections: dict[str, list[str]], questions: list[dict], steps: list[dict]) -> list[str]:
    """Критерии готовности: статические плюс привязанные к разделам."""
    items = list(DONE_STATIC_ITEMS)
    for key, human, _q, required in SECTION_DEFS:
        if not required:
            continue
        if clean_lines(sections.get(key, [])):
            items.append(f"раздел «{human}» заполнен и учтён в шагах")
    if not questions:
        items.append("уточняющие вопросы закрыты: новых не появилось")
    if steps:
        items.append(f"выполнены все шаги паспорта ({len(steps)})")
    return items


def build_passport(text: str) -> dict:
    """Собрать «паспорт задачи» из текста постановки."""
    sections, title = parse_sections(text)
    requirements = requirements_of(sections)
    questions = build_questions(sections)
    steps = build_steps(requirements)
    return {
        "title": title or "задача без заголовка",
        "sections_found": [human for key, human, _q, _r in SECTION_DEFS
                           if clean_lines(sections.get(key, []))],
        "sections_missing": [human for key, human, _q, required in SECTION_DEFS
                             if required and not clean_lines(sections.get(key, []))],
        "questions": questions,
        "steps": steps,
        "edge_cases": build_edge_cases(requirements),
        "experienced_note": EXPERIENCED_NOTE,
        "checklists": {
            "test-first": list(TEST_FIRST_ITEMS),
            "review": list(REVIEW_ITEMS),
            "done": build_done(sections, questions, steps),
        },
        "counts": {
            "requirements": len(requirements),
            "steps": len(steps),
            "questions": len(questions),
            "edge_cases": len(build_edge_cases(requirements)),
        },
    }


CHECKLIST_ALIASES = {
    "test-first": "test-first",
    "test_first": "test-first",
    "testfirst": "test-first",
    "review": "review",
    "done": "done",
}


# --- вывод ----------------------------------------------------------------

def render_markdown(p: dict, only: str | None = None) -> str:
    lines: list[str] = []
    if only:
        title = {"test-first": "Чек-лист «тест сначала»",
                 "review": "Чек-лист ревью перед сдачей",
                 "done": "Критерии готовности"}[only]
        lines.append(f"# {title}")
        lines.append("")
        for item in p["checklists"][only]:
            lines.append(f"- [ ] {item}")
        return "\n".join(lines).rstrip()

    lines.append(f"# Паспорт задачи: {p['title']}")
    lines.append("")
    lines.append(f"Разделы заполнены: {', '.join(p['sections_found']) if p['sections_found'] else '—'}")
    lines.append(f"Разделы не заполнены: {', '.join(p['sections_missing']) if p['sections_missing'] else '—'}")
    lines.append("")
    lines.append("## Уточняющие вопросы")
    lines.append("")
    if p["questions"]:
        lines.append("Ответьте на эти вопросы — иначе шаги будут строиться на догадках.")
        lines.append("")
        for i, q in enumerate(p["questions"], 1):
            why = f" (зачем: {q['why']})" if q.get("why") else ""
            lines.append(f"{i}. [{q['section']}] {q['question']}{why}")
    else:
        lines.append("уточняющих вопросов нет — можно переходить к шагам")
    lines.append("")
    lines.append("## Шаги")
    lines.append("")
    if p["steps"]:
        for s in p["steps"]:
            lines.append(f"### {s['id']}. {s['requirement']}")
            lines.append(f"- тип: {s['type']}")
            lines.append(f"- {s['result']}")
            lines.append(f"- проверка: {s['check']}")
            lines.append(f"- порядок: {s['order']}")
            lines.append("")
    else:
        lines.append("шагов нет: требования не заданы")
        lines.append("")
    lines.append("## Чек-лист «тест сначала»")
    lines.append("")
    for item in p["checklists"]["test-first"]:
        lines.append(f"- [ ] {item}")
    lines.append("")
    lines.append("## Граничные случаи")
    lines.append("")
    for e in p["edge_cases"]:
        lines.append(f"- {e}")
    lines.append("")
    lines.append("## Критерии готовности")
    lines.append("")
    for item in p["checklists"]["done"]:
        lines.append(f"- [ ] {item}")
    lines.append("")
    lines.append("## Чек-лист ревью перед сдачей")
    lines.append("")
    for item in p["checklists"]["review"]:
        lines.append(f"- [ ] {item}")
    lines.append("")
    lines.append("## Если ты уже опытный")
    lines.append("")
    lines.append(EXPERIENCED_NOTE)
    return "\n".join(lines).rstrip()


def render_json(p: dict, only: str | None = None) -> str:
    if only:
        payload = {"checklist": only, "items": p["checklists"][only]}
    else:
        payload = p
    return json.dumps(payload, ensure_ascii=False, indent=2)


DEMO_TEXT = """# Загрузка списка лидов из CRM

## Цель
Менеджер загружает выгрузку лидов из CRM и получает на экране список заявок.

## Требования
- Загрузка файла CSV размером до 1000 строк.
- Если файл пуст, список пустых строк отклоняется.
- Система не должна записывать одного лида дважды.

## Вне объёма
- Ручное редактирование карточки лида.
"""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def chk(name: str, ok: bool) -> None:
        checks.append((name, bool(ok)))

    p = build_passport(DEMO_TEXT)
    chk("демо разобран", p["counts"]["requirements"] == 3)
    chk("заголовок взят", p["title"] == "Загрузка списка лидов из CRM")
    chk("раздел «Ограничения» распознан как незаполненный",
        "Ограничения" in p["sections_missing"])
    chk("по пустому разделу задан вопрос",
        any(q["section"] == "Ограничения" for q in p["questions"]))
    chk("вопрос задан, а не значение выдумано",
        bool(p["questions"])
        and all(q["question"].strip().endswith("?") for q in p["questions"])
        and all(q["question"] in {d[2] for d in SECTION_DEFS} for q in p["questions"]))
    chk("вопросов не больше пяти", len(build_passport("").get("questions", [])) <= 5)
    chk("у вопроса объяснено, зачем он",
        all(q.get("why") for q in p["questions"]))
    chk("есть подсказка для опытного",
        "Если вы уже опытный" in render_markdown(p))
    chk("шаги пронумерованы", p["steps"][0]["id"] == "S1")
    chk("у шага есть проверяемый результат",
        "проверяемый результат" in p["steps"][0]["result"])
    chk("у шага есть проверка", bool(p["steps"][0]["check"]))
    chk("у шага указан порядок «тест сначала»",
        "сначала" in p["steps"][0]["order"] and "потом" in p["steps"][0]["order"])
    chk("требования классифицированы",
        [s["type"] for s in p["steps"]] == ["boundary", "branch", "negative"])
    chk("граница посчитана", "999, 1000, 1001" in " ".join(p["edge_cases"]))
    chk("есть граничные случаи", len(p["edge_cases"]) >= 4)
    chk("чек-лист test-first не пуст", len(p["checklists"]["test-first"]) >= 5)
    chk("чек-лист review не пуст", len(p["checklists"]["review"]) >= 5)
    chk("критерии готовности не пусты", len(p["checklists"]["done"]) >= 5)
    chk("критерии готовности связаны с разделами",
        any("«Цель» заполнен" in i for i in p["checklists"]["done"]))
    chk("пустой вход не падает", build_passport("")["counts"]["steps"] == 0)
    chk("на пустом входе задан вопрос",
        len(build_passport("")["questions"]) >= 4)
    chk("markdown содержит заголовок паспорта",
        render_markdown(p).startswith("# Паспорт задачи:"))
    chk("markdown содержит все разделы",
        all(s in render_markdown(p) for s in
            ("## Уточняющие вопросы", "## Шаги", "## Граничные случаи",
             "## Критерии готовности", "## Чек-лист ревью перед сдачей")))
    chk("--checklist отдаёт один чек-лист",
        render_markdown(p, "review").count("- [ ]") == len(REVIEW_ITEMS))
    chk("json валиден", isinstance(json.loads(render_json(p)), dict))
    chk("json с чек-листом валиден",
        json.loads(render_json(p, "done"))["checklist"] == "done")
    chk("вывод детерминирован", render_markdown(p) == render_markdown(build_passport(DEMO_TEXT)))
    chk("заголовки разделов распознаются",
        section_key("Критерии приёмки") == "acceptance")
    chk("синоним распознаётся",
        section_key("Requirements") == "requirements")
    chk("чужая строка — не раздел", section_key("Приятного дня") is None)
    chk("цифры извлекаются", numbers_in("до 1000 строк") == [1000])
    chk("граница в диапазоне берётся по верхней границе",
        bound_number("от 10 до 1000", [10, 1000]) == 1000)
    chk("ограничение снизу берёт нижнюю границу",
        bound_number("не меньше 10 символов", [10]) == 10)
    chk("английская граница распознаётся",
        classify("Upload up to 500 rows") == "boundary")

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="dev-workflow-planner — паспорт задачи для системной разработки")
    ap.add_argument("--spec", help="файл с постановкой задачи или спецификацией")
    ap.add_argument("--text", help="текст постановки задачи")
    ap.add_argument("--format", choices=["md", "json"], default="md", help="формат вывода")
    ap.add_argument("--checklist", help="вывести один чек-лист: test-first, review, done")
    ap.add_argument("--out", help="записать отчёт в этот файл")
    ap.add_argument("--demo", action="store_true", help="оффлайн-пример на встроенной постановке")
    ap.add_argument("--self-test", action="store_true", help="самопроверка навыка")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    only = None
    if args.checklist:
        only = CHECKLIST_ALIASES.get(args.checklist.strip().lower())
        if not only:
            print(f"неизвестный чек-лист: {args.checklist} "
                  f"(доступны: test-first, review, done)", file=sys.stderr)
            return 3

    if args.demo:
        text = DEMO_TEXT
    elif args.spec:
        p = Path(args.spec).expanduser()
        if not p.exists() or not p.is_file():
            print(f"файл не найден: {p}", file=sys.stderr)
            return 1
        text = p.read_text(encoding="utf-8", errors="ignore")
    elif args.text:
        text = args.text
    elif only:
        # только чек-лист: постановка не нужна
        text = ""
    else:
        ap.print_help()
        return 1

    passport = build_passport(text)
    out = render_json(passport, only) if args.format == "json" else render_markdown(passport, only)

    if args.out:
        target = Path(args.out).expanduser()
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(out + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"не удалось записать файл: {exc}", file=sys.stderr)
            return 2
        print(f"отчёт записан: {target}")
    else:
        print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
