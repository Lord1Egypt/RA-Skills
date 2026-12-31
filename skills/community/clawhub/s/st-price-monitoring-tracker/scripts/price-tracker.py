#!/usr/bin/env python3
"""Мониторинг цен: список ссылок, проверка, таблица «было/стало/изменение %», выгрузка CSV.

Использование:
    python3 track_prices.py --links links.json [--data prices.json] [--out DIR] [--demo]
    python3 track_prices.py --links links.json --check      # проверить цены сейчас

Формат links.json: [{"id":"obj1","url":"https://...","name":"Объект","currency":"₽"}]
Цены хранятся в prices.json рядом: {"obj1": {"price": 100, "ts": "2026-12-29"}}
Сеть используется только по явному флагу --check; режим --demo полностью оффлайн.
"""
from __future__ import annotations
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))

import argparse
import csv
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

PRICE_RE = re.compile(r"(\d[\d\s ]{2,})\s*(₽|руб|р\.|USD|EUR|\$)?", re.I)
DEMO_LINKS = [
    {"id": "obj-a", "name": "Объект А", "url": "https://example.com/a", "currency": "₽"},
    {"id": "obj-b", "name": "Объект Б", "url": "https://example.com/b", "currency": "₽"},
    {"id": "obj-c", "name": "Объект В", "url": "https://example.com/c", "currency": "₽"},
]
DEMO_PRICES = {
    "obj-a": {"price": 8_900_000, "last_price": 8_400_000, "ts": "2026-12-29",
              "history": [{"price": 8_900_000, "ts": "2026-12-01"}]},
    "obj-b": {"price": 5_400_000, "last_price": 5_400_000, "ts": "2026-12-29",
              "history": [{"price": 5_400_000, "ts": "2026-12-01"}]},
    "obj-c": {"price": 3_150_000, "last_price": 2_650_000, "ts": "2026-12-29",
              "history": [{"price": 3_150_000, "ts": "2026-12-01"}]},
}


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def fetch_price(url: str) -> float | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 price-monitoring-tracker/0.1"})
        with urllib.request.urlopen(req, timeout=15) as r:
            html = r.read(400_000).decode("utf-8", "ignore")
    except Exception:  # noqa: BLE001
        return None
    best = None
    for m in PRICE_RE.finditer(html):
        raw = re.sub(r"[\s ]", "", m.group(1))
        try:
            val = float(raw)
        except ValueError:
            continue
        if val < 100:
            continue
        if best is None or val > best:
            best = val
    return best


def load_json(path: str, default):
    if not path:
        return default
    p = Path(path).expanduser()
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return default


def build_rows(links, prices):
    rows = []
    for l in links:
        lid = l.get("id") or l.get("url")
        cur = prices.get(lid) or {}
        old = cur.get("price")
        new = cur.get("last_price", old)
        change = None
        if old and new and old != new:
            change = round((new - old) / old * 100, 2)
        rows.append({
            "id": lid,
            "название": l.get("name") or lid,
            "url": l.get("url", ""),
            "валюта": l.get("currency", "₽"),
            "было": old,
            "стало": new,
            "изменение_процентов": change,
            "дата": cur.get("ts", ""),
            "история": len(cur.get("history", [])),
        })
    return rows


def to_markdown(rows) -> str:
    lines = ["# Мониторинг цен", "",
             "| Название | Было | Стало | Изменение | Дата |",
             "|---|---|---|---|---|"]
    for r in rows:
        ch = "—" if r["изменение_процентов"] is None else ("%+d%%" % r["изменение_процентов"])
        lines.append("| %s | %s | %s | %s | %s |" % (
            r["название"],
            "%s %s" % (r["было"], r["валюта"]) if r["было"] is not None else "—",
            "%s %s" % (r["стало"], r["валюта"]) if r["стало"] is not None else "—",
            ch, r["дата"] or "—"))
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Мониторинг цен")
    ap.add_argument("--links", default="", help="JSON со списком ссылок")
    ap.add_argument("--data", default="prices.json", help="файл с текущими ценами")
    ap.add_argument("--out", default="", help="каталог для выгрузки CSV")
    ap.add_argument("--check", action="store_true", help="проверить цены по ссылкам сейчас")
    ap.add_argument("--demo", action="store_true", help="оффлайн-пример")
    args = ap.parse_args(argv)

    links = load_json(args.links, DEMO_LINKS if (args.demo or not args.links) else [])
    if not links:
        print("Список ссылок пуст. Укажите --links или --demo.", flush=True)
        return 2
    prices = load_json(args.data, DEMO_PRICES if args.demo else {})

    if args.check and not args.demo:
        for l in links:
            lid = l.get("id") or l.get("url")
            val = fetch_price(l.get("url", ""))
            cur = prices.setdefault(lid, {"price": None, "ts": "", "history": []})
            if val is None:
                print("не удалось получить цену: %s" % lid, flush=True)
                continue
            old = cur.get("price")
            cur.setdefault("history", []).append({"price": old, "ts": cur.get("ts", "")})
            cur["price"] = val
            cur["last_price"] = val
            cur["ts"] = now_iso()
            print("%s -> %s" % (lid, val), flush=True)
        Path(args.data).write_text(json.dumps(prices, ensure_ascii=False, indent=2), encoding="utf-8")

    rows = build_rows(links, prices)
    if args.out:
        outdir = Path(args.out).expanduser()
    elif args.demo:
        import tempfile
        outdir = Path(tempfile.mkdtemp(prefix="price-monitoring-tracker-demo-"))
    else:
        outdir = Path.cwd()
    outdir.mkdir(parents=True, exist_ok=True)
    csv_path = outdir / "prices.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow(r)

    print(to_markdown(rows))
    print("\nCSV: %s" % (csv_path.name if args.demo else csv_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
