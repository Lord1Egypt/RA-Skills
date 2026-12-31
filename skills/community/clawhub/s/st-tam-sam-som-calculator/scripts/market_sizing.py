#!/usr/bin/env python3
"""tam-sam-som-calculator — оценка объёма рынка (TAM/SAM/SOM) с таблицей расчёта.

Использование:
    python3 market_sizing.py --input market.json
    python3 market_sizing.py --input market.csv --out sizing/
    python3 market_sizing.py --input market.json --json
    python3 market_sizing.py --demo
    python3 market_sizing.py --self-test

Вход (JSON):
    {
      "market": "название сегмента",
      "clients_total": 120000,          # всего клиентов в рынке
      "clients_reachable": 45000,       # доступный (достижимый) пул
      "avg_check": 85000,               # средний чек
      "frequency": 1.4,                # покупок в год на клиента
      "target_share_pct": 3.0,         # целевая доля, %
      "channels": [{"name": "site", "share_pct": 60}, ...],
      "horizon_months": 12
    }
Вход (CSV): те же поля одной строкой, channels — через точку с запятой.

Расчёт:
  TAM = clients_total * avg_check * frequency
  SAM = clients_reachable * avg_check * frequency
  SOM = SAM * target_share_pct / 100
Плюс разбивка по каналам, помесячная разбивка горизонта и таблица допущений.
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
    s = str(value).strip().replace(" ", "").replace(" ", "").replace(",", ".").replace("%", "")
    if not s:
        return default
    try:
        return float(s)
    except ValueError:
        return default


def fmt(value, digits=0):
    return f"{value:,.{digits}f}".replace(",", " ").replace(".", ",")


def r2(value):
    return round(value + 0.0, 2)


def parse_channels(raw):
    """Список каналов из JSON-массива или строки 'a:60;b:40'."""
    items = []
    if isinstance(raw, list):
        for c in raw:
            if isinstance(c, dict):
                items.append({"name": str(c.get("name", "канал")), "share_pct": num(c.get("share_pct"), 0.0)})
            else:
                items.append({"name": str(c), "share_pct": 0.0})
    elif isinstance(raw, str) and raw.strip():
        for part in raw.replace(";", ",").split(","):
            part = part.strip()
            if not part:
                continue
            if ":" in part:
                name, share = part.split(":", 1)
                items.append({"name": name.strip(), "share_pct": num(share)})
            else:
                items.append({"name": part, "share_pct": 0.0})
    return items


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
            data = data[0] if data else {}
        if not isinstance(data, dict):
            raise ValueError("Ожидался JSON-объект с параметрами рынка.")
    else:
        delim = ";" if text.count(";") > text.count(",") else ","
        rows = list(csv.DictReader(text.splitlines(), delimiter=delim))
        if not rows:
            raise ValueError("CSV пуст.")
        data = {k.strip().lower(): v for k, v in rows[0].items() if k}
    return normalize(data)


def normalize(data):
    out = {
        "market": str(data.get("market") or data.get("segment") or "рынок"),
        "clients_total": num(data.get("clients_total")),
        "clients_reachable": num(data.get("clients_reachable")),
        "avg_check": num(data.get("avg_check")),
        "frequency": num(data.get("frequency"), 1.0),
        "target_share_pct": num(data.get("target_share_pct")),
        "horizon_months": int(num(data.get("horizon_months"), 12)) or 12,
        "channels": parse_channels(data.get("channels")),
    }
    if out["clients_reachable"] > out["clients_total"]:
        out["clients_reachable"] = out["clients_total"]
    if out["clients_reachable"] <= 0:
        out["clients_reachable"] = out["clients_total"]
    if out["frequency"] <= 0:
        out["frequency"] = 1.0
    if out["target_share_pct"] <= 0:
        out["target_share_pct"] = 1.0
    return out


def compute(d):
    tam = d["clients_total"] * d["avg_check"] * d["frequency"]
    sam = d["clients_reachable"] * d["avg_check"] * d["frequency"]
    som = sam * d["target_share_pct"] / 100.0
    reachable_pct = (d["clients_reachable"] / d["clients_total"] * 100.0) if d["clients_total"] else 0.0
    calc = [
        {"step": "1", "metric": "TAM (полный рынок)",
         "formula": "clients_total * avg_check * frequency",
         "value": tam, "unit": "₽/год"},
        {"step": "2", "metric": "SAM (достижимый рынок)",
         "formula": "clients_reachable * avg_check * frequency",
         "value": sam, "unit": "₽/год"},
        {"step": "3", "metric": "SOM (целевой объём)",
         "formula": "SAM * target_share_pct / 100",
         "value": som, "unit": "₽/год"},
        {"step": "4", "metric": "SOM за месяц",
         "formula": "SOM / horizon_months",
         "value": som / d["horizon_months"], "unit": "₽/мес"},
        {"step": "5", "metric": "Клиентов нужно для SOM",
         "formula": "SOM / (avg_check * frequency)",
         "value": (som / (d["avg_check"] * d["frequency"])) if d["avg_check"] and d["frequency"] else 0.0,
         "unit": "клиентов/год"},
        {"step": "6", "metric": "Достижимость рынка",
         "formula": "clients_reachable / clients_total * 100",
         "value": reachable_pct, "unit": "%"},
    ]
    channels = []
    chans = d["channels"] or []
    total_share = sum(c["share_pct"] for c in chans)
    if chans and total_share <= 0:
        chans = [{"name": c["name"], "share_pct": 100.0 / len(chans)} for c in chans]
        total_share = 100.0
    for c in chans:
        share = (c["share_pct"] / total_share * 100.0) if total_share else 0.0
        channels.append({
            "channel": c["name"],
            "share_pct": r2(share),
            "som": r2(som * share / 100.0),
            "som_month": r2(som * share / 100.0 / d["horizon_months"]),
            "clients_needed": r2((som * share / 100.0) / (d["avg_check"] * d["frequency"]))
            if d["avg_check"] and d["frequency"] else 0.0,
        })
    months = []
    per_month = som / d["horizon_months"]
    for i in range(1, d["horizon_months"] + 1):
        months.append({"month": i, "plan": r2(per_month), "cumulative": r2(per_month * i)})
    assumptions = [
        {"key": "clients_total", "value": d["clients_total"], "comment": "все клиенты сегмента"},
        {"key": "clients_reachable", "value": d["clients_reachable"], "comment": "достижимый пул"},
        {"key": "avg_check", "value": d["avg_check"], "comment": "средний чек, ₽"},
        {"key": "frequency", "value": d["frequency"], "comment": "покупок в год на клиента"},
        {"key": "target_share_pct", "value": d["target_share_pct"], "comment": "целевая доля в SAM, %"},
        {"key": "horizon_months", "value": d["horizon_months"], "comment": "горизонт плана"},
    ]
    return {
        "market": d["market"],
        "tam": r2(tam), "sam": r2(sam), "som": r2(som),
        "som_month": r2(som / d["horizon_months"]),
        "calc": calc, "channels": channels, "months": months,
        "assumptions": assumptions,
        "inputs": d,
    }


def conclusions(res):
    out = [
        f"Сегмент «{res['market']}»: TAM {fmt(res['tam'])} ₽/год, "
        f"SAM {fmt(res['sam'])} ₽/год, SOM при целевой доле "
        f"{fmt(res['inputs']['target_share_pct'])}% — {fmt(res['som'])} ₽/год.",
        f"Целевой объём в месяц: {fmt(res['som_month'])} ₽; "
        f"это {fmt(res['calc'][4]['value'])} клиентов в год при среднем чеке "
        f"{fmt(res['inputs']['avg_check'])} ₽ и частоте {fmt(res['inputs']['frequency'])}.",
        f"Достижимый пул — {fmt(res['calc'][5]['value'])}% от общего рынка.",
    ]
    if res["channels"]:
        top = max(res["channels"], key=lambda c: c["som"])
        out.append(
            f"Основной канал по вкладу в SOM: «{top['channel']}» — "
            f"{fmt(top['som'])} ₽/год ({fmt(top['share_pct'])}% плана)."
        )
    out.append("Все цифры зависят от допущений: при изменении среднего чека или частоты "
               "SOM меняется пропорционально. Проверьте допущения до защиты цифр.")
    return out


def tsv(rows, header):
    lines = ["\t".join(header)]
    for r in rows:
        lines.append("\t".join(str(r.get(h, "")) for h in header))
    return "\n".join(lines) + "\n"


def render(res):
    out = [f"# Оценка объёма рынка: {res['market']}", ""]
    out.append("| Метрика | Значение |")
    out.append("|---|---|")
    out.append(f"| TAM | {fmt(res['tam'])} ₽/год |")
    out.append(f"| SAM | {fmt(res['sam'])} ₽/год |")
    out.append(f"| SOM | {fmt(res['som'])} ₽/год |")
    out.append(f"| SOM в месяц | {fmt(res['som_month'])} ₽ |")
    out.append("")
    out.append("## Таблица расчёта")
    out.append("")
    out.append("| Шаг | Метрика | Формула | Значение | Ед. |")
    out.append("|---|---|---|---|---|")
    for c in res["calc"]:
        out.append(f"| {c['step']} | {c['metric']} | `{c['formula']}` | {fmt(c['value'], 2)} | {c['unit']} |")
    if res["channels"]:
        out.append("")
        out.append("## Разбивка по каналам")
        out.append("")
        out.append("| Канал | Доля % | SOM ₽/год | SOM ₽/мес | Клиентов |")
        out.append("|---|---|---|---|---|")
        for c in res["channels"]:
            out.append(f"| {c['channel']} | {fmt(c['share_pct'])} | {fmt(c['som'])} | "
                       f"{fmt(c['som_month'])} | {fmt(c['clients_needed'])} |")
    out.append("")
    out.append("## Допущения")
    out.append("")
    out.append("| Параметр | Значение | Комментарий |")
    out.append("|---|---|---|")
    for a in res["assumptions"]:
        out.append(f"| {a['key']} | {fmt(a['value'], 2)} | {a['comment']} |")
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
        "sizing.tsv": tsv(res["calc"], ["step", "metric", "formula", "value", "unit"]),
        "channels.tsv": tsv(res["channels"], ["channel", "share_pct", "som", "som_month", "clients_needed"]),
        "months.tsv": tsv(res["months"], ["month", "plan", "cumulative"]),
        "assumptions.tsv": tsv(res["assumptions"], ["key", "value", "comment"]),
        "report.md": render(res),
    }
    for name, content in files.items():
        (d / name).write_text(content, encoding="utf-8")
    return d, list(files)


def demo_input():
    return {
        "market": "сегмент услуг для среднего бизнеса",
        "clients_total": 120000,
        "clients_reachable": 45000,
        "avg_check": 85000,
        "frequency": 1.4,
        "target_share_pct": 3.0,
        "horizon_months": 12,
        "channels": [{"name": "site", "share_pct": 55}, {"name": "partners", "share_pct": 30},
                     {"name": "direct", "share_pct": 15}],
    }


def _self_test():
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    check("num с запятой", abs(num("1 234,5") - 1234.5) < 1e-6)
    check("каналы из строки", len(parse_channels("site:60;retail:40")) == 2)
    check("доля канала разобрана", abs(parse_channels("site:60;retail:40")[0]["share_pct"] - 60.0) < 1e-9)
    check("json-каналы", len(parse_channels([{"name": "a", "share_pct": 10}])) == 1)

    d = normalize(demo_input())
    res = compute(d)
    check("TAM > SAM", res["tam"] > res["sam"])
    check("SAM > SOM", res["sam"] > res["som"])
    check("SOM за месяц = год/12", abs(res["som_month"] - res["som"] / 12.0) < 0.01)
    check("шагов расчёта 6", len(res["calc"]) == 6)
    check("каналы посчитаны", len(res["channels"]) == 3)
    check("доли каналов дают 100%", abs(sum(c["share_pct"] for c in res["channels"]) - 100.0) < 0.1)
    check("месяцев = горизонт", len(res["months"]) == 12)
    check("накопление растёт", res["months"][-1]["cumulative"] > res["months"][0]["cumulative"])
    check("выводы есть", len(conclusions(res)) >= 4)
    check("tsv с заголовком", "metric" in tsv(res["calc"], ["step", "metric", "formula", "value", "unit"]))
    check("достижимость посчитана", res["calc"][5]["value"] > 0)

    bad = dict(demo_input())
    bad["clients_reachable"] = 999999
    check("достижимый пул не больше общего", normalize(bad)["clients_reachable"] == normalize(bad)["clients_total"])
    check("пустой вход не падает", compute(normalize({"market": "x"}))["som"] == 0.0)

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="tam-sam-som-calculator — оценка объёма рынка TAM/SAM/SOM")
    ap.add_argument("--input", "-i", help="JSON или CSV с параметрами рынка")
    ap.add_argument("--out", "-o", help="папка для TSV-таблиц и отчёта")
    ap.add_argument("--json", action="store_true", help="вывести результат в JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    ap.add_argument("--self-test", action="store_true", help="самопроверка")
    args = ap.parse_args(argv)

    if args.self_test:
        return _self_test()
    if args.demo:
        res = compute(normalize(demo_input()))
    else:
        if not args.input:
            ap.print_help()
            return 1
        try:
            d = load(args.input)
        except (FileNotFoundError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
        res = compute(d)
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
