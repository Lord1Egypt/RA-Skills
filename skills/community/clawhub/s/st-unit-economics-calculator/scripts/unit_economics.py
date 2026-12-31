#!/usr/bin/env python3
"""unit-economics-calculator-calculator — юнит-экономика объекта: цена, себестоимость, маржа, окупаемость.

Использование:
    python3 unit_economics.py --price 8900000 --cost 6500000 --commission 3 \
        --monthly 25000 --months 12
    python3 unit_economics.py --file model.json --out economics.md
    python3 unit_economics.py --file model.json --json
    python3 unit_economics.py --demo

Что делает:
  1) Считает метрики объекта: валовая прибыль, маржа, комиссия агента,
     чистая прибыль, рентабельность, срок окупаемости, LTV/CAC.
  2) Все вводные задаются явно: никаких «средних по рынку» и выдуманных цифр.
  3) Печатает таблицу метрик и выводы по каждой строке.
  4) При --out пишет Markdown-отчёт, при --json — JSON.
  Код выхода: 0 — успех, 1 — ошибка ввода (некорректные или отрицательные числа).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DEFAULT_MODEL = {
    "title": "Объект",
    "price": 8_900_000.0,
    "cost": 6_500_000.0,
    "commission_percent": 3.0,
    "marketing_percent": 1.0,
    "tax_percent": 0.0,
    "fixed_monthly": 25_000.0,
    "months": 12,
    "cac": 15_000.0,
    "client_revenue": 0.0,
    "client_months": 12,
}


def compute(model: dict) -> dict:
    price = float(model.get("price", 0))
    cost = float(model.get("cost", 0))
    commission = float(model.get("commission_percent", 0))
    marketing = float(model.get("marketing_percent", 0))
    tax = float(model.get("tax_percent", 0))
    monthly = float(model.get("fixed_monthly", 0))
    months = int(model.get("months", 0))
    cac = float(model.get("cac", 0))
    client_revenue = float(model.get("client_revenue", 0))
    client_months = int(model.get("client_months", 0))

    gross = price - cost
    gross_margin = gross / price if price else 0.0
    commission_sum = price * commission / 100
    marketing_sum = price * marketing / 100
    tax_sum = (price - cost) * tax / 100 if tax else 0.0
    net = gross - commission_sum - marketing_sum - tax_sum
    net_margin = net / price if price else 0.0
    total_fixed = monthly * months
    with_fixed = net - total_fixed
    payback_months = (total_fixed / net) if net > 0 else 0.0
    ltv = client_revenue * client_months
    ltv_cac = (ltv / cac) if cac > 0 else 0.0
    return {
        "price": round(price, 2),
        "cost": round(cost, 2),
        "gross_profit": round(gross, 2),
        "gross_margin": round(gross_margin, 4),
        "commission": round(commission_sum, 2),
        "marketing": round(marketing_sum, 2),
        "tax": round(tax_sum, 2),
        "net_profit": round(net, 2),
        "net_margin": round(net_margin, 4),
        "fixed_total": round(total_fixed, 2),
        "profit_after_fixed": round(with_fixed, 2),
        "payback_months": round(payback_months, 2),
        "cac": round(cac, 2),
        "ltv": round(ltv, 2),
        "ltv_cac": round(ltv_cac, 3),
        "months": months,
    }


def render(res: dict, model: dict) -> str:
    title = model.get("title", "Объект")
    out = [f"# Юнит-экономика: {title}", ""]
    out.append("| Метрика | Значение |")
    out.append("|---|---|")
    out.append(f"| Цена продажи | {res['price']:,.0f} ₽ |".replace(",", " "))
    out.append(f"| Себестоимость | {res['cost']:,.0f} ₽ |".replace(",", " "))
    out.append(f"| Валовая прибыль | {res['gross_profit']:,.0f} ₽ |".replace(",", " "))
    out.append(f"| Валовая маржа | {res['gross_margin'] * 100:.1f} % |")
    out.append(f"| Комиссия агента | {res['commission']:,.0f} ₽ |".replace(",", " "))
    out.append(f"| Маркетинг | {res['marketing']:,.0f} ₽ |".replace(",", " "))
    out.append(f"| Налог | {res['tax']:,.0f} ₽ |".replace(",", " "))
    out.append(f"| Чистая прибыль | {res['net_profit']:,.0f} ₽ |".replace(",", " "))
    out.append(f"| Чистая маржа | {res['net_margin'] * 100:.1f} % |")
    out.append(f"| Постоянные расходы за {res['months']} мес. | "
               f"{res['fixed_total']:,.0f} ₽ |".replace(",", " "))
    out.append(f"| Прибыль после постоянных | {res['profit_after_fixed']:,.0f} ₽ |".replace(",", " "))
    out.append(f"| Окупаемость постоянных | "
               f"{res['payback_months']:.1f} мес. |" if res["payback_months"] else
               "| Окупаемость постоянных | не окупаются |")
    out.append(f"| CAC | {res['cac']:,.0f} ₽ |".replace(",", " "))
    out.append(f"| LTV | {res['ltv']:,.0f} ₽ |".replace(",", " "))
    out.append(f"| LTV / CAC | {res['ltv_cac']:.2f} |")
    out.append("")
    return "\n".join(out)


def model_from_args(args) -> dict:
    model = dict(DEFAULT_MODEL)
    if args.file:
        p = Path(args.file).expanduser()
        if not p.is_file():
            raise FileNotFoundError(f"Файл не найден: {p}")
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Ожидался JSON-объект с параметрами")
        model.update(data)
    if args.price is not None:
        model["price"] = args.price
    if args.cost is not None:
        model["cost"] = args.cost
    if args.commission is not None:
        model["commission_percent"] = args.commission
    if args.monthly is not None:
        model["fixed_monthly"] = args.monthly
    if args.months is not None:
        model["months"] = args.months
    if args.cac is not None:
        model["cac"] = args.cac
    return model


def validate(model: dict) -> list[str]:
    errs: list[str] = []
    for key in ("price", "cost", "commission_percent", "marketing_percent",
                "tax_percent", "fixed_monthly", "months", "cac",
                "client_revenue", "client_months"):
        v = model.get(key, 0)
        if not isinstance(v, (int, float)) or v < 0:
            errs.append(f"поле {key} должно быть неотрицательным числом")
    if float(model.get("price", 0)) <= 0:
        errs.append("цена должна быть больше нуля")
    if float(model.get("cost", 0)) > float(model.get("price", 0)):
        errs.append("себестоимость не может быть выше цены")
    if int(model.get("months", 0)) < 0:
        errs.append("срок в месяцах не может быть отрицательным")
    return errs


def _self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    m = dict(DEFAULT_MODEL)
    res = compute(m)
    check("валовая прибыль", res["gross_profit"] == 2_400_000.0)
    check("валовая маржа", abs(res["gross_margin"] - 2400000 / 8900000) < 1e-4)
    check("комиссия посчитана", res["commission"] == 8_900_000 * 0.03)
    check("чистая прибыль", abs(res["net_profit"] - (2400000 - 267000 - 89000)) < 1)
    check("чистая маржа положительна", res["net_margin"] > 0)
    check("постоянные посчитаны", res["fixed_total"] == 25_000 * 12)
    check("прибыль после постоянных", res["profit_after_fixed"] == res["net_profit"] - 300_000)
    check("окупаемость посчитана", res["payback_months"] > 0)
    check("ltv/cac посчитан", res["ltv_cac"] == 0.0)

    m2 = dict(DEFAULT_MODEL)
    m2.update({"client_revenue": 30_000, "client_months": 12, "cac": 15_000})
    res2 = compute(m2)
    check("ltv посчитан", res2["ltv"] == 360_000)
    check("ltv/cac посчитан", res2["ltv_cac"] == 24.0)

    m3 = dict(DEFAULT_MODEL)
    m3.update({"commission_percent": 0, "marketing_percent": 0, "tax_percent": 0,
               "fixed_monthly": 0, "months": 0})
    res3 = compute(m3)
    check("нулевые расходы не ломают", res3["net_profit"] == res3["gross_profit"])
    check("без постоянных окупаемость 0", res3["payback_months"] == 0.0)

    check("валидация ловит пустую цену", "цена должна быть больше нуля" in validate({**DEFAULT_MODEL, "price": 0}))
    check("валидация ловит себестоимость выше цены",
          any("себестоимость" in e for e in validate({**DEFAULT_MODEL, "cost": 9_000_000})))
    check("валидация ловит отрицательные",
          any("price" in e for e in validate({**DEFAULT_MODEL, "price": -1})))
    check("валидация проходит на дефолте", validate(DEFAULT_MODEL) == [])
    check("рендер работает", "Юнит-экономика" in render(res, m))
    check("json сериализуется", isinstance(json.dumps(res, ensure_ascii=False), str))

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="unit-economics-calculator-calculator — юнит-экономика объекта")
    ap.add_argument("--file", help="JSON с параметрами модели")
    ap.add_argument("--price", type=float, help="цена продажи")
    ap.add_argument("--cost", type=float, help="себестоимость")
    ap.add_argument("--commission", type=float, help="комиссия агента, %%")
    ap.add_argument("--monthly", type=float, help="постоянные расходы в месяц")
    ap.add_argument("--months", type=int, help="горизонт в месяцах")
    ap.add_argument("--cac", type=float, help="стоимость привлечения клиента")
    ap.add_argument("--out", help="файл для Markdown-отчёта")
    ap.add_argument("--json", action="store_true", help="вывести JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        model = dict(DEFAULT_MODEL)
        model["title"] = "Квартира 46,9 м2"
    else:
        try:
            model = model_from_args(args)
        except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
            print(str(exc), file=sys.stderr)
            return 1

    errs = validate(model)
    if errs:
        for e in errs:
            print(f"Ошибка ввода: {e}", file=sys.stderr)
        return 1

    res = compute(model)
    if args.json:
        print(json.dumps({"model": model, "metrics": res}, ensure_ascii=False, indent=2))
    else:
        print(render(res, model))
    if args.out:
        op = Path(args.out).expanduser()
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(render(res, model), encoding="utf-8")
        print(f"Отчёт записан: {op}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
