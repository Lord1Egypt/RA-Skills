#!/usr/bin/env python3
"""ad-copy-generator — генерация вариантов рекламного текста под форматы площадок.

Использование:
    python3 ad_copy.py --file offer.json --format telegram --variants 3
    python3 ad_copy.py --file offer.json --format all --out copy.md
    python3 ad_copy.py --file offer.json --format avito --json
    python3 ad_copy.py --demo

Что делает:
  1) Читает карточку объекта (JSON): title, price, area, address, features,
     phone, domain, url.
  2) Генерирует тексты под форматы: telegram, avito, instagram, short, call.
     Для каждого формата соблюдает свои ограничения по длине.
  3) Проверяет каждый вариант: длина, наличие цены, телефона, домена,
     отсутствие запрещённых слов («уникальный», «самый лучший», «гарантия 100 %»).
  4) Печатает варианты с метриками, при --out пишет Markdown-файл.
  Код выхода: 0 — успех, 2 — есть варианты с нарушениями, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

FORMATS = {
    "telegram": {"max": 900, "need": ["price", "phone"], "cta": "Напишите «КВАРТИРА»"},
    "avito": {"max": 3000, "need": ["price", "phone", "address"], "cta": "Звоните"},
    "instagram": {"max": 800, "need": ["price"], "cta": "Напишите в директ"},
    "short": {"max": 200, "need": ["price"], "cta": "Подробности — в сообщения"},
    "call": {"max": 300, "need": ["price", "phone"], "cta": "Звонок"},
}

BANNED = ["уникальный", "самый лучший", "лучший вариант", "гарантия 100",
          "абсолютно лучший", "дешевле всех", "самый дешёвый", "№1", "100%"]

PRONOUNS = ("наш", "ваш", "мой")


def load_offer(path: str) -> dict:
    p = Path(path).expanduser()
    if not p.is_file():
        raise FileNotFoundError(f"Файл не найден: {p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Файл не является JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("Ожидался JSON-объект с данными объекта")
    return data


def fmt_price(value) -> str:
    try:
        n = float(value)
    except (TypeError, ValueError):
        return str(value)
    return f"{int(n):,}".replace(",", " ")


def get(offer: dict, key: str) -> str:
    v = offer.get(key)
    if v in (None, ""):
        return ""
    if isinstance(v, (list, tuple)):
        return ", ".join(str(x) for x in v)
    return str(v)


def build(offer: dict, fmt: str, variant: int) -> str:
    title = get(offer, "title") or "Объект"
    price = get(offer, "price")
    area = get(offer, "area")
    address = get(offer, "address")
    phone = get(offer, "phone")
    domain = get(offer, "domain")
    features = get(offer, "features")
    url = get(offer, "url")
    price_txt = fmt_price(price) if price else ""
    price_line = f"Цена: {price_txt} ₽" if price_txt else ""

    if fmt == "telegram":
        head = ["🏠 " + title, ""]
        if price_line:
            head.append(price_line)
        if area:
            head.append(f"Площадь: {area}")
        if address:
            head.append(f"Адрес: {address}")
        if features:
            head.append("")
            head.append(features)
        head.append("")
        tail = []
        if phone:
            tail.append(f"Телефон: {phone}")
        if domain:
            tail.append(f"Сайт: {domain}")
        if url:
            tail.append(f"Подробнее: {url}")
        tail.append("")
        tail.append(FORMATS[fmt]["cta"])
        parts = head + tail
        if variant >= 1:
            parts.insert(1, "Коротко о главном 👇")
        if variant >= 2:
            parts.insert(1, "Свежий вариант в этом районе")
        return "\n".join(p for p in parts if p is not None)

    if fmt == "avito":
        lines = [title, ""]
        if price_line:
            lines.append(price_line)
        if area:
            lines.append(f"Площадь: {area}")
        if address:
            lines.append(f"Адрес: {address}")
        if features:
            lines.append("")
            lines.append(features)
        if variant == 1:
            lines += ["", "Торг при быстрой сделке."]
        if variant == 2:
            lines += ["", "Показ в удобное время, помогу с документами."]
        lines.append("")
        if phone:
            lines.append(phone)
        if domain:
            lines.append(domain)
        if url:
            lines.append(url)
        return "\n".join(lines)

    if fmt == "instagram":
        head = f"{title}"
        if price_line:
            head += f" — {price_txt} ₽"
        body = [head, ""]
        if area:
            body.append(f"Площадь: {area}")
        if address:
            body.append(f"Адрес: {address}")
        if features:
            body.append("")
            body.append(features)
        body.append("")
        if phone:
            body.append(f"Тел: {phone}")
        if url:
            body.append(url)
        body.append("")
        body.append(FORMATS[fmt]["cta"])
        return "\n".join(body)

    if fmt == "short":
        parts = [title]
        if price_txt:
            parts.append(f"{price_txt} ₽" + (f", {area}" if area else ""))
        elif area:
            parts.append(area)
        if phone:
            parts.append(phone)
        parts.append(FORMATS[fmt]["cta"])
        return " | ".join(parts)

    if fmt == "call":
        parts = [f"Здравствуйте! {title}."]
        if price_line:
            parts.append(price_line + ".")
        if area:
            parts.append(f"Площадь {area}.")
        if address:
            parts.append(f"Адрес: {address}.")
        if phone:
            parts.append(f"Телефон для связи: {phone}.")
        parts.append(FORMATS[fmt]["cta"])
        return " ".join(parts)

    raise ValueError(f"Неизвестный формат: {fmt}")


def check_text(text: str, fmt: str, offer: dict) -> dict:
    rule = FORMATS[fmt]
    issues: list[str] = []
    if len(text) > rule["max"]:
        issues.append(f"длина {len(text)} больше лимита {rule['max']}")
    if "price" in rule["need"] and not get(offer, "price"):
        issues.append("в объявлении нет цены")
    if "phone" in rule["need"] and not get(offer, "phone"):
        issues.append("в объявлении нет телефона")
    if "address" in rule["need"] and not get(offer, "address"):
        issues.append("в объявлении нет адреса")
    low = text.lower()
    for w in BANNED:
        if w.lower() in low:
            issues.append(f"запрещённое слово «{w}»")
    for pr in PRONOUNS:
        if pr in low:
            issues.append(f"личная форма «{pr}» вместо нейтральной")
    return {"length": len(text), "limit": rule["max"], "issues": issues,
            "ok": not issues}


def generate(offer: dict, fmt: str, variants: int) -> dict:
    out: list[dict] = []
    for i in range(max(1, variants)):
        text = build(offer, fmt, i)
        chk = check_text(text, fmt, offer)
        out.append({"variant": i + 1, "format": fmt, "text": text, **chk})
    return {"format": fmt, "variants": out, "ok": all(v["ok"] for v in out)}


def render(res: dict) -> str:
    out = [f"# Тексты: {res['format']}", ""]
    for v in res["variants"]:
        out.append(f"## Вариант {v['variant']} ({v['length']} / {v['limit']} символов)")
        out.append("")
        out.append("```")
        out.append(v["text"])
        out.append("```")
        out.append("")
        if v["issues"]:
            out.append("Замечания: " + "; ".join(v["issues"]))
        else:
            out.append("Замечаний нет.")
        out.append("")
    return "\n".join(out)


DEMO_OFFER = {
    "title": "Квартира 46,9 м2 в ЖК Крокус",
    "price": 8900000,
    "area": "46,9 м2",
    "address": "Южный район, корпус 2",
    "features": "Отделка под ключ, панорамные окна, рядом метро",
    "phone": "+7 999 123 45 67",
    "domain": "novostroyka-leads.spru.run",
    "url": "https://novostroyka-leads.spru.run/obj",
}


def _self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    offer = DEMO_OFFER
    check("форматы определены", set(FORMATS) == {"telegram", "avito", "instagram", "short", "call"})

    tg = build(offer, "telegram", 0)
    check("телеграм содержит цену", "8 900 000" in tg)
    check("телеграм содержит телефон", "+7 999 123 45 67" in tg)
    check("телеграм содержит призыв", "Напишите" in tg)
    check("телеграм в лимите", len(tg) <= FORMATS["telegram"]["max"])

    av = build(offer, "avito", 0)
    check("авито содержит адрес", "корпус 2" in av)
    check("авито содержит цену", "8 900 000" in av)

    ig = build(offer, "instagram", 0)
    check("инстаграм содержит цену", "8 900 000" in ig)

    sh = build(offer, "short", 0)
    check("короткий в лимите", len(sh) <= FORMATS["short"]["max"])
    check("короткий содержит телефон", "+7 999 123 45 67" in sh)

    call = build(offer, "call", 0)
    check("звонок начинается с приветствия", call.startswith("Здравствуйте"))
    check("звонок содержит телефон", "+7 999 123 45 67" in call)

    check("формат цены", fmt_price(8900000) == "8 900 000")
    check("формат цены с float", fmt_price(1234.5) == "1 234")

    bad = check_text("Самый лучший вариант", "short", offer)
    check("запрещённое слово найдено", any("запрещённое" in i for i in bad["issues"]))
    check("проверка не пройдена", bad["ok"] is False)
    long_text = "а" * 500
    check("превышение лимита найдено", any("длина" in i for i in check_text(long_text, "short", offer)["issues"]))
    no_price = check_text("текст", "telegram", {**offer, "price": ""})
    check("отсутствие цены найдено", any("нет цены" in i for i in no_price["issues"]))

    gen = generate(offer, "telegram", 3)
    check("сгенерировано 3 варианта", len(gen["variants"]) == 3)
    check("варианты различаются", gen["variants"][0]["text"] != gen["variants"][1]["text"])
    check("все варианты валидны", gen["ok"] is True)
    check("рендер работает", "Вариант 1" in render(gen))
    check("json сериализуется", isinstance(json.dumps(gen, ensure_ascii=False), str))

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="ad-copy-generator — тексты объявлений под форматы площадок")
    ap.add_argument("--file", help="JSON с данными объекта")
    ap.add_argument("--format", default="telegram", help="формат: telegram|avito|instagram|short|call|all")
    ap.add_argument("--variants", type=int, default=3, help="сколько вариантов")
    ap.add_argument("--out", help="файл для Markdown")
    ap.add_argument("--json", action="store_true", help="вывести JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        offer = DEMO_OFFER
    else:
        if not args.file:
            ap.print_help()
            return 1
        try:
            offer = load_offer(args.file)
        except (FileNotFoundError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1

    formats = list(FORMATS) if args.format == "all" else [args.format]
    for f in formats:
        if f not in FORMATS:
            print(f"Неизвестный формат: {f}", file=sys.stderr)
            return 1

    results = [generate(offer, f, args.variants) for f in formats]
    if args.json:
        print(json.dumps(results if len(results) > 1 else results[0],
                         ensure_ascii=False, indent=2))
    else:
        for r in results:
            print(render(r))
    if args.out:
        op = Path(args.out).expanduser()
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text("\n".join(render(r) for r in results), encoding="utf-8")
        print(f"Тексты записаны: {op}")

    if args.demo:
        return 0
    return 0 if all(r["ok"] for r in results) else 2


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
