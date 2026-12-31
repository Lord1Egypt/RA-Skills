#!/usr/bin/env python3
"""demand-trends — анализ спроса и трендов по рядам данных.

Использование:
    python3 demand_trends.py --input demand.csv
    python3 demand_trends.py --input demand.json --forecast 3 --out trends/
    python3 demand_trends.py --input demand.csv --json
    python3 demand_trends.py --demo
    python3 demand_trends.py --self-test

Вход (CSV): period,value
Вход (JSON): {"series": [{"period": "2026-01", "value": 120}, ...]}
             или {"periods": [...], "values": [...]}

Что делает:
  1) Считает тренд линейной регрессией по периодам (метод наименьших квадратов).
  2) Находит сезонность: среднее отклонение по позиции внутри цикла (по умолчанию 4).
  3) Считает отклонения факта от тренда и их вклад в волатильность.
  4) Даёт прогноз на N периодов вперёд (тренд + сезонная поправка).
Код выхода: 0 — успех, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path


def num(value, default=0.0):
    if value is None:
        return default
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    s = str(value).strip().replace(" ", "").replace(" ", "").replace(",", ".").replace("%", "")
    if not s:
        return default
    try:
        return float(s)
    except ValueError:
        return default


def fmt(value, digits=1):
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


def r2(value):
    return round(value + 0.0, 2)


def linreg(xs, ys):
    """Коэффициенты y = a + b*x методом наименьших квадратов."""
    n = len(xs)
    if n == 0:
        return 0.0, 0.0
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    b = (sxy / sxx) if sxx else 0.0
    a = my - b * mx
    return a, b


def load_series(path):
    p = Path(path).expanduser()
    if not p.is_file():
        raise FileNotFoundError(f"Файл не найден: {p}")
    text = p.read_text(encoding="utf-8-sig")
    pairs = []
    if p.suffix.lower() == ".json":
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Файл не является JSON: {exc}") from exc
        if isinstance(data, dict):
            periods = data.get("periods")
            values = data.get("values")
            if periods and values:
                pairs = list(zip(periods, values))
            else:
                for row in data.get("series") or data.get("items") or []:
                    pairs.append((row.get("period"), row.get("value")))
        elif isinstance(data, list):
            for row in data:
                if isinstance(row, dict):
                    pairs.append((row.get("period"), row.get("value")))
    else:
        delim = ";" if text.count(";") > text.count(",") else ","
        for row in csv.DictReader(text.splitlines(), delimiter=delim):
            if not row:
                continue
            clean = {(k or "").strip().lower(): v for k, v in row.items() if k}
            pairs.append((clean.get("period") or clean.get("date"), clean.get("value") or clean.get("demand")))
    out = []
    for i, (period, value) in enumerate(pairs):
        out.append({"period": str(period) if period else f"P{i + 1}", "value": num(value)})
    if not out:
        raise ValueError("Ряд данных пуст.")
    return out


def analyze(rows, cycle=4, forecast=3):
    n = len(rows)
    if n == 0:
        return {"n": 0, "cycle": cycle, "slope_per_period": 0.0, "slope_pct_of_mean": 0.0,
                "direction": "плоский", "total": 0.0, "mean": 0.0, "median": 0.0, "min": 0.0,
                "max": 0.0, "stddev": 0.0, "mean_abs_deviation": 0.0, "volatility_pct": 0.0,
                "growth_total_pct": 0.0, "seasonal": {}, "table": [], "forecast": [],
                "forecast_next": None}
    xs = list(range(n))
    ys = [r["value"] for r in rows]
    a, b = linreg(xs, ys)
    trend_vals = [a + b * x for x in xs]
    # Сезонность: среднее отклонение факта от тренда по позиции цикла.
    cycle = max(1, min(cycle, n))
    buckets = {}
    for i, (row, tv) in enumerate(zip(rows, trend_vals)):
        buckets.setdefault(i % cycle, []).append(row["value"] - tv)
    seasonal = {k: sum(v) / len(v) for k, v in buckets.items()}
    season_norm = sum(seasonal.values()) / len(seasonal) if seasonal else 0.0
    seasonal = {k: v - season_norm for k, v in seasonal.items()}
    table = []
    for i, row in enumerate(rows):
        det = rows[i]["value"] - trend_vals[i]
        table.append({
            "period": row["period"],
            "value": r2(row["value"]),
            "trend": r2(trend_vals[i]),
            "deviation": r2(det),
            "deviation_pct": r2(det / trend_vals[i] * 100.0) if trend_vals[i] else 0.0,
            "seasonal": r2(seasonal.get(i % cycle, 0.0)),
            "season_index": r2(seasonal.get(i % cycle, 0.0) / (sum(abs(v) for v in seasonal.values()) / len(seasonal) or 1.0) * 100.0)
            if seasonal else 0.0,
            "index": r2(row["value"] / (sum(ys) / n) * 100.0) if n else 0.0,
        })
    # Прогноз
    fc = []
    for k in range(1, max(0, forecast) + 1):
        x = n - 1 + k
        base = a + b * x
        seasonal_part = seasonal.get((n - 1 + k) % cycle, 0.0)
        fc.append({
            "period": f"P{n + k}",
            "value": r2(base + seasonal_part),
            "trend": r2(base),
            "seasonal": r2(seasonal_part),
        })
    total = sum(ys)
    mean = total / n
    sd = (sum((y - mean) ** 2 for y in ys) / n) ** 0.5
    resid = [r["value"] - r["trend"] for r in table]
    mad = sum(abs(x) for x in resid) / n
    growth_total = ((ys[-1] / ys[0] - 1.0) * 100.0) if ys[0] else 0.0
    direction = "растёт" if b > 0 else ("падает" if b < 0 else "плоский")
    return {
        "n": n,
        "cycle": cycle,
        "slope_per_period": r2(b),
        "slope_pct_of_mean": r2(b / mean * 100.0) if mean else 0.0,
        "direction": direction,
        "total": r2(total),
        "mean": r2(mean),
        "median": r2(sorted(ys)[n // 2] if n % 2 else (sorted(ys)[n // 2 - 1] + sorted(ys)[n // 2]) / 2),
        "min": r2(min(ys)),
        "max": r2(max(ys)),
        "stddev": r2(sd),
        "mean_abs_deviation": r2(mad),
        "volatility_pct": r2(sd / mean * 100.0) if mean else 0.0,
        "growth_total_pct": r2(growth_total),
        "seasonal": {str(k): r2(v) for k, v in seasonal.items()},
        "table": table,
        "forecast": fc,
        "forecast_next": fc[0]["value"] if fc else None,
    }


def conclusions(res):
    out = [
        f"Ряд из {res['n']} периодов: сумма {fmt(res['total'])}, среднее {fmt(res['mean'])}, "
        f"разброс {fmt(res['min'])}–{fmt(res['max'])}.",
        f"Тренд {res['direction']}: {fmt(res['slope_per_period'], 2)} за период "
        f"({fmt(res['slope_pct_of_mean'])}% от среднего). Суммарный рост за ряд: "
        f"{fmt(res['growth_total_pct'])}%.",
        f"Среднее абсолютное отклонение от тренда: {fmt(res['mean_abs_deviation'])} "
        f"({fmt(res['volatility_pct'])}% волатильности).",
    ]
    if res["seasonal"]:
        top = max(res["seasonal"].items(), key=lambda kv: kv[1])
        low = min(res["seasonal"].items(), key=lambda kv: kv[1])
        out.append(f"Сезонность (цикл {res['cycle']}): пик в позиции {top[0]} (+{fmt(top[1])}), "
                   f"дно в позиции {low[0]} ({fmt(low[1])}).")
    if res["forecast"]:
        f0 = res["forecast"][0]
        out.append(f"Прогноз на {len(res['forecast'])} период(а) вперёд: {fmt(f0['value'])} "
                   f"на первый период.")
    out.append("Прогноз — линейная экстраполяция тренда с сезонной поправкой; "
               "при резких изменениях рынка он завышает уверенность.")
    return out


def tsv(rows, header):
    lines = ["\t".join(header)]
    for r in rows:
        lines.append("\t".join(str(r.get(h, "")) for h in header))
    return "\n".join(lines) + "\n"


def render(res):
    out = ["# Анализ спроса и трендов", ""]
    out.append("| Показатель | Значение |")
    out.append("|---|---|")
    for key in ("n", "total", "mean", "median", "min", "max", "stddev", "volatility_pct",
                "slope_per_period", "growth_total_pct", "direction"):
        out.append(f"| {key} | {res[key]} |")
    out.append("")
    out.append("## Ряд: факт, тренд, отклонения")
    out.append("")
    out.append("| Период | Факт | Тренд | Отклонение | Отклонение % | Сезон | Индекс |")
    out.append("|---|---|---|---|---|---|---|")
    for r in res["table"]:
        out.append(f"| {r['period']} | {fmt(r['value'])} | {fmt(r['trend'])} | {fmt(r['deviation'])} | "
                   f"{fmt(r['deviation_pct'])} | {fmt(r['seasonal'])} | {fmt(r['index'])} |")
    if res["forecast"]:
        out.append("")
        out.append("## Прогноз")
        out.append("")
        out.append("| Период | Прогноз | Тренд | Сезон |")
        out.append("|---|---|---|---|")
        for r in res["forecast"]:
            out.append(f"| {r['period']} | {fmt(r['value'])} | {fmt(r['trend'])} | {fmt(r['seasonal'])} |")
    out.append("")
    out.append("## Выводы")
    out.append("")
    for c in conclusions(res):
        out.append(f"- {c}")
    out.append("")
    return "\n".join(out)


def write_out(out_dir, res):
    d = Path(out_dir).expanduser()
    d.mkdir(parents=True, exist_ok=True)
    files = {
        "series.tsv": tsv(res["table"], ["period", "value", "trend", "deviation", "deviation_pct",
                                         "seasonal", "season_index", "index"]),
        "forecast.tsv": tsv(res["forecast"], ["period", "value", "trend", "seasonal"]),
        "seasonality.tsv": tsv([{"position": k, "delta": v} for k, v in res["seasonal"].items()],
                               ["position", "delta"]),
        "report.md": render(res),
    }
    for name, content in files.items():
        (d / name).write_text(content, encoding="utf-8")
    return d, list(files)


def demo_rows():
    vals = [82, 96, 105, 118, 121, 138, 149, 157, 172, 181, 196, 205]
    return [{"period": f"2025-{i + 1:02d}", "value": v} for i, v in enumerate(vals)]


def _self_test():
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    check("регрессия по прямой", abs(linreg([0, 1, 2], [1, 3, 5])[1] - 2.0) < 1e-9)
    check("пересечение", abs(linreg([0, 1, 2], [1, 3, 5])[0] - 1.0) < 1e-9)
    check("нулевой ряд", linreg([], []) == (0.0, 0.0))

    res = analyze(demo_rows(), cycle=4, forecast=3)
    check("периодов 12", res["n"] == 12)
    check("тренд положительный", res["slope_per_period"] > 0)
    check("направление растёт", res["direction"] == "растёт")
    check("сумма посчитана", res["total"] > 0)
    check("таблица на все периоды", len(res["table"]) == 12)
    check("отклонения есть", abs(sum(r["deviation"] for r in res["table"])) < 50)
    check("сезонность посчитана", len(res["seasonal"]) == 4)
    check("прогноз на 3 периода", len(res["forecast"]) == 3)
    check("прогноз больше последнего факта", res["forecast"][0]["value"] > res["table"][-1]["value"])
    check("выводы есть", len(conclusions(res)) >= 4)
    check("tsv с заголовком", "deviation_pct" in tsv(res["table"], ["period", "value", "trend", "deviation", "deviation_pct", "seasonal", "season_index", "index"]))

    flat = analyze([{"period": str(i), "value": 10} for i in range(6)], cycle=3, forecast=1)
    check("плоский ряд не падает", flat["direction"] == "плоский")
    check("пустой ряд", analyze([])["n"] == 0)
    check("цикл больше длины обрезается", analyze(demo_rows(), cycle=99)["cycle"] == 12)

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="demand-trends — анализ спроса, сезонности и тренда")
    ap.add_argument("--input", "-i", help="CSV или JSON с рядом period,value")
    ap.add_argument("--cycle", type=int, default=4, help="длина сезонного цикла (по умолчанию 4)")
    ap.add_argument("--forecast", type=int, default=3, help="сколько периодов прогнозировать")
    ap.add_argument("--out", "-o", help="папка для TSV-таблиц и отчёта")
    ap.add_argument("--json", action="store_true", help="вывести результат в JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    ap.add_argument("--self-test", action="store_true", help="самопроверка")
    args = ap.parse_args(argv)

    if args.self_test:
        return _self_test()
    if args.demo:
        res = analyze(demo_rows(), cycle=args.cycle, forecast=args.forecast)
    else:
        if not args.input:
            ap.print_help()
            return 1
        try:
            rows = load_series(args.input)
        except (FileNotFoundError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
        res = analyze(rows, cycle=args.cycle, forecast=args.forecast)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2, default=str))
    else:
        print(render(res))
    if args.out:
        dpath, files = write_out(args.out, res)
        print(f"\nФайлы записаны в {dpath}: " + ", ".join(sorted(files)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
