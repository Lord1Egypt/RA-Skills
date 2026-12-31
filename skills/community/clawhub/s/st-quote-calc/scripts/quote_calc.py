#!/usr/bin/env python3
"""quote-calc — расчёт сметы и коммерческого предложения по прайсу.

Использование:
    python3 quote_calc.py --price-list price.json --items items.json
    python3 quote_calc.py --price-list price.json --items items.json --out quote.md
    python3 quote_calc.py --price-list price.json --items items.json --discount 5
    python3 quote_calc.py --demo

Что делает:
  1) Читает прайс (JSON: список {code, name, price, unit}) и заказ (JSON или
     простой текст вида «код: количество»).
  2) Считает стоимость по позициям, применяет скидку в процентах.
  3) Добавляет НДС 20 % (--vat 20, 0 — выключить).
  4) Печатает смету: позиции, суммы, итого, НДС, к оплате.
  5) При --out пишет Markdown-предложение, при --json — JSON.
  Код выхода: 0 — успех, 2 — есть позиции без цены, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def load_json(path: str, what: str):
    p = Path(path).expanduser()
    if not p.is_file():
        raise FileNotFoundError(f"Файл {what} не найден: {p}")
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{what} не является JSON: {exc}") from exc


def normalize_price(data) -> dict[str, dict]:
    items = data.get("items") if isinstance(data, dict) else data
    out: dict[str, dict] = {}
    for raw in items or []:
        code = str(raw.get("code") or raw.get("id") or "").strip()
        if not code:
            continue
        price = raw.get("price")
        try:
            price = float(price)
        except (TypeError, ValueError):
            price = 0.0
        out[code] = {
            "code": code,
            "name": str(raw.get("name") or code),
            "price": price,
            "unit": str(raw.get("unit") or "усл."),
        }
    return out


def normalize_order(data) -> list[dict]:
    items = data.get("items") if isinstance(data, dict) else data
    out: list[dict] = []
    for raw in items or []:
        code = str(raw.get("code") or raw.get("id") or "").strip()
        if not code:
            continue
        try:
            qty = float(raw.get("qty", raw.get("quantity", 1)))
        except (TypeError, ValueError):
            qty = 1.0
        out.append({"code": code, "qty": qty,
                    "note": str(raw.get("note") or "")})
    return out


def parse_order_text(text: str) -> list[dict]:
    out: list[dict] = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^(?P<code>[A-Za-zА-Яа-я0-9_\-]+)\s*[:=x×]\s*(?P<qty>\d+(?:[.,]\d+)?)", line)
        if m:
            qty = float(m.group("qty").replace(",", "."))
            out.append({"code": m.group("code"), "qty": qty, "note": ""})
    return out


def calc(price: dict[str, dict], order: list[dict], discount: float = 0.0,
         vat: float = 20.0) -> dict:
    lines: list[dict] = []
    subtotal = 0.0
    missing: list[str] = []
    for item in order:
        p = price.get(item["code"])
        if p is None:
            missing.append(item["code"])
            lines.append({"code": item["code"], "name": "— не найдено в прайсе —",
                          "unit": "", "qty": item["qty"], "price": 0.0, "sum": 0.0,
                          "note": item.get("note", "")})
            continue
        s = p["price"] * item["qty"]
        subtotal += s
        lines.append({"code": p["code"], "name": p["name"], "unit": p["unit"],
                      "qty": item["qty"], "price": p["price"], "sum": round(s, 2),
                      "note": item.get("note", "")})
    disc_amount = round(subtotal * discount / 100, 2)
    after_disc = round(subtotal - disc_amount, 2)
    vat_amount = round(after_disc * vat / 100, 2) if vat else 0.0
    total = round(after_disc + vat_amount, 2)
    return {
        "lines": lines,
        "subtotal": round(subtotal, 2),
        "discount_percent": discount,
        "discount_amount": disc_amount,
        "after_discount": after_disc,
        "vat_percent": vat,
        "vat_amount": vat_amount,
        "total": total,
        "missing": missing,
        "ok": not missing,
    }


def money(v: float) -> str:
    return f"{v:,.2f}".replace(",", " ").replace(".", ",")


def render(res: dict, title: str = "Коммерческое предложение") -> str:
    out = [f"# {title}", ""]
    out.append("| Код | Наименование | Кол-во | Ед. | Цена | Сумма |")
    out.append("|---|---|---|---|---|---|")
    for ln in res["lines"]:
        out.append(f"| {ln['code']} | {ln['name']} | {ln['qty']:g} | {ln['unit']} | "
                   f"{money(ln['price'])} ₽ | {money(ln['sum'])} ₽ |")
    out.append("")
    out.append(f"Сумма без скидки: **{money(res['subtotal'])} ₽**")
    if res["discount_percent"]:
        out.append(f"Скидка {res['discount_percent']:g} %: −{money(res['discount_amount'])} ₽")
    out.append(f"Итого без НДС: **{money(res['after_discount'])} ₽**")
    if res["vat_percent"]:
        out.append(f"НДС {res['vat_percent']:g} %: {money(res['vat_amount'])} ₽")
    out.append(f"**К оплате: {money(res['total'])} ₽**")
    out.append("")
    if res["missing"]:
        out.append("Не найдены в прайсе: " + ", ".join(res["missing"]))
        out.append("")
    return "\n".join(out)


DEMO_PRICE = {
    "items": [
        {"code": "photo", "name": "Фотосъёмка объекта", "price": 15000, "unit": "объект"},
        {"code": "tour", "name": "Видео-тур", "price": 25000, "unit": "объект"},
        {"code": "plan", "name": "План квартиры", "price": 8000, "unit": "объект"},
        {"code": "ad", "name": "Ведение рекламы", "price": 12000, "unit": "мес"},
    ]
}

DEMO_ORDER = {
    "items": [
        {"code": "photo", "qty": 1},
        {"code": "tour", "qty": 1},
        {"code": "plan", "qty": 1},
        {"code": "ad", "qty": 3},
    ]
}


def _self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    price = normalize_price(DEMO_PRICE)
    check("прайс разобран", len(price) == 4)
    check("цена прочитана", price["photo"]["price"] == 15000.0)
    check("имя прочитано", price["ad"]["name"] == "Ведение рекламы")

    order = normalize_order(DEMO_ORDER)
    check("заказ разобран", len(order) == 4)
    check("количество прочитано", order[3]["qty"] == 3.0)

    res = calc(price, order, discount=0, vat=20)
    check("сумма посчитана", res["subtotal"] == 15000 + 25000 + 8000 + 12000 * 3)
    check("ндс посчитан", abs(res["vat_amount"] - round(res["after_discount"] * 0.2, 2)) < 0.01)
    check("итог посчитан", abs(res["total"] - round(res["after_discount"] + res["vat_amount"], 2)) < 0.01)
    check("строк в смете", len(res["lines"]) == 4)
    check("вердикт ок", res["ok"] is True)

    d = calc(price, order, discount=10, vat=20)
    check("скидка посчитана", abs(d["discount_amount"] - round(d["subtotal"] * 0.1, 2)) < 0.01)
    check("после скидки меньше", d["after_discount"] < d["subtotal"])

    nv = calc(price, order, discount=0, vat=0)
    check("без ндс сумма равна", nv["vat_amount"] == 0.0 and nv["total"] == nv["after_discount"])

    miss = calc(price, [{"code": "no_such", "qty": 1}], 0, 20)
    check("неизвестный код найден", miss["missing"] == ["no_such"])
    check("вердикт не ок", miss["ok"] is False)

    parsed = parse_order_text("photo: 1\ntour: 2\n# комментарий\n")
    check("текстовый заказ разобран", len(parsed) == 2)
    check("количество из текста", parsed[1]["qty"] == 2.0)

    check("формат денег", money(1234.5) == "1 234,50")
    check("рендер работает", "К оплате" in render(res))
    check("json сериализуется", isinstance(json.dumps(res, ensure_ascii=False), str))

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="quote-calc — смета по прайсу")
    ap.add_argument("--price-list", help="прайс в JSON")
    ap.add_argument("--items", help="заказ в JSON")
    ap.add_argument("--order-text", help="заказ текстом: код: количество")
    ap.add_argument("--discount", type=float, default=0.0, help="скидка в процентах")
    ap.add_argument("--vat", type=float, default=20.0, help="ставка НДС в процентах")
    ap.add_argument("--out", help="файл для Markdown-предложения")
    ap.add_argument("--json", action="store_true", help="вывести JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        price = normalize_price(DEMO_PRICE)
        order = normalize_order(DEMO_ORDER)
    else:
        if not args.price_list or not (args.items or args.order_text):
            ap.print_help()
            return 1
        try:
            price = normalize_price(load_json(args.price_list, "прайса"))
            if args.items:
                order = normalize_order(load_json(args.items, "заказа"))
            else:
                op = Path(args.order_text).expanduser()
                if not op.is_file():
                    print(f"Файл заказа не найден: {op}", file=sys.stderr)
                    return 1
                order = parse_order_text(op.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1

    res = calc(price, order, args.discount, args.vat)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(render(res))
    if args.out:
        op2 = Path(args.out).expanduser()
        op2.parent.mkdir(parents=True, exist_ok=True)
        op2.write_text(render(res), encoding="utf-8")
        print(f"Предложение записано: {op2}")

    if args.demo:
        return 0
    return 0 if res["ok"] else 2


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
