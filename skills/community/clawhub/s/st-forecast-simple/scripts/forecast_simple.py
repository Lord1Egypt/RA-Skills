#!/usr/bin/env python3
"""forecast-simple — простой прогноз ряда из CSV без внешних библиотек.

Использование:
    python3 forecast_simple.py --input data.csv --column revenue --periods 3
    python3 forecast_simple.py --input data.csv --column revenue --method moving --window 3 --json
    python3 forecast_simple.py --demo
    python3 forecast_simple.py --self-test

Что делает:
  1) Читает CSV, берёт числовую колонку (разделитель ',' или ';' определяется сам).
  2) Строит прогноз на N периодов вперёд тремя методами:
     linear  — линейный тренд по методу наименьших квадратов;
     moving — скользящее среднее по окну;
     exp    — экспоненциальное сглаживание.
  3) Считает ошибку прогноза на истории (MAPE по последним точкам) и печатает
     прогноз с доверительным интервалом (для linear — стандартная ошибка).
  Код выхода: 0 — успех, 1 — ошибка ввода, 2 — в данных мало точек для прогноза.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

METHODS = ("linear", "moving", "exp")


def read_series(path: Path, column: str) -> list[float]:
    text = path.read_text(encoding="utf-8-sig")
    sample = text[:4000]
    delim = ";" if sample.count(";") > sample.count(",") else ","
    rows = list(csv.DictReader(text.splitlines(), delimiter=delim))
    if not rows:
        raise ValueError("CSV пуст или без заголовка")
    header = [h.strip() for h in (rows[0].keys() if rows else [])]
    if column not in header:
        raise ValueError(f"колонка '{column}' не найдена. Есть: {', '.join(header)}")
    values: list[float] = []
    for row in rows:
        raw = (row.get(column) or "").strip().replace(" ", "").replace("\u00a0", "")
        if not raw:
            continue
        raw = raw.replace(",", ".") if raw.count(",") == 1 and "." not in raw else raw
        try:
            values.append(float(raw))
        except ValueError:
            continue
    return values


def linear_trend(values: list[float]) -> tuple[float, float]:
    """Метод наименьших квадратов: возвращает (наклон, свободный член)."""
    n = len(values)
    xs = list(range(1, n + 1))
    mx = sum(xs) / n
    my = sum(values) / n
    denom = sum((x - mx) ** 2 for x in xs)
    if denom == 0:
        return 0.0, my
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, values)) / denom
    return slope, my - slope * mx


def forecast_linear(values: list[float], periods: int) -> list[dict]:
    slope, intercept = linear_trend(values)
    n = len(values)
    xs = list(range(1, n + 1))
    preds = [slope * x + intercept for x in xs]
    residuals = [y - p for y, p in zip(values, preds)]
    sse = sum(r * r for r in residuals)
    denom = sum((x - sum(xs) / n) ** 2 for x in xs)
    se = (sse / (n - 2)) ** 0.5 if n > 2 and denom else 0.0
    out = []
    for step in range(1, periods + 1):
        x = n + step
        point = slope * x + intercept
        out.append({"period": x, "value": round(point, 2),
                    "low": round(point - 1.96 * se, 2),
                    "high": round(point + 1.96 * se, 2)})
    return out


def forecast_moving(values: list[float], periods: int, window: int) -> list[dict]:
    win = max(1, min(window, len(values)))
    out = []
    for step in range(1, periods + 1):
        tail = values[-win:]
        point = sum(tail) / len(tail)
        out.append({"period": len(values) + step, "value": round(point, 2),
                    "low": round(min(tail), 2), "high": round(max(tail), 2)})
    return out


def forecast_exp(values: list[float], periods: int, alpha: float) -> list[dict]:
    level = values[0]
    for v in values[1:]:
        level = alpha * v + (1 - alpha) * level
    out = []
    for step in range(1, periods + 1):
        out.append({"period": len(values) + step, "value": round(level, 2),
                    "low": round(level, 2), "high": round(level, 2)})
    return out


def mape(actual: list[float], predicted: list[float]) -> float | None:
    pairs = [(a, p) for a, p in zip(actual, predicted) if a != 0]
    if not pairs:
        return None
    return round(sum(abs(a - p) / abs(a) for a, p in pairs) / len(pairs) * 100, 2)


def backtest(values: list[float], method: str, window: int, alpha: float) -> float | None:
    if len(values) < 4:
        return None
    cut = len(values) - 2
    train, test = values[:cut], values[cut:]
    if method == "linear":
        slope, intercept = linear_trend(train)
        preds = [slope * (len(train) + i + 1) + intercept for i in range(len(test))]
    elif method == "moving":
        win = max(1, min(window, len(train)))
        preds = [sum(train[-win:]) / win for _ in test]
    else:
        level = train[0]
        for v in train[1:]:
            level = alpha * v + (1 - alpha) * level
        preds = [level for _ in test]
    return mape(test, preds)


def render(report: dict) -> str:
    lines = [f"Прогноз «{report['column']}», метод {report['method']}",
             f"Точек в истории: {report['points']}, горизонт: {report['periods']}"]
    if report.get("mape_pct") is not None:
        lines.append(f"Ошибка на отложенной выборке (MAPE): {report['mape_pct']}%")
    lines.append("")
    header = f"{'Период':>8} | {'Значение':>14} | {'Низ':>14} | {'Верх':>14}"
    lines.append(header)
    lines.append("-" * len(header))
    for item in report["forecast"]:
        lines.append(f"{item['period']:>8} | {item['value']:>14,.2f} | "
                     f"{item['low']:>14,.2f} | {item['high']:>14,.2f}")
    return "\n".join(lines)


DEMO_CSV = """month,revenue,orders
2026-01,1200000,120
2026-02,1350000,132
2026-03,1290000,128
2026-04,1480000,140
2026-05,1560000,148
2026-06,1700000,157
"""


def build_report(values: list[float], column: str, method: str, periods: int,
                 window: int, alpha: float) -> dict:
    if method == "linear":
        fc = forecast_linear(values, periods)
    elif method == "moving":
        fc = forecast_moving(values, periods, window)
    else:
        fc = forecast_exp(values, periods, alpha)
    return {
        "column": column,
        "method": method,
        "points": len(values),
        "periods": periods,
        "mape_pct": backtest(values, method, window, alpha),
        "last_value": values[-1] if values else None,
        "forecast": fc,
    }


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    values = [10.0, 12.0, 14.0, 16.0, 18.0]
    slope, intercept = linear_trend(values)
    check("наклон линейный", abs(slope - 2.0) < 1e-9)
    check("свободный член", abs(intercept - 8.0) < 1e-9)
    fc = forecast_linear(values, 2)
    check("прогноз вперёд", fc[0]["value"] == 20.0 and fc[1]["value"] == 22.0)
    check("интервал накрывает точку", fc[0]["low"] <= fc[0]["value"] <= fc[0]["high"])
    noisy = [10.0, 13.0, 11.0, 16.0, 14.0, 18.0]
    check("интервал шире на шуме", forecast_linear(noisy, 1)[0]["low"] < forecast_linear(noisy, 1)[0]["value"])
    mv = forecast_moving(values, 1, 3)
    check("скользящее среднее", abs(mv[0]["value"] - 16.0) < 1e-9)
    check("низ = минимум окна", mv[0]["low"] == 14.0)
    ex = forecast_exp(values, 1, 0.5)
    check("экспоненциальное сглаживание", 15.0 < ex[0]["value"] <= 18.0)
    check("mape считается", mape([100.0, 200.0], [110.0, 180.0]) == 10.0)
    check("mape на нуле не падает", mape([0.0], [5.0]) is None)
    report = build_report(values, "revenue", "linear", 2, 3, 0.5)
    check("отчёт собран", report["points"] == 5 and len(report["forecast"]) == 2)
    check("рендер не пустой", "Прогноз" in render(report))
    check("json сериализуется", json.dumps(report, ensure_ascii=False) is not None)

    tmp = Path("/tmp/forecast_simple_self_test.csv")
    tmp.write_text(DEMO_CSV, encoding="utf-8")
    series = read_series(tmp, "revenue")
    check("csv прочитан", len(series) == 6 and series[0] == 1200000.0)
    check("колонка orders", len(read_series(tmp, "orders")) == 6)
    try:
        read_series(tmp, "нет-такой")
        ok = False
    except ValueError:
        ok = True
    check("нет такой колонки — ошибка", ok)
    tmp.unlink()
    check("отчёт в json", json.loads(json.dumps(report, ensure_ascii=False))["method"] == "linear")

    failed = [n for n, ok in checks if not ok]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{'PASS' if not failed else 'FAIL'} {len(checks) - len(failed)}/{len(checks)}")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="forecast-simple — простой прогноз ряда из CSV")
    ap.add_argument("--input", "-i", help="CSV-файл с рядом")
    ap.add_argument("--column", "-c", help="колонка со значениями")
    ap.add_argument("--periods", "-p", type=int, default=3, help="сколько периодов прогнозировать")
    ap.add_argument("--method", "-m", default="linear", choices=METHODS, help="метод прогноза")
    ap.add_argument("--window", type=int, default=3, help="окно скользящего среднего")
    ap.add_argument("--alpha", type=float, default=0.5, help="коэффициент сглаживания (0..1)")
    ap.add_argument("--json", action="store_true", help="вывод в JSON")
    ap.add_argument("--out", help="файл для записи результата")
    ap.add_argument("--demo", action="store_true", help="демо-пример")
    ap.add_argument("--self-test", action="store_true", help="самопроверка")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        tmp = Path("/tmp/forecast_simple_demo.csv")
        tmp.write_text(DEMO_CSV, encoding="utf-8")
        values = read_series(tmp, "revenue")
        report = build_report(values, "revenue", "linear", 3, 3, 0.5)
        print("Демо: продажи по месяцам, линейный тренд")
        print(render(report))
        tmp.unlink()
        return 0

    if not args.input or not args.column:
        ap.error("нужны --input и --column (см. --help)")
    if args.periods < 1:
        print("Нужно минимум 1 период прогноза", file=sys.stderr)
        return 1
    if not 0 < args.alpha <= 1:
        print("--alpha должен быть в диапазоне (0, 1]", file=sys.stderr)
        return 1
    path = Path(args.input)
    if not path.exists():
        print(f"Файл не найден: {path}", file=sys.stderr)
        return 1
    try:
        values = read_series(path, args.column)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if len(values) < 3:
        print("Нужно минимум 3 числовые точки для прогноза", file=sys.stderr)
        return 2
    report = build_report(values, args.column, args.method, args.periods,
                          args.window, args.alpha)
    text = json.dumps(report, ensure_ascii=False, indent=2) if args.json else render(report)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text + "\n", encoding="utf-8")
        print(f"Записано: {out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
