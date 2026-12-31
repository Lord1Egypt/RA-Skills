#!/usr/bin/env python3
"""trust-signal-auditor — сверка фактов текста с источниками и чек-лист готовности к отправке.

Использование:
    python3 trust_check.py --text draft.md --sources obj.txt price.json --out report/
    python3 trust_check.py --text draft.md --sources src.md          # текстовый отчёт
    python3 trust_check.py --checklist --photos 21 --text draft.md  # только чек-лист
    python3 trust_check.py --demo

Что делает:
  1) Достаёт из текста проверяемые утверждения: цены, площади, проценты, даты,
     телефоны и адреса (URL).
  2) Ищет каждое утверждение в исходных файлах (txt, md, csv, json, html):
     - «совпало»   — значение найдено в источнике;
     - «расхождение» — в источнике есть другое значение той же величины (риск);
     - «нет в источнике» — подтверждения не найдено;
     - «телефон/URL» — проверяется наличие в источнике.
  3) Печатает отчёт и JSON; при расхождениях код выхода 2.
  4) --checklist: проверка готовности объявления/поста к отправке
     (число фото, контакты в описании, чужие ссылки, наличие вывода).

Работает офлайн, без сети и внешних API.
"""
from __future__ import annotations
import sys as _sys
if "--self-test" in _sys.argv:
    import os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from _selftest import run_self_test
    raise SystemExit(run_self_test(__file__))

import argparse
import json
import re
import sys
from pathlib import Path

UNITS = {
    "₽": "price", "руб": "price", "р.": "price", "рублей": "price",
    "м²": "area", "м2": "area", "кв.м": "area", "кв м": "area",
    "%": "percent", "лет": "years",
}

MONEY_RE = re.compile(
    r"(?<![\w.])(?P<num>\d{1,3}(?:[ \u00a0.,]\d{3})+(?:[.,]\d+)?|"
    r"\d+(?:[.,]\d+)?)\s*(?P<unit>млн|тыс|₽|рублей|руб|р\.|м²|м2|кв\.?\s?м|%|лет)(?![а-яa-z])",
    re.I,
)
PHONE_RE = re.compile(r"(?:\+7|8)[\s\-()]*\d{3}[\s\-()]*\d{3}[\s\-()]*\d{2}[\s\-()]*\d{2}")
URL_RE = re.compile(r"https?://[^\s<>\"')]+")
DATE_RE = re.compile(r"\b\d{1,2}[./]\d{1,2}[./]\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b")

MULT = {"млн": 1_000_000, "тыс": 1_000}


def unit_kind(unit: str) -> str:
    u = unit.lower().replace(" ", "")
    if u in ("млн", "тыс"):
        return "price"
    for k, v in UNITS.items():
        if u == k.replace(" ", "").lower():
            return v
    return "other"


def to_number(raw: str, unit: str) -> float | None:
    s = re.sub(r"[\s\u00a0]", "", raw).replace(",", ".")
    if "." in s and s.count(".") > 1:
        s = s.replace(".", "")
    try:
        val = float(s)
    except ValueError:
        return None
    mul = MULT.get(unit.lower(), 1)
    return val * mul


def norm_num(val: float) -> list[float]:
    """Возможные представления числа: как есть, в тысячах, в миллионах, округлённое."""
    out = {round(val, 2)}
    if val >= 1000:
        out.add(round(val / 1000, 2))
        out.add(round(val / 1_000_000, 4))
    out.add(round(val, 0))
    out.add(round(val, 1))
    if val > 0:
        out.add(round(val * 100, 0))
    return sorted(out)


def numbers_in(text: str, kind: str | None = None) -> list[float]:
    found: list[float] = []
    for m in MONEY_RE.finditer(text):
        k = unit_kind(m.group("unit"))
        if kind and k != kind:
            continue
        v = to_number(m.group("num"), m.group("unit"))
        if v is not None:
            found.append(v)
    return found


def load_text(path: Path) -> str:
    try:
        raw = path.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""
    if path.suffix.lower() in (".json",):
        try:
            return json.dumps(json.loads(raw), ensure_ascii=False)
        except Exception:
            return raw
    return raw


