#!/usr/bin/env python3
"""citation-citation-fact-checkerer-lite — быстрая проверка текста на неподтверждённые утверждения.

Использование:
    python3 fact_check_lite.py --text draft.md
    python3 fact_check_lite.py --text draft.md --sources facts.txt --json
    python3 fact_check_lite.py --text draft.md --out report.md
    python3 fact_check_lite.py --demo

Что делает:
  1) Достаёт из текста проверяемые факты: числа с единицами (₽, м², %, лет,
     дней, месяцев, шт), проценты, цены в млн/тыс.
  2) Находит категоричные формулировки: «всегда», «никогда», «100 %»,
     «гарантированно», «лучший», «самый», «дешевле всех», «абсолютно».
  3) Находит числа без единицы измерения и ссылки, для которых в тексте
     нет указания на источник.
  4) Если передан --sources, сверяет каждое число с локальным файлом:
     «совпало» или «не найдено в источнике».
  5) Печатает отчёт, при --json — JSON, при --out — файл отчёта.
  Код выхода: 0 — критичных находок нет, 2 — есть, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

NUM_RE = re.compile(
    r"(?<![\w.,])(\d{1,3}(?:[ \u00a0]\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)"
    r"\s*(%|₽|руб\.?|рублей|р\.|млн|тыс\.?|м²|м2|кв\.?\s?м|лет|года?|месяцев|мес\.?|дней|дн\.?|шт\.?|чел\.|раз|недел[ьия])?",
    re.I,
)
PERCENT_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*%")
ABSOLUTE_WORDS = [
    "всегда", "никогда", "гарантированно", "гарантируем", "абсолютно",
    "лучший", "лучшая", "лучшее", "самый", "самая", "самое", "дешевле всех",
    "самый дешёвый", "самый дешёвый", "уникальный", "единственный", "№1",
    "100 процентов", "без риска", "невозможно",
]
SOURCE_HINT = re.compile(
    r"(источник|по данным|данные|статистика|исследование|отчёт|анализ|"
    r"источник:|source)", re.I,
)
URL_RE = re.compile(r"https?://[^\s<>\"')]+")

STOP = {"и", "в", "во", "не", "что", "он", "на", "я", "с", "со", "как", "а", "то",
        "все", "она", "так", "его", "но", "да", "ты", "к", "у", "же", "вы", "за",
        "бы", "по", "или", "если", "это", "того", "от", "до", "для", "при", "их",
        "мы", "был", "чтобы", "еще", "нет", "о", "из", "ему", "теперь", "когда"}


def norm_num(raw: str) -> float | None:
    s = raw.replace("\u00a0", "").replace(" ", "").replace(",", ".")
    if s.count(".") > 1:
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None


MULT = {"млн": 1_000_000, "тыс": 1_000, "тыс.": 1_000}


def amount(num: str, unit: str | None) -> float | None:
    """Значение с учётом множителя единицы: 8.9 млн -> 8900000."""
    v = norm_num(num)
    if v is None:
        return None
    if unit:
        key = unit.lower().strip()
        if key in MULT:
            v *= MULT[key]
    return v


def numbers_in(text: str) -> set[float]:
    out: set[float] = set()
    for m in NUM_RE.finditer(text):
        v = amount(m.group(1), m.group(2))
        if v is not None:
            out.add(round(v, 4))
            if v >= 1000:
                out.add(round(v / 1000, 4))
                out.add(round(v / 1_000_000, 6))
    return out


def analyze(text: str, sources: str | None) -> dict:
    findings: list[dict] = []
    lines = text.splitlines()

    for lineno, line in enumerate(lines, 1):
        for m in NUM_RE.finditer(line):
            raw, unit = m.group(1), (m.group(2) or "")
            if unit:
                continue  # число с единицей — это нормальный факт
            # число без единицы: считаем фактом только если крупное (>= 100)
            v = norm_num(raw)
            if v is None or v < 100:
                continue
            findings.append({
                "kind": "число без единицы",
                "value": raw,
                "line": lineno,
                "excerpt": line.strip()[:160],
                "critical": False,
            })
        low = line.lower()
        for w in ABSOLUTE_WORDS:
            if w in low:
                findings.append({
                    "kind": "категоричная формулировка",
                    "value": w,
                    "line": lineno,
                    "excerpt": line.strip()[:160],
                    "critical": True,
                })

    for m in PERCENT_RE.finditer(text):
        v = norm_num(m.group(1))
        if v is not None and v in (100.0,):
            findings.append({
                "kind": "абсолютная величина",
                "value": "100 %",
                "line": text[:m.start()].count("\n") + 1,
                "excerpt": text[max(0, m.start() - 60):m.end() + 60].strip(),
                "critical": True,
            })

    # числа с единицами — проверяемые факты
    facts: list[dict] = []
    for m in NUM_RE.finditer(text):
        unit = m.group(2)
        if not unit:
            continue
        v = amount(m.group(1), unit)
        facts.append({
            "kind": "факт",
            "value": f"{m.group(1).strip()} {unit}",
            "number": v,
            "line": text[:m.start()].count("\n") + 1,
        })

    links: list[dict] = []
    for m in URL_RE.finditer(text):
        has_hint = bool(SOURCE_HINT.search(text))
        links.append({
            "value": m.group(0),
            "line": text[:m.start()].count("\n") + 1,
            "source_marked": has_hint,
        })

    src_nums = numbers_in(sources) if sources else None
    for f in facts:
        if src_nums is None:
            f["status"] = "не проверялось"
        else:
            v = f.get("number")
            if v is None:
                f["status"] = "не проверялось"
            else:
                cand = {round(v, 4)}
                if v >= 1000:
                    cand |= {round(v / 1000, 4), round(v / 1_000_000, 6)}
                f["status"] = "совпало" if cand & src_nums else "не найдено в источнике"
                if f["status"] != "совпало":
                    findings.append({
                        "kind": "число не подтверждено источником",
                        "value": f["value"],
                        "line": f["line"],
                        "excerpt": "",
                        "critical": True,
                    })

    if sources is not None:
        for link in links:
            if not link["source_marked"]:
                findings.append({
                    "kind": "ссылка без указания источника",
                    "value": link["value"],
                    "line": link["line"],
                    "excerpt": "",
                    "critical": False,
                })

    critical = sum(1 for f in findings if f["critical"])
    return {
        "findings": findings,
        "facts": facts,
        "links": links,
        "counts": {"всего": len(findings), "критичных": critical},
        "ok": critical == 0,
    }


def render(res: dict, source_name: str | None) -> str:
    out: list[str] = []
    out.append("# Проверка текста: citation-citation-fact-checkerer-lite")
    out.append("")
    if source_name:
        out.append(f"Источник для сверки: {source_name}")
    else:
        out.append("Источник не задан: числа помечены как «не проверялось».")
    out.append("")
    out.append("## Находки")
    out.append("")
    if not res["findings"]:
        out.append("Замечаний нет.")
    else:
        out.append("| Тип | Значение | Строка | Критично |")
        out.append("|---|---|---|---|")
        for f in res["findings"]:
            out.append(f"| {f['kind']} | {f['value']} | {f['line']} | "
                       f"{'да' if f['critical'] else 'нет'} |")
    out.append("")
    out.append("## Проверяемые факты")
    out.append("")
    if not res["facts"]:
        out.append("Чисел с единицами измерения не найдено.")
    else:
        out.append("| Значение | Строка | Статус |")
        out.append("|---|---|---|")
        for f in res["facts"]:
            out.append(f"| {f['value']} | {f['line']} | {f['status']} |")
    out.append("")
    out.append(f"**Итог: находок — {res['counts']['всего']}, "
               f"критичных — {res['counts']['критичных']}.**")
    out.append("")
    return "\n".join(out)


DEMO_TEXT = """Квартира в ЖК «Крокус» — 46,9 м2, цена 8 900 000 ₽.
Это лучший вариант в районе, гарантированно сдача в 2026 году.
Мы работаем 12 лет и сдали 350 квартир.
Подробности на https://example.com/obj
"""

DEMO_SOURCE = """Площадь 46,9 м2
Цена 8 900 000 ₽
Срок сдачи 2026 год
"""


def _self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    res = analyze(DEMO_TEXT, DEMO_SOURCE)
    kinds = {f["kind"] for f in res["findings"]}
    check("найдено число без единицы", "число без единицы" in kinds)
    check("найдена категоричная формулировка", "категоричная формулировка" in kinds)
    check("факты извлечены", len(res["facts"]) >= 3)
    check("факт подтверждён источником",
          any(f["status"] == "совпало" for f in res["facts"]))
    check("есть критичные находки", res["counts"]["критичных"] > 0)
    check("вердикт не ок", res["ok"] is False)

    clean = analyze("Цена 8 900 000 ₽, площадь 46,9 м2.", DEMO_SOURCE)
    check("чистый текст без находок", len(clean["findings"]) == 0)
    check("чистый вердикт ок", clean["ok"] is True)

    no_src = analyze("Площадь 46,9 м2 и цена 8 900 000 ₽.", None)
    check("без источника статус «не проверялось»",
          all(f["status"] == "не проверялось" for f in no_src["facts"]))

    bad = analyze("Площадь 99,9 м2.", DEMO_SOURCE)
    check("несовпавшее число помечено",
          any(f["status"] == "не найдено в источнике" for f in bad["facts"]))

    check("нормализация 8.9 млн", 8900000.0 in numbers_in("8.9 млн"))
    check("нормализация 8 900 000", 8900000.0 in numbers_in("8 900 000"))
    check("нормализация с запятой", 46.9 in numbers_in("46,9 м2"))
    check("процент 100 найден", any(
        f["kind"] == "абсолютная величина"
        for f in analyze("Рост 100 %", None)["findings"]))
    check("слово «всегда» найдено", any(
        f["value"] == "всегда"
        for f in analyze("Мы всегда помогаем.", None)["findings"]))
    check("ссылка извлечена",
          len(analyze("см. https://example.com", None)["links"]) == 1)
    check("отчёт рендерится", "Проверка текста" in render(res, "demo.txt"))
    check("json сериализуется", isinstance(json.dumps(res, ensure_ascii=False), str))

    ok = all(c[1] for c in checks)
    for name, res_c in checks:
        if not res_c:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="citation-citation-fact-checkerer-lite — проверка текста на неподтверждённые утверждения")
    ap.add_argument("--text", help="файл с проверяемым текстом")
    ap.add_argument("--sources", help="файл с источником для сверки чисел")
    ap.add_argument("--out", help="файл для отчёта")
    ap.add_argument("--json", action="store_true", help="вывести JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        text, sources, src_name = DEMO_TEXT, DEMO_SOURCE, "demo-source.txt"
    else:
        if not args.text:
            ap.print_help()
            return 1
        p = Path(args.text).expanduser()
        if not p.is_file():
            print(f"Файл не найден: {p}", file=sys.stderr)
            return 1
        text = p.read_text(encoding="utf-8", errors="ignore")
        sources = None
        src_name = None
        if args.sources:
            sp = Path(args.sources).expanduser()
            if not sp.is_file():
                print(f"Файл источника не найден: {sp}", file=sys.stderr)
                return 1
            sources = sp.read_text(encoding="utf-8", errors="ignore")
            src_name = str(sp)

    res = analyze(text, sources)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render(res, src_name))
    if args.out:
        op = Path(args.out).expanduser()
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(render(res, src_name), encoding="utf-8")
        print(f"Отчёт записан: {op}")

    if args.demo:
        return 0
    return 0 if res["ok"] else 2


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
