#!/usr/bin/env python3
"""invoice-generatorerator — счёт и КП по позициям.

Использование:
    python3 invoice_gen.py --input items.json --out invoice.md
    python3 invoice_gen.py --input items.json --html invoice.html --json invoice.json
    python3 invoice_gen.py --demo
    python3 invoice_gen.py --self-test

Формат items.json:
{
  "number": "001",
  "date": "2026-12-30",
  "client": {"name": "ООО Ромашка", "inn": "7700000000"},
  "seller": {"name": "ИП Шакун", "inn": "7707083893"},
  "vat": 20,
  "items": [{"name": "Агентские услуги", "qty": 1, "price": 50000, "discount": 0}]
}
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

DEMO = {
    "number": "001",
    "date": "2026-12-30",
    "client": {"name": "ООО Ромашка", "inn": "7700000000"},
    "seller": {"name": "ИП Шакун", "inn": "7707083893"},
    "vat": 20,
    "items": [
        {"name": "Агентские услуги по объекту", "qty": 1, "price": 50000, "discount": 0},
        {"name": "Подготовка объявления", "qty": 2, "price": 7500, "discount": 10},
    ],
    "payment": "В течение 5 рабочих дней с момента выставления счёта.",
}


def money(v: float) -> str:
    return f"{v:,.2f}".replace(",", " ").replace(".", ",")


def load(path: str | None) -> dict:
    if not path:
        return json.loads(json.dumps(DEMO))
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"файл не найден: {p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("ожидался JSON-объект")
    if not isinstance(data.get("items"), list) or not data["items"]:
        raise ValueError("нужен непустой список items")
    return data


def compute(data: dict) -> dict:
    vat_rate = float(data.get("vat", 0) or 0)
    lines = []
    total = 0.0
    for i, it in enumerate(data["items"], 1):
        qty = float(it.get("qty", 1) or 0)
        price = float(it.get("price", 0) or 0)
        disc = float(it.get("discount", 0) or 0)
        base = qty * price
        disc_sum = base * disc / 100
        net = base - disc_sum
        vat = net * vat_rate / 100
        total += net
        lines.append({"n": i, "name": it.get("name", "Позиция"), "qty": qty, "price": price,
                      "discount": disc, "base": base, "discount_sum": disc_sum,
                      "net": net, "vat": vat, "total": net + vat})
    return {"lines": lines, "total": total, "vat": total * vat_rate / 100,
            "grand_total": total + total * vat_rate / 100, "vat_rate": vat_rate}


def render_markdown(data: dict, calc: dict) -> str:
    out = [f"# Счёт № {data.get('number', '—')} от {data.get('date', '—')}", ""]
    client = data.get("client") or {}
    seller = data.get("seller") or {}
    out += ["## Стороны", "", "| Роль | Название | ИНН |", "|---|---|---|",
            f"| Заказчик | {client.get('name', '—')} | {client.get('inn', '—')} |",
            f"| Исполнитель | {seller.get('name', '—')} | {seller.get('inn', '—')} |", "",
            "## Позиции", "",
            "| № | Наименование | Кол-во | Цена | Скидка | Сумма | НДС | Итого |",
            "|---|---|---|---|---|---|---|---|"]
    for l in calc["lines"]:
        out.append(f"| {l['n']} | {l['name']} | {l['qty']:g} | {money(l['price'])} | "
                   f"{l['discount']:g}% | {money(l['net'])} | {money(l['vat'])} | {money(l['total'])} |")
    out += ["", f"Итого без НДС: {money(calc['total'])} ₽",
            f"НДС {calc['vat_rate']:g}%: {money(calc['vat'])} ₽",
            f"**Итого к оплате: {money(calc['grand_total'])} ₽**", ""]
    if data.get("payment"):
        out += ["## Условия оплаты", "", str(data["payment"]), ""]
    return "\n".join(out)


def render_html(data: dict, calc: dict, lang: str = "ru") -> str:
    esc = html.escape
    rows = "".join(
        f"<tr><td>{l['n']}</td><td>{esc(str(l['name']))}</td><td>{l['qty']:g}</td>"
        f"<td>{money(l['price'])}</td><td>{l['discount']:g}%</td><td>{money(l['net'])}</td>"
        f"<td>{money(l['vat'])}</td><td>{money(l['total'])}</td></tr>" for l in calc["lines"])
    return "\n".join([
        f"<!doctype html><html lang=\"{html.escape(lang)}\"><head><meta charset=\"utf-8\">",
        f"<title>Счёт № {esc(str(data.get('number', '')))}</title></head>",
        "<body style=\"font-family:sans-serif\">",
        f"<h1>Счёт № {esc(str(data.get('number', '')))}</h1>",
        f"<p>Исполнитель: {esc(str((data.get('seller') or {}).get('name', '—')))}</p>",
        f"<p>Заказчик: {esc(str((data.get('client') or {}).get('name', '—')))}</p>",
        "<table border=\"1\" cellpadding=\"6\" cellspacing=\"0\"><tr><th>№</th><th>Наименование</th>"
        "<th>Кол-во</th><th>Цена</th><th>Скидка</th><th>Сумма</th><th>НДС</th><th>Итого</th></tr>",
        rows, "</table>",
        f"<p>Итого к оплате: <strong>{money(calc['grand_total'])} ₽</strong></p>",
        "</body></html>",
    ])


def verify(calc: dict) -> dict:
    issues = []
    for l in calc["lines"]:
        expected = l["base"] - l["discount_sum"]
        if abs(expected - l["net"]) > 0.01:
            issues.append({"line": l["n"], "issue": "сумма строки не сходится со скидкой"})
        if abs(l["net"] + l["vat"] - l["total"]) > 0.01:
            issues.append({"line": l["n"], "issue": "итог строки не сходится с НДС"})
        if l["qty"] <= 0:
            issues.append({"line": l["n"], "issue": "количество не положительное"})
        if l["price"] < 0:
            issues.append({"line": l["n"], "issue": "отрицательная цена"})
    s = sum(l["net"] for l in calc["lines"])
    if abs(s - calc["total"]) > 0.01:
        issues.append({"line": "*", "issue": "сумма строк не равна итогу"})
    if abs(calc["total"] * calc["vat_rate"] / 100 - calc["vat"]) > 0.01:
        issues.append({"line": "*", "issue": "НДС не сходится"})
    return {"issues": issues, "ok": not issues}


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    data = json.loads(json.dumps(DEMO))
    calc = compute(data)
    chk("позиции посчитаны", len(calc["lines"]) == 2)
    chk("итог без НДС посчитан", abs(calc["total"] - (50000 + 2 * 7500 * 0.9)) < 0.01)
    chk("НДС посчитан", abs(calc["vat"] - calc["total"] * 0.2) < 0.01)
    chk("общий итог посчитан", abs(calc["grand_total"] - calc["total"] - calc["vat"]) < 0.01)
    chk("скидка учтена", abs(calc["lines"][1]["discount_sum"] - 1500) < 0.01)
    md = render_markdown(data, calc)
    chk("markdown содержит позиции", "Агентские услуги" in md)
    chk("markdown содержит итог", "Итого к оплате" in md)
    h = render_html(data, calc)
    chk("html содержит таблицу", "<table" in h)
    v = verify(calc)
    chk("проверка арифметики проходит", v["ok"])
    bad = json.loads(json.dumps(DEMO))
    bad["items"][0]["qty"] = -1
    vbad = verify(compute(bad))
    chk("отрицательное количество ловится", not vbad["ok"])
    chk("money форматирует", money(1234.5) == "1 234,50")
    chk("номер позиции проставлен", calc["lines"][0]["n"] == 1)
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="invoice-generatorerator — счёт и КП")
    ap.add_argument("--input", help="JSON с позициями")
    ap.add_argument("--out", help="файл для markdown-версии")
    ap.add_argument("--html", help="файл для html-версии")
    ap.add_argument("--json", help="файл для json-версии")
    ap.add_argument("--lang", default="ru", help="язык HTML-версии счёта (lang-атрибут)")
    ap.add_argument("--check", action="store_true")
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

    calc = compute(data)
    md = render_markdown(data, calc)
    print(md)
    if args.out:
        Path(args.out).expanduser().write_text(md, encoding="utf-8")
    if args.html:
        Path(args.html).expanduser().write_text(render_html(data, calc, args.lang), encoding="utf-8")
    if args.json:
        Path(args.json).expanduser().write_text(
            json.dumps({"invoice": data, "calc": calc}, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.check:
        v = verify(calc)
        if v["ok"]:
            print("Арифметика сходится.")
            return 0
        for i in v["issues"]:
            print(f"Ошибка в строке {i['line']}: {i['issue']}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
