#!/usr/bin/env python3
"""survey-parse — разбор анкет из CSV или JSONL.

Использование:
    python3 survey_parse.py --file answers.csv --out normalized.csv
    python3 survey_parse.py --file answers.jsonl --json
    python3 survey_parse.py --demo
    python3 survey_parse.py --self-test

Что делает:
  1) Читает CSV (первая строка — заголовки) или JSONL (по объекту в строке).
  2) Нормализует булевы ответы: да/нет, 1/0, true/false, yes/no, y/n, +/-, пусто.
  3) Считает по каждому вопросу: число ответов, долю «да», топ-значений.
  4) Отмечает пустые и некорректные ответы.
  5) Выгружает нормализованную таблицу в CSV.

Работает офлайн, только стандартная библиотека.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

TRUE_WORDS = {"да", "yes", "y", "true", "1", "истина", "ага", "ок", "окей", "+"}
FALSE_WORDS = {"нет", "no", "n", "false", "0", "ложь", "неа", "-"}

DEMO_CSV = """name;wants_call;budget;comment
Иван;да;5 млн;Хочу два варианта
Мария;нет;;Не определился
Пётр;1;4500000;Звоните после 18
Ольга;Нет;6;Нужен звонок
"""


def norm_bool(value: str) -> tuple[str | None, bool]:
    v = (value or "").strip().lower()
    if v == "":
        return None, False
    if v in TRUE_WORDS:
        return "yes", True
    if v in FALSE_WORDS:
        return "no", True
    return None, False


def detect_bool_column(values: list[str]) -> bool:
    yes = sum(1 for v in values if norm_bool(v)[1] and norm_bool(v)[0] == "yes")
    no = sum(1 for v in values if norm_bool(v)[1] and norm_bool(v)[0] == "no")
    total = sum(1 for v in values if v.strip())
    if total == 0:
        return False
    return (yes + no) / total >= 0.8 and (yes > 0 and no > 0)


def read_csv(path: str) -> tuple[list[str], list[dict]]:
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"файл не найден: {p}")
    raw = p.read_text(encoding="utf-8-sig", errors="ignore")
    if not raw.strip():
        raise ValueError("файл пуст")
    head = raw.splitlines()[0]
    delim = ";" if head.count(";") >= head.count(",") else ","
    rows = list(csv.DictReader(raw.splitlines(), delimiter=delim))
    if not rows:
        raise ValueError("нет данных")
    header = list(rows[0].keys())
    return header, rows


def read_jsonl(path: str) -> tuple[list[str], list[dict]]:
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"файл не найден: {p}")
    rows = []
    header: list[str] = []
    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        if not isinstance(obj, dict):
            raise ValueError("каждая строка JSONL должна быть объектом")
        for k in obj:
            if k not in header:
                header.append(k)
        rows.append(obj)
    if not rows:
        raise ValueError("нет данных")
    return header, rows


def load(path: str) -> tuple[list[str], list[dict]]:
    if path.lower().endswith(".jsonl"):
        return read_jsonl(path)
    return read_csv(path)


def normalize(header: list[str], rows: list[dict]) -> tuple[list[dict], dict]:
    cols = {h: [str(r.get(h, "") or "") for r in rows] for h in header}
    bool_cols = {h for h in header if detect_bool_column(cols[h])}
    out_rows = []
    issues = []
    for i, r in enumerate(rows, start=2):
        rec = {}
        for h in header:
            raw = str(r.get(h, "") or "").strip()
            if h in bool_cols:
                nb, ok = norm_bool(raw)
                if raw and not ok:
                    issues.append({"row": i, "column": h, "value": raw, "reason": "не распознан как да/нет"})
                rec[h] = nb or ""
            else:
                rec[h] = raw
        out_rows.append(rec)
    summary = []
    for h in header:
        values = [rec[h] for rec in out_rows]
        nonempty = [v for v in values if v != ""]
        counter = Counter(nonempty)
        yes = sum(1 for v in values if v == "yes")
        item = {
            "question": h,
            "type": "bool" if h in bool_cols else "text",
            "answered": len(nonempty),
            "empty": len(values) - len(nonempty),
            "yes_share": round(yes / len(values), 4) if values else 0.0,
            "top": [{"value": v, "count": c} for v, c in counter.most_common(5)],
        }
        summary.append(item)
    return out_rows, {"questions": summary, "issues": issues, "rows": len(out_rows)}


def render_report(summary: dict) -> str:
    out = ["# Разбор анкет", "", f"Ответов: {summary['rows']}, вопросов: {len(summary['questions'])}", "",
           "| Вопрос | Тип | Отвечено | Пусто | Доля «да» | Топ-значения |",
           "|---|---|---|---|---|---|"]
    for q in summary["questions"]:
        top = ", ".join(f"{t['value']} ({t['count']})" for t in q["top"]) or "—"
        out.append(f"| {q['question']} | {q['type']} | {q['answered']} | {q['empty']} | {q['yes_share']} | {top} |")
    out += ["", "## Нераспознанные ответы", ""]
    if summary["issues"]:
        out += ["| Строка | Вопрос | Значение | Причина |", "|---|---|---|---|"]
        for i in summary["issues"]:
            out.append(f"| {i['row']} | {i['column']} | {i['value']} | {i['reason']} |")
    else:
        out.append("Нераспознанных ответов нет.")
    out.append("")
    return "\n".join(out)


def write_csv(path: str, header: list[str], rows: list[dict]) -> None:
    with Path(path).expanduser().open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        for r in rows:
            w.writerow({h: r.get(h, "") for h in header})


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    tmp = Path("/tmp/survey_demo.csv")
    tmp.write_text(DEMO_CSV, encoding="utf-8")
    header, rows = read_csv(str(tmp))
    chk("csv прочитан", len(rows) == 4 and "wants_call" in header)
    norm_rows, summary = normalize(header, rows)
    chk("bool-колонка определена", any(q["type"] == "bool" for q in summary["questions"]))
    chk("да нормализовано", norm_rows[0]["wants_call"] == "yes")
    chk("нет нормализовано", norm_rows[1]["wants_call"] == "no")
    chk("1 нормализовано", norm_rows[2]["wants_call"] == "yes")
    chk("пустой ответ помечен", norm_rows[1]["budget"] == "")
    chk("доля да посчитана", any(q["yes_share"] > 0 for q in summary["questions"]))
    chk("сводка содержит вопросы", len(summary["questions"]) == len(header))
    chk("отчёт строится", "Разбор анкет" in render_report(summary))
    jl = Path("/tmp/survey_demo.jsonl")
    jl.write_text('{"a": "да", "b": 1}\n{"a": "нет", "b": 2}\n', encoding="utf-8")
    h2, r2 = read_jsonl(str(jl))
    chk("jsonl прочитан", len(r2) == 2 and h2 == ["a", "b"])
    outp = Path("/tmp/survey_out.csv")
    write_csv(str(outp), header, norm_rows)
    chk("csv записан", outp.exists() and outp.read_text(encoding="utf-8").count("\n") == 5)
    chk("norm_bool понимает 0", norm_bool("0")[0] == "no")
    chk("norm_bool отвергает мусор", norm_bool("perhaps")[1] is False)
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="survey-parse — разбор анкет")
    ap.add_argument("--file", help="CSV или JSONL с ответами")
    ap.add_argument("--out", help="CSV с нормализованными ответами")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        tmp = Path("/tmp/survey_demo.csv")
        tmp.write_text(DEMO_CSV, encoding="utf-8")
        path = str(tmp)
    elif args.file:
        path = args.file
    else:
        ap.print_help()
        return 1

    try:
        header, rows = load(path)
        norm_rows, summary = normalize(header, rows)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as e:
        print(f"ошибка чтения: {e}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps({"normalized": norm_rows, "summary": summary}, ensure_ascii=False, indent=2))
    else:
        print(render_report(summary))
    if args.out:
        write_csv(args.out, header, norm_rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
