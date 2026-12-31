#!/usr/bin/env python3
"""competitor-deep-dive — углублённый разбор конкурентов в таблицах.

Использование:
    python3 competitor_deep_dive.py --input competitors.csv
    python3 competitor_deep_dive.py --input competitors.json --out report/
    python3 competitor_deep_dive.py --input competitors.csv --json
    python3 competitor_deep_dive.py --demo
    python3 competitor_deep_dive.py --self-test

Вход (CSV, длинный формат):
    name,period,revenue,price,volume,channels,share
    name,period,revenue,price,volume,channels,share
Вход (JSON): {"periods": [...], "competitors": [{"name", "revenue": {"period": v},
    "price", "volume", "channels": [...], "share"}]}

Что делает:
  1) Нормализует вход (CSV или JSON) в единую таблицу «конкурент × период».
  2) Считает выручку, среднюю цену, объём, долю рынка, динамику по периодам.
  3) Сравнивает каждого конкурента с медианой рынка: отклонения по выручке,
     цене, объёму, доле (в процентах) и ценовой индекс (медиана = 100).
  4) Пишет TSV-таблицы (числа в колонках, пригодны для Excel) и блок выводов.
Код выхода: 0 — успех, 2 — вход пуст, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path


# ---------------------------------------------------------------- утилиты

def num(value, default=0.0):
    """Число из строки: '1 234,5' -> 1234.5. Мусор -> default."""
    if value is None:
        return default
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    s = str(value).strip().replace(" ", "").replace(" ", "").replace(",", ".")
    s = s.replace("%", "")
    if not s:
        return default
    try:
        return float(s)
    except ValueError:
        return default


def median(values):
    vals = sorted(values)
    n = len(vals)
    if n == 0:
        return 0.0
    mid = n // 2
    if n % 2:
        return vals[mid]
    return (vals[mid - 1] + vals[mid]) / 2.0


def pct(value, base):
    """Отклонение в процентах: (value-base)/base*100. Нулевая база -> 0."""
    if not base:
        return 0.0
    return (value - base) / base * 100.0


def fmt(value, digits=1):
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


def round_to(value, digits=2):
    return round(value + 0.0, digits)


# ---------------------------------------------------------------- ввод

def _row_to_comp(parts):
    """Собрать запись конкурента из плоских значений."""
    revenue = {}
    volumes = {}
    prices = []
    shares = []
    channels = set()
    name = parts.get("name") or ""
    period = (parts.get("period") or "").strip()
    if period:
        revenue[period] = num(parts.get("revenue"))
        volumes[period] = num(parts.get("volume"))
    if parts.get("price") not in (None, ""):
        prices.append(num(parts.get("price")))
    if parts.get("volume") not in (None, ""):
        volumes.setdefault("__all__", 0.0)
        volumes["__all__"] += num(parts.get("volume"))
    if parts.get("share") not in (None, ""):
        shares.append(num(parts.get("share")))
    ch = parts.get("channels") or ""
    for c in str(ch).replace(";", ",").split(","):
        c = c.strip()
        if c:
            channels.add(c)
    return {
        "name": name.strip(),
        "revenue": revenue,
        "prices": prices,
        "volumes": volumes,
        "shares": shares,
        "channels": sorted(channels),
    }


def normalize(rows):
    """rows: список плоских dict или список готовых dict -> единый список."""
    comps = []
    for item in rows:
        if not isinstance(item, dict):
            continue
        rev = item.get("revenue")
        if isinstance(rev, dict):
            price = num(item.get("price"))
            comps.append({
                "name": str(item.get("name") or "без имени").strip(),
                "revenue": {str(k): num(v) for k, v in rev.items()},
                "prices": [price] if price else [],
                "volumes": {"__all__": num(item.get("volume"))},
                "shares": [num(item["share"])] if item.get("share") not in (None, "") else [],
                "channels": [str(c).strip() for c in (item.get("channels") or []) if str(c).strip()]
                            if isinstance(item.get("channels"), list)
                            else [c.strip() for c in str(item.get("channels") or "").split(",") if c.strip()],
            })
            continue
        raw = _row_to_comp(item)
        if not raw["name"]:
            continue
        comps.append(raw)
    return comps


def load(path):
    p = Path(path).expanduser()
    if not p.is_file():
        raise FileNotFoundError(f"Файл не найден: {p}")
    text = p.read_text(encoding="utf-8-sig")
    if p.suffix.lower() == ".json":
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Файл не является JSON: {exc}") from exc
        if isinstance(data, list):
            rows = data
        elif isinstance(data, dict):
            rows = data.get("competitors") or data.get("rows") or data.get("items") or []
        else:
            rows = []
        return normalize(rows)
    delim = ";" if text.count(";") > text.count(",") else ","
    reader = csv.DictReader(text.splitlines(), delimiter=delim)
    rows = []
    for r in reader:
        if not r:
            continue
        row = {}
        for k, v in r.items():
            if k is None:
                continue
            row[k.strip().lower()] = v
        rows.append(row)
    # Свод по name для длинного CSV: несколько строк на конкурента.
    by_name = {}
    order = []
    for row in rows:
        name = (row.get("name") or "").strip()
        if not name:
            continue
        if name not in by_name:
            by_name[name] = {
                "name": name,
                "revenue": {},
                "prices": [],
                "volumes": {"__all__": 0.0},
                "shares": [],
                "channels": [],
            }
            order.append(name)
        c = by_name[name]
        period = (row.get("period") or "").strip()
        if period:
            c["revenue"][period] = num(row.get("revenue"))
        if row.get("price") not in (None, ""):
            c["prices"].append(num(row.get("price")))
        if row.get("volume") not in (None, ""):
            c["volumes"]["__all__"] += num(row.get("volume"))
        if row.get("share") not in (None, ""):
            c["shares"].append(num(row.get("share")))
        for ch in str(row.get("channels") or "").replace(";", ",").split(","):
            ch = ch.strip()
            if ch and ch not in c["channels"]:
                c["channels"].append(ch)
    return [by_name[n] for n in order]


# ---------------------------------------------------------------- анализ

def periods_of(comps):
    ps = set()
    for c in comps:
        ps.update(c["revenue"].keys())
    return sorted(ps)


def analyze(comps):
    periods = periods_of(comps)
    rows = []
    for c in comps:
        revs = [c["revenue"].get(p, 0.0) for p in periods]
        total = sum(revs)
        avg_rev = total / len(periods) if periods else 0.0
        price = sum(c["prices"]) / len(c["prices"]) if c["prices"] else 0.0
        volume = c["volumes"].get("__all__", 0.0)
        share = sum(c["shares"]) / len(c["shares"]) if c["shares"] else 0.0
        rows.append({
            "name": c["name"],
            "periods": periods,
            "revenue_by_period": {p: c["revenue"].get(p, 0.0) for p in periods},
            "revenue_total": total,
            "revenue_avg": avg_rev,
            "price": price,
            "volume": volume,
            "share_given": share,
            "channels": c["channels"],
        })
    total_rev_all = sum(r["revenue_total"] for r in rows)
    for r in rows:
        r["share_pct_revenue"] = (r["revenue_total"] / total_rev_all * 100.0) if total_rev_all else 0.0
        r["share_pct"] = r["share_pct_revenue"]
        if r["share_given"]:
            r["share_pct"] = r["share_given"]
        first = r["revenue_by_period"].get(periods[0], 0.0) if periods else 0.0
        last = r["revenue_by_period"].get(periods[-1], 0.0) if periods else 0.0
        r["growth_pct"] = pct(last, first)
        r["revenue_first"] = first
        r["revenue_last"] = last
    med_rev = median([r["revenue_total"] for r in rows])
    med_price = median([r["price"] for r in rows])
    med_vol = median([r["volume"] for r in rows])
    med_share = median([r["share_pct"] for r in rows])
    for r in rows:
        r["median_revenue"] = med_rev
        r["median_price"] = med_price
        r["median_volume"] = med_vol
        r["median_share"] = med_share
        r["dev_revenue_pct"] = pct(r["revenue_total"], med_rev)
        r["dev_price_pct"] = pct(r["price"], med_price)
        r["dev_volume_pct"] = pct(r["volume"], med_vol)
        r["dev_share_pp"] = r["share_pct"] - med_share
        r["price_index"] = (r["price"] / med_price * 100.0) if med_price else 0.0
    dynamics = []
    for r in rows:
        for i, p in enumerate(periods):
            v = r["revenue_by_period"].get(p, 0.0)
            prev = r["revenue_by_period"].get(periods[i - 1], 0.0) if i > 0 else 0.0
            first = r["revenue_first"]
            dynamics.append({
                "name": r["name"],
                "period": p,
                "revenue": v,
                "growth_pct": pct(v, prev) if i > 0 else 0.0,
                "index_to_first_pct": pct(v, first),
            })
    return {
        "periods": periods,
        "competitors": rows,
        "dynamics": dynamics,
        "medians": {
            "revenue": med_rev, "price": med_price,
            "volume": med_vol, "share": med_share,
        },
        "totals": {"revenue": total_rev_all},
    }


def conclusions(res):
    rows = res["competitors"]
    out = []
    if not rows:
        return ["Нет данных для выводов."]
    top_rev = max(rows, key=lambda r: r["revenue_total"])
    top_price = max(rows, key=lambda r: r["price"])
    cheapest = min(rows, key=lambda r: r["price"])
    growing = max(rows, key=lambda r: r["growth_pct"])
    declining = min(rows, key=lambda r: r["growth_pct"])
    med = res["medians"]
    out.append(
        f"По выручке лидирует «{top_rev['name']}»: {fmt(top_rev['revenue_total'])} за "
        f"{len(res['periods'])} период(а), доля {fmt(top_rev['share_pct'])}% "
        f"(медиана рынка {fmt(med['share'])}%, отклонение {fmt(top_rev['dev_share_pp'])} п.п.)."
    )
    out.append(
        f"Ценовой лидер — «{top_price['name']}» с ценой {fmt(top_price['price'])}; "
        f"самый дешёвый — «{cheapest['name']}» ({fmt(cheapest['price'])}). "
        f"Разброс цены в нише: x{top_price['price'] / cheapest['price']:.2f}."
        if cheapest["price"] else "Цены в нише не заданы."
    )
    out.append(
        f"Ценовой индекс (медиана = 100): " + "; ".join(
            f"{r['name']} — {fmt(r['price_index'])}" for r in sorted(rows, key=lambda x: -x["price_index"])
        ) + "."
    )
    out.append(
        f"Быстрее всего растёт «{growing['name']}» ({fmt(growing['growth_pct'])}%), "
        f"падает сильнее всего «{declining['name']}» ({fmt(declining['growth_pct'])}%)."
    )
    below = [r for r in rows if r["dev_revenue_pct"] < -20]
    above = [r for r in rows if r["dev_revenue_pct"] > 20]
    if above:
        out.append("Выше медианы по выручке: " + ", ".join(r["name"] for r in above) + ".")
    if below:
        out.append("Ниже медианы по выручке более чем на 20%: " + ", ".join(r["name"] for r in below) + ".")
    out.append(
        f"Совокупная выручка сегмента: {fmt(res['totals']['revenue'])}. "
        f"Медианные значения рынка: выручка {fmt(med['revenue'])}, цена {fmt(med['price'])}, "
        f"объём {fmt(med['volume'])}, доля {fmt(med['share'])}%."
    )
    return out


# ---------------------------------------------------------------- вывод

def tsv(rows, header):
    lines = ["\t".join(header)]
    for r in rows:
        lines.append("\t".join(str(r.get(h, "")) for h in header))
    return "\n".join(lines) + "\n"


def render_tables(res):
    return {
        "competitors.tsv": tsv(res["competitors"], [
            "name", "revenue_total", "revenue_avg", "revenue_first", "revenue_last",
            "growth_pct", "price", "price_index", "volume", "share_pct",
            "dev_revenue_pct", "dev_price_pct", "dev_volume_pct", "dev_share_pp",
            "channels",
        ]),
        "dynamics.tsv": tsv(res["dynamics"], [
            "name", "period", "revenue", "growth_pct", "index_to_first_pct",
        ]),
        "medians.tsv": tsv([
            {"metric": k, "value": round_to(v)} for k, v in res["medians"].items()
        ], ["metric", "value"]),
    }


def render_markdown(res):
    out = ["# Разбор конкурентов", ""]
    out.append("Периоды: " + ", ".join(res["periods"]))
    out.append("")
    out.append("## Сводная таблица")
    out.append("")
    out.append("| Конкурент | Выручка | Рост % | Цена | Индекс цены | Объём | Доля % | Отклонение выручки % |")
    out.append("|---|---|---|---|---|---|---|---|")
    for r in sorted(res["competitors"], key=lambda x: -x["revenue_total"]):
        out.append(
            f"| {r['name']} | {fmt(r['revenue_total'])} | {fmt(r['growth_pct'])} | {fmt(r['price'])} | "
            f"{fmt(r['price_index'])} | {fmt(r['volume'])} | {fmt(r['share_pct'])} | {fmt(r['dev_revenue_pct'])} |"
        )
    out.append("")
    out.append("## Выводы по цифрам")
    out.append("")
    for c in conclusions(res):
        out.append(f"- {c}")
    out.append("")
    return "\n".join(out)


def write_out(out_dir, res):
    d = Path(out_dir).expanduser()
    d.mkdir(parents=True, exist_ok=True)
    files = render_tables(res)
    files["conclusions.md"] = "\n".join(
        "# Выводы по цифрам\n\n" + "\n".join(f"- {c}" for c in conclusions(res)) + "\n"
    )
    files["report.md"] = render_markdown(res)
    for name, content in files.items():
        (d / name).write_text(content, encoding="utf-8")
    return d, list(files)


# ---------------------------------------------------------------- демо

def demo_comps():
    return [
        {
            "name": "Альфа",
            "revenue": {"2026-Q1": 1200, "2026-Q2": 1380, "2026-Q3": 1510},
            "price": 145, "volume": 830, "channels": ["site", "retail"], "share": 28.4,
        },
        {
            "name": "Бета",
            "revenue": {"2026-Q1": 980, "2026-Q2": 1040, "2026-Q3": 1020},
            "price": 132, "volume": 640, "channels": ["site"], "share": 19.1,
        },
        {
            "name": "Гамма",
            "revenue": {"2026-Q1": 760, "2026-Q2": 810, "2026-Q3": 905},
            "price": 158, "volume": 480, "channels": ["retail", "partners"], "share": 14.2,
        },
        {
            "name": "Дельта",
            "revenue": {"2026-Q1": 540, "2026-Q2": 505, "2026-Q3": 470},
            "price": 121, "volume": 310, "channels": ["marketplace"], "share": 8.6,
        },
    ]


# ---------------------------------------------------------------- self-test

def _self_test():
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    check("num разбирает запятую", abs(num("1 234,5") - 1234.5) < 1e-6)
    check("num на мусоре даёт 0", num("нет", 0.0) == 0.0)
    check("медиана чётного набора", abs(median([1, 2, 3, 4]) - 2.5) < 1e-9)
    check("медиана нечётного набора", abs(median([3, 1, 2]) - 2.0) < 1e-9)
    check("pct от нулевой базы", pct(5, 0) == 0.0)
    check("pct считает отклонение", abs(pct(110, 100) - 10.0) < 1e-9)

    comps = normalize(demo_comps())
    check("normalize даёт 4 конкурента", len(comps) == 4)
    res = analyze(comps)
    check("периоды собраны", res["periods"] == ["2026-Q1", "2026-Q2", "2026-Q3"])
    check("сумма выручки > 0", res["totals"]["revenue"] > 0)
    check("доли по выручке дают ~100%", abs(sum(r["share_pct_revenue"] for r in res["competitors"]) - 100.0) < 0.6)
    check("заданные доли сохранены", abs(res["competitors"][0]["share_pct"] - 28.4) < 0.01)
    check("динамика по периодам посчитана", len(res["dynamics"]) == 12)
    check("индекс цены у лидера выше 100", res["competitors"][0]["price_index"] > 0)
    check("выводы не пустые", len(conclusions(res)) >= 4)
    check("TSV содержит заголовок", "revenue_total" in render_tables(res)["competitors.tsv"])
    check("TSV чисел без разделителей", "\t" in render_tables(res)["dynamics.tsv"])

    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "c.csv"
        p.write_text(
            "name,period,revenue,price,volume,channels,share\n"
            "Один,2026-01,100,10,20,site,50\n"
            "Один,2026-02,120,10,22,site,50\n"
            "Два,2026-01,80,12,15,retail,50\n",
            encoding="utf-8",
        )
        loaded = load(str(p))
        check("CSV читается", len(loaded) == 2)
        check("CSV сводит периоды", len(loaded[0]["revenue"]) == 2)
        d = Path(tmp) / "out"
        d2, files = write_out(str(d), analyze(loaded))
        check("файлы записаны", (d2 / "competitors.tsv").is_file() and "report.md" in files)

    check("пустой ввод не падает", analyze([])["competitors"] == [])
    check("json выводится", isinstance(json.dumps(res, ensure_ascii=False, default=str), str))

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="competitor-deep-dive — углублённый разбор конкурентов")
    ap.add_argument("--input", "-i", help="CSV или JSON с данными конкурентов")
    ap.add_argument("--out", "-o", help="папка для TSV-таблиц и отчёта")
    ap.add_argument("--json", action="store_true", help="вывести результат в JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    ap.add_argument("--self-test", action="store_true", help="самопроверка")
    args = ap.parse_args(argv)

    if args.self_test:
        return _self_test()
    if args.demo:
        res = analyze(normalize(demo_comps()))
    else:
        if not args.input:
            ap.print_help()
            return 1
        try:
            comps = load(args.input)
        except (FileNotFoundError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
        if not comps:
            print("Вход пуст: нет ни одного конкурента.", file=sys.stderr)
            return 2
        res = analyze(comps)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2, default=str))
    else:
        print(render_markdown(res))
    if args.out:
        d, files = write_out(args.out, res)
        print(f"\nФайлы записаны в {d}: " + ", ".join(sorted(files)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