def collect_sources(paths: list[str]) -> tuple[str, list[str]]:
    chunks: list[str] = []
    names: list[str] = []
    for p in paths:
        path = Path(p).expanduser()
        if not path.exists():
            names.append(f"{p} (нет файла)")
            continue
        if path.is_dir():
            for f in sorted(path.rglob("*")):
                if f.is_file() and f.suffix.lower() in (".txt", ".md", ".csv", ".json", ".html"):
                    chunks.append(load_text(f))
                    names.append(str(f))
        else:
            chunks.append(load_text(path))
            names.append(str(path))
    return "\n".join(chunks), names


def claim_status(value: float, kind: str, sources: str) -> tuple[str, str]:
    """сравнить число с источниками: совпало / расхождение / нет в источнике."""
    src_nums = numbers_in(sources, kind)
    if not src_nums:
        return "нет в источнике", "в источнике нет чисел этой величины"
    target = {round(x, 2) for x in norm_num(value)}
    for s in src_nums:
        if round(s, 2) in target:
            return "совпало", f"найдено в источнике: {fmt_num(s)}"
    same_kind = [s for s in src_nums]
    if same_kind:
        best = min(same_kind, key=lambda s: abs(s - value))
        return "расхождение", f"в источнике другое значение: {fmt_num(best)}"
    return "нет в источнике", "подтверждения не найдено"


def fmt_num(v: float) -> str:
    if abs(v - round(v)) < 0.01:
        return f"{int(round(v)):,}".replace(",", " ")
    return f"{v:,.2f}".replace(",", " ").replace(".", ",")


DEMO_TEXT = """Квартира в ЖК «Крокус», Симферопольский район.
Площадь 46,9 м2, цена 8 900 000 ₽, цена за м2 189 000 ₽.
Срок сдачи — IV квартал 2026 года.
Телефон 8 (978) 843-36-42, подробности на https://example.com/obj
"""

DEMO_SOURCE = """Объект: ЖК «Крокус»
Площадь общая: 49,2 м2
Цена: 8 400 000 ₽
Цена за м2: 171 000 ₽
Срок сдачи: IV квартал 2026 года
Контакты: 8 (978) 843-36-42
Сайт: https://example.com/obj
"""


def analyze(text: str, sources: str) -> dict:
    claims: list[dict] = []
    for m in MONEY_RE.finditer(text):
        kind = unit_kind(m.group("unit"))
        val = to_number(m.group("num"), m.group("unit"))
        if val is None:
            continue
        status, note = claim_status(val, kind, sources)
        claims.append({
            "kind": kind, "value": val, "raw": m.group(0).strip(),
            "status": status, "note": note,
        })
    phones = [p.strip() for p in PHONE_RE.findall(text)]
    urls = [u.rstrip(".,;") for u in URL_RE.findall(text)]
    for ph in phones:
        digits = re.sub(r"\D", "", ph)
        found = digits and digits in re.sub(r"\D", "", sources)
        claims.append({"kind": "phone", "value": ph, "raw": ph,
                       "status": "совпало" if found else "нет в источнике",
                       "note": "телефон подтверждён источником" if found else "телефон не найден в источнике"})
    for u in urls:
        claims.append({"kind": "url", "value": u, "raw": u,
                       "status": "совпало" if u in sources else "нет в источнике",
                       "note": "ссылка есть в источнике" if u in sources else "ссылка не найдена в источнике"})
    for d in DATE_RE.findall(text):
        claims.append({"kind": "date", "value": d, "raw": d,
                       "status": "совпало" if d in sources else "нет в источнике",
                       "note": "дата подтверждена" if d in sources else "дата не найдена в источнике"})

    counts = {"совпало": 0, "расхождение": 0, "нет в источнике": 0}
    for c in claims:
        counts[c["status"]] = counts.get(c["status"], 0) + 1
    return {
        "claims": claims,
        "counts": counts,
        "ok": counts["расхождение"] == 0,
        "verdict": "можно отправлять" if counts["расхождение"] == 0 else "расхождения — исправить до отправки",
    }


