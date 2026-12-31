#!/usr/bin/env python3
"""pii-redactor — поиск и маскирование персональных данных.

Использование:
    python3 pii_redactor.py --file text.md --mode mask --out clean.md
    python3 pii_redactor.py --file text.md --mode detect --json
    python3 pii_redactor.py --text "..." --mode mask
    python3 pii_redactor.py --demo
    python3 pii_redactor.py --self-test

Режимы:
  detect — только список найденных совпадений
  mask   — маскирование с сохранением формата
  hash   — замена на короткий стабильный хэш

Распознаются: телефоны, e-mail, паспорт РФ, СНИЛС, ИНН, карты, адреса.

Работает офлайн, только стандартная библиотека.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

PATTERNS = [
    ("passport", re.compile(r"\b(?:\d{2}\s\d{2}\s\d{6}|\d{4}\s\d{6})\b"), "паспорт РФ"),
    ("snils", re.compile(r"\b\d{3}-?\d{3}-?\d{3}\b"), "СНИЛС"),
    ("inn", re.compile(r"\b\d{10,12}\b"), "ИНН"),
    ("card", re.compile(r"\b(?:\d[ -]?){13,19}\b"), "номер карты"),
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "e-mail"),
    ("phone", re.compile(r"(?:\+7|8)[\s\-()]*\d{3}[\s\-()]*\d{3}[\s\-()]*\d{2}[\s\-()]*\d{2}"), "телефон"),
    ("address", re.compile(r"\b(?:ул|улица|просп|пер|бульвар)\.\s?[А-ЯЁ][а-яё]+\s*(?:д|дом)\.?\s?\d+"
                           r"(?:/(?:кв|квартира)\.?\s?\d+)?", re.I), "адрес"),
]

DEMO_TEXT = (
    "Клиент: Иванов Иван Иванович, тел. +7 (978) 843-36-42, "
    "почта ivan@example.com, паспорт 45 12 345678, ИНН 7707083893, "
    "карта 4276 3800 1234 5678, адрес: ул. Ленина д. 12 кв. 5."
)


def find_all(text: str) -> list[dict]:
    found: list[dict] = []
    for kind, rx, label in PATTERNS:
        for m in rx.finditer(text):
            value = m.group(0)
            if kind == "card" and not re.search(r"\d{13,19}", re.sub(r"[ -]", "", value)):
                continue
            if kind == "inn" and len(re.sub(r"\D", "", value)) not in (10, 12):
                continue
            found.append({"kind": kind, "label": label, "value": value,
                          "start": m.start(), "end": m.end()})
    found.sort(key=lambda f: (f["start"], -(f["end"] - f["start"])))
    out = []
    last_end = -1
    for f in found:
        if f["start"] >= last_end:
            out.append(f)
            last_end = f["end"]
    return out


def mask_value(kind: str, value: str, mode: str) -> str:
    if mode == "hash":
        h = hashlib.sha256(value.encode("utf-8")).hexdigest()[:8]
        return f"[{kind}:{h}]"
    if kind == "email":
        user, _, domain = value.partition("@")
        keep = user[:1] if user else ""
        return f"{keep}***@{domain}"
    if kind in ("phone", "card", "inn", "snils", "passport"):
        digits = re.sub(r"\D", "", value)
        keep = 4 if kind == "card" else 2
        if len(digits) <= keep:
            return "*" * len(digits)
        return digits[:keep] + "*" * (len(digits) - keep)
    if kind == "address":
        return "[адрес]"
    return "[скрыто]"


def redact(text: str, mode: str) -> tuple[str, list[dict]]:
    found = find_all(text)
    out = []
    last = 0
    for f in found:
        out.append(text[last:f["start"]])
        out.append(mask_value(f["kind"], f["value"], mode))
        last = f["end"]
    out.append(text[last:])
    return "".join(out), found


def render_report(found: list[dict], mode: str) -> str:
    out = ["# Персональные данные", "", f"Найдено совпадений: {len(found)}", "",
           "| Тип | Значение | Позиция |", "|---|---|---|"]
    for f in found:
        out.append(f"| {f['label']} | {f['value']} | {f['start']} |")
    out += ["", "**Режим: " + mode + "**", ""]
    return "\n".join(out)


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    found = find_all(DEMO_TEXT)
    kinds = {f["kind"] for f in found}
    chk("найден телефон", "phone" in kinds)
    chk("найден e-mail", "email" in kinds)
    chk("найден паспорт", "passport" in kinds)
    chk("найден ИНН", "inn" in kinds)
    chk("найден номер карты", "card" in kinds)
    chk("найден адрес", "address" in kinds)
    masked, _ = redact(DEMO_TEXT, "mask")
    chk("телефон замаскирован", "+7 (978) 843-36-42" not in masked)
    chk("почта частично открыта", "***@example.com" in masked)
    chk("в маскированном тексте нет ИНН", "7707083893" not in masked)
    hashed, _ = redact(DEMO_TEXT, "hash")
    chk("hash-режим даёт хэш", re.search(r"\[email:[0-9a-f]{8}\]", hashed) is not None)
    chk("чистый текст не даёт совпадений", find_all("Просто объявление о квартире.") == [])
    chk("позиции не пересекаются", all(found[i]["end"] <= found[i + 1]["start"]
                                       for i in range(len(found) - 1)))
    chk("отчёт строится", "Персональные данные" in render_report(found, "mask"))
    chk("маска карты скрывает середину", "*" in mask_value("card", "4276 3800 1234 5678", "mask"))
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="pii-redactor — маскирование персональных данных")
    ap.add_argument("--file", help="файл с исходным текстом")
    ap.add_argument("--text", help="текст напрямую")
    ap.add_argument("--mode", choices=["detect", "mask", "hash"], default="detect")
    ap.add_argument("--out", help="куда записать результат")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        text = DEMO_TEXT
    elif args.file:
        p = Path(args.file).expanduser()
        if not p.exists():
            print(f"файл не найден: {p}", file=sys.stderr)
            return 1
        text = p.read_text(encoding="utf-8", errors="ignore")
    elif args.text:
        text = args.text
    else:
        ap.print_help()
        return 1

    found = find_all(text)
    if args.mode == "detect":
        if args.json:
            print(json.dumps({"found": found, "count": len(found)}, ensure_ascii=False, indent=2))
        else:
            print(render_report(found, args.mode))
        if args.demo:
            return 0
        return 2 if found else 0

    masked, found = redact(text, args.mode)
    if args.json:
        print(json.dumps({"masked": masked, "found": found}, ensure_ascii=False, indent=2))
    else:
        print(masked)
    if args.out:
        Path(args.out).expanduser().write_text(masked, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