def checklist(text: str, photos: int | None, links: int | None) -> list[dict]:
    items: list[dict] = []
    photos = photos if photos is not None else 0
    items.append({"item": "фотографий не меньше 20",
                  "status": "ок" if photos >= 20 else "не хватает",
                  "note": f"фото: {photos}"})
    has_phone = bool(PHONE_RE.search(text))
    items.append({"item": "в описании нет телефона (телефон — только в поле «Телефон»)",
                  "status": "ок" if not has_phone else "риск модерации",
                  "note": "телефон в описании" if has_phone else "телефона в тексте нет"})
    has_url = bool(URL_RE.search(text))
    items.append({"item": "в описании нет ссылок",
                  "status": "ок" if not has_url else "риск модерации",
                  "note": "ссылка в описании" if has_url else "ссылок нет"})
    has_nick = bool(re.search(r"[@](?!st\b)[A-Za-z_]{3,}|телеграм|telegram|whatsapp", text, re.I))
    items.append({"item": "в описании нет ников в мессенджерах",
                  "status": "ок" if not has_nick else "риск модерации",
                  "note": "ник или messenger" if has_nick else "ников нет"})
    items.append({"item": "вывод сделан (есть «звоните»/«пишите»/CTA)",
                  "status": "ок" if re.search(r"звоните|пишите|пиши в|call|whatsapp", text, re.I) else "нет призыва",
                  "note": ""})
    return items


def render_report(res: dict, src_names: list[str], items: list[dict]) -> str:
    out: list[str] = []
    out.append("# Проверка перед отправкой")
    out.append("")
    out.append(f"Источники: {', '.join(src_names) if src_names else 'не заданы'}")
    out.append("")
    out.append("## Утверждения")
    out.append("")
    out.append("| Тип | Значение | Статус | Комментарий |")
    out.append("|---|---|---|---|")
    for c in res["claims"]:
        val = fmt_num(c["value"]) if isinstance(c["value"], float) else c["value"]
        out.append(f"| {c['kind']} | {val} | {c['status']} | {c['note']} |")
    out.append("")
    out.append(f"Совпало: {res['counts']['совпало']} · Расхождение: {res['counts']['расхождение']} · "
               f"Не подтверждено: {res['counts']['нет в источнике']}")
    out.append("")
    out.append(f"**Вердикт: {res['verdict']}**")
    if items:
        out.append("")
        out.append("## Чек-лист готовности")
        out.append("")
        for it in items:
            out.append(f"- {'✅' if it['status'] == 'ок' else '⚠️'} {it['item']} — {it['note']}")
    out.append("")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="trust-signal-auditor — сверка фактов с источником и чек-лист готовности")
    ap.add_argument("--text", help="файл с проверяемым текстом")
    ap.add_argument("--sources", nargs="*", default=[], help="файлы или папки с источниками")
    ap.add_argument("--out", help="папка для отчёта (report.md, report.json)")
    ap.add_argument("--checklist", action="store_true", help="только чек-лист готовности")
    ap.add_argument("--photos", type=int, help="число фотографий для чек-листа")
    ap.add_argument("--json", action="store_true", help="вывести JSON в stdout")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        text, sources = DEMO_TEXT, DEMO_SOURCE
        src_names = ["demo-source.md"]
    else:
        if not args.text and not args.checklist:
            ap.print_help()
            return 1
        text = Path(args.text).expanduser().read_text(encoding="utf-8", errors="ignore") if args.text else ""
        sources, src_names = collect_sources(args.sources)

    res = analyze(text, sources)
    items = checklist(text, args.photos, None)
    if args.json:
        print(json.dumps({"analysis": res, "checklist": items}, ensure_ascii=False, indent=2))
    else:
        print(render_report(res, src_names, items))

    if args.out:
        outdir = Path(args.out).expanduser()
        outdir.mkdir(parents=True, exist_ok=True)
        (outdir / "report.md").write_text(render_report(res, src_names, items), encoding="utf-8")
        (outdir / "report.json").write_text(
            json.dumps({"analysis": res, "checklist": items}, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.demo:
        return 0
    return 0 if res["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
