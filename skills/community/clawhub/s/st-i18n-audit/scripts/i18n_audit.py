#!/usr/bin/env python3
"""i18n-audit — проверка локализации: смешение языков, незакрытые строки,
неверная локаль, форматирование дат и чисел по локали.

Использование:
    python3 i18n_audit.py --file page.html --locale ru
    python3 i18n_audit.py --file page.html --locale ru --json
    python3 i18n_audit.py --demo
    python3 i18n_audit.py --self-test

Настройки локалей лежат в locales.json рядом со скриптом (правила вынесены
из кода в конфиг), поэтому добавление языка не требует правки программы.
Работает офлайн, только стандартная библиотека Python 3.12.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "locales.json"

DEFAULT_LOCALES = {
    "ru": {
        "date_order": "DMY",
        "decimal_sep": ",",
        "group_sep": " ",
        "currency": "RUB",
        "currency_after": False,
        "months_genitive": True,
    },
    "en": {
        "date_order": "MDY",
        "decimal_sep": ".",
        "group_sep": ",",
        "currency": "USD",
        "currency_after": True,
        "months_genitive": False,
    },
}

CYRILLIC_RE = re.compile(r"[а-яёА-ЯЁ]")
LATIN_RE = re.compile(r"[a-zA-Z]")
DIGIT_RE = re.compile(r"\d")
# Слова, которые в русском тексте нормально остаются латиницей.
LATIN_ALLOWED = {
    "s.t", "st", "ok", "api", "url", "http", "https", "json", "xml", "html",
    "css", "js", "sdk", "id", "ip", "sms", "email", "pdf", "excel", "qr",
    "iphone", "android", "windows", "linux", "macos", "telegram", "whatsapp",
    "max", "avito", "domclick", "spru", "run", "ru", "en", "seo", "ux", "ui",
}

KEY_RE = re.compile(r"(?:data-i18n(?:-[a-z-]+)?|i18n(?:-key)?|aria-label)\s*=\s*[\"']([^\"']+)[\"']")
PLACEHOLDER_RE = re.compile(r"\{[a-zA-Z_][a-zA-Z0-9_]*\}")
TAG_RE = re.compile(r"<[^>]+>")


def load_config(path: Path | None = None) -> dict:
    p = Path(path) if path else CONFIG_PATH
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return json.loads(json.dumps(DEFAULT_LOCALES))
        merged = json.loads(json.dumps(DEFAULT_LOCALES))
        merged.update(data or {})
        return merged
    return json.loads(json.dumps(DEFAULT_LOCALES))


def strip_tags(text: str) -> str:
    return TAG_RE.sub(" ", text)


def visible_chunks(text: str) -> list[str]:
    """Видимые текстовые куски: без тегов, без атрибутов."""
    without_tags = re.sub(r"<[^>]+>", "\n", text)
    parts = []
    for line in without_tags.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith(("<!--", "//", "/*")):
            continue
        if line.startswith(("href=", "src=", "id=", "class=", "rel=", "type=")):
            continue
        parts.append(line)
    return parts


def detect_language(text: str) -> str:
    cyr = len(CYRILLIC_RE.findall(text))
    lat = len(LATIN_RE.findall(text))
    if cyr == 0 and lat == 0:
        return "neutral"
    if cyr == 0:
        return "latin"
    if lat == 0:
        return "cyrillic"
    # сравниваем доли гласных: в русском гласных ~40% букв, в латинице ~40%
    lat_vowels = len(re.findall(r"[aeiouAEIOU]", text))
    cyr_vowels = len(re.findall(r"[аеёиоуыэюяАЕЁИОУЫЭЮЯ]", text))
    if lat_vowels and cyr_vowels and lat_vowels >= cyr_vowels:
        return "mixed-latin"
    return "mixed-cyrillic"


def mixed_candidates(text: str) -> list[str]:
    """Слова латиницей, которые не входят в список допустимых."""
    out = []
    for word in re.findall(r"[A-Za-z][A-Za-z0-9._-]*", text):
        low = word.lower().strip("._-")
        if not low or low in LATIN_ALLOWED:
            continue
        out.append(word)
    return out


def find_unclosed_strings(text: str) -> list[str]:
    """Незакрытые строковые литералы в разметке/коде."""
    issues = []
    for i, line in enumerate(text.splitlines(), 1):
        # грубая эвристика: нечётное число одинарных кавычек
        if line.count("'") % 2 == 1 and '"' not in line:
            issues.append(f"строка {i}: нечётное число одинарных кавычек")
        if line.count('"') % 2 == 1 and "'" not in line:
            issues.append(f"строка {i}: нечётное число двойных кавычек")
    return issues


def find_keys(text: str) -> list[str]:
    seen = []
    for m in KEY_RE.finditer(text):
        key = m.group(1).strip()
        if key and key not in seen:
            seen.append(key)
    return seen


def check_placeholders(text: str) -> list[str]:
    """Плейсхолдеры в разметке без подставленных значений."""
    issues = []
    for line in text.splitlines():
        if PLACEHOLDER_RE.search(line) and "{" in line and "}" in line:
            if "{" + "}" in line:
                continue
    for m in re.finditer(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}", text):
        issues.append(m.group(1))
    return issues


def check_date_format(text: str, locale: str, conf: dict) -> list[str]:
    """Даты в формате, не соответствующем локали."""
    issues = []
    rules = conf.get(locale) or {}
    order = rules.get("date_order", "DMY")
    # 01.02.2024 / 2024-02-01 / 01/02/2024
    for m in re.finditer(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b", text):
        a, b = int(m.group(1)), int(m.group(2))
        if a > 12 and b <= 12:
            found, ambiguous = "DMY", False
        elif b > 12 and a <= 12:
            found, ambiguous = "MDY", False
        else:
            found, ambiguous = "MDY", True
        if ambiguous:
            issues.append(f"дата {m.group(0)}: неоднозначный порядок, "
                          f"локаль {locale} требует {order}")
        elif found != order:
            issues.append(f"дата {m.group(0)}: порядок {found}, а локаль {locale} требует {order}")
    return issues


def check_number_format(text: str, locale: str, conf: dict) -> list[str]:
    """Числа с разделителями не по локали."""
    issues = []
    rules = conf.get(locale) or {}
    dec = rules.get("decimal_sep", ",")
    grp = rules.get("group_sep", " ")
    date_like = re.compile(r"^\d{1,2}[./]\d{1,2}[./]\d{4}$")
    for m in re.finditer(r"\d[\d\s.,]*\d", text):
        raw = m.group(0).strip()
        if date_like.match(raw):
            continue
        if "," in raw and dec != ",":
            issues.append(f"число {raw}: десятичный разделитель должен быть {dec!r}")
            continue
        if "." in raw and dec != "." and not re.search(r"\d\.\d{3}\b", raw):
            issues.append(f"число {raw}: десятичный разделитель должен быть {dec!r}")
            continue
        if re.search(r"\d \d{3}\b", raw) and grp != " ":
            issues.append(f"число {raw}: разделитель разрядов должен быть {grp!r}")
    return issues


def audit(text: str, locale: str = "ru", conf: dict | None = None) -> dict:
    conf = conf or load_config()
    chunks = visible_chunks(text)
    visible = "\n".join(chunks)
    findings: list[dict] = []

    for chunk in chunks:
        lang = detect_language(chunk)
        if lang == "neutral":
            continue
        expected = "cyrillic" if locale == "ru" else "latin"
        if lang.startswith("mixed"):
            findings.append({
                "type": "mixed_language",
                "severity": "high" if locale == "ru" else "medium",
                "where": chunk[:80],
                "detail": "в одном фрагменте смешаны русский и латиница",
                "words": mixed_candidates(chunk),
            })
        elif lang != expected and lang != "neutral":
            findings.append({
                "type": "wrong_language",
                "severity": "high" if locale == "ru" else "medium",
                "where": chunk[:80],
                "detail": f"фрагмент на {'латинице' if lang == 'latin' else 'кириллице'}"
                          f", а локаль {locale}",
                "words": [],
            })

    for issue in find_unclosed_strings(text):
        findings.append({"type": "unclosed_string", "severity": "high",
                         "where": issue, "detail": "строка не закрыта", "words": []})

    for ph in check_placeholders(text):
        findings.append({"type": "unfilled_placeholder", "severity": "medium",
                         "where": ph, "detail": "плейсхолдер не подставлен", "words": []})

    for issue in check_date_format(visible, locale, conf):
        findings.append({"type": "date_format", "severity": "medium",
                         "where": issue, "detail": "формат даты не по локали", "words": []})
    for issue in check_number_format(visible, locale, conf):
        findings.append({"type": "number_format", "severity": "low",
                         "where": issue, "detail": "формат числа не по локали", "words": []})

    keys = find_keys(text)
    if keys and len(keys) < 2:
        findings.append({"type": "missing_keys", "severity": "low",
                         "where": ", ".join(keys),
                         "detail": "найден только один ключ перевода", "words": []})

    order = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda f: (order.get(f["severity"], 3), f["type"]))
    counts: dict[str, int] = {}
    for f in findings:
        counts[f["type"]] = counts.get(f["type"], 0) + 1
    score = max(0, 100 - 12 * counts.get("mixed_language", 0)
                - 10 * counts.get("wrong_language", 0)
                - 8 * counts.get("unclosed_string", 0)
                - 5 * counts.get("unfilled_placeholder", 0)
                - 4 * counts.get("date_format", 0)
                - 2 * counts.get("number_format", 0))
    return {
        "locale": locale,
        "score": score,
        "findings": findings,
        "counts": counts,
        "keys": keys,
        "chunks": len(chunks),
    }


def render_report(result: dict) -> str:
    lines = [f"Локаль: {result['locale']}",
             f"Оценка: {result['score']}/100",
             f"Проблем: {len(result['findings'])}",
             ""]
    if not result["findings"]:
        lines.append("Проблем не найдено.")
        return "\n".join(lines)
    lines.append("| Тип | Важность | Где |")
    lines.append("|---|---|---|")
    for f in result["findings"]:
        where = f["where"].replace("|", "/")
        lines.append(f"| {f['type']} | {f['severity']} | {where} |")
    return "\n".join(lines)


DEMO_HTML = """<!DOCTYPE html>
<html lang="ru">
<body>
  <h1 data-i18n="title">Квартира в новостройке</h1>
  <p data-i18n="price">Цена: {price}</p>
  <p data-i18n="mortgage">Ипотека под 4.5% годовых</p>
  <p data-i18n="date">Сдача: 01.02.2026</p>
  <p>Скидка 12.500 рублей</p>
</body>
</html>
"""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def chk(name: str, ok: bool) -> None:
        checks.append((name, bool(ok)))

    conf = load_config()
    chk("конфиг содержит ru и en", "ru" in conf and "en" in conf)
    chk("у ru десятичный разделитель — запятая", conf["ru"]["decimal_sep"] == ",")
    chk("у en десятичный разделитель — точка", conf["en"]["decimal_sep"] == ".")

    chk("латиница определяется как latin", detect_language("Hello world") == "latin")
    chk("кириллица определяется как cyrillic", detect_language("Привет мир") == "cyrillic")
    chk("смешанный фрагмент определяется как mixed",
        detect_language("Цена 12 500 USD").startswith("mixed"))
    chk("пустой текст — neutral", detect_language("") == "neutral")

    mixed = mixed_candidates("Цена 12 500 USD в рублях")
    chk("латинское слово найдено", "USD" in mixed)
    chk("технический термин отфильтрован", "api" not in mixed_candidates("api docs"))

    chk("незакрытая строка найдена", bool(find_unclosed_strings("var x = 'abc;")))
    chk("закрытая строка не ложит", find_unclosed_strings("var x = 'abc';") == [])
    chk("ключи перевода собраны", "title" in find_keys(DEMO_HTML))
    chk("ключ с латентной строкой пропущен", "nosuch" not in find_keys(DEMO_HTML))

    res = audit(DEMO_HTML, "ru", conf)
    types = res["counts"]
    chk("найдено смешение языков", types.get("mixed_language", 0) >= 1)
    chk("найден неверный порядок даты", types.get("date_format", 0) >= 1)
    chk("найден формат числа не по локали", types.get("number_format", 0) >= 1)
    chk("найден незаполненный плейсхолдер", types.get("unfilled_placeholder", 0) >= 1)
    chk("оценка в диапазоне 0..100", 0 <= res["score"] <= 100)
    chk("в чистом тексте нет находок",
        audit("<p>Квартира в новостройке</p>", "ru", conf)["score"] == 100)
    chk("отчёт содержит таблицу", "| Тип | Важность | Где |" in render_report(res))
    chk("пустой текст не падает", audit("", "ru", conf)["findings"] == [])

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="i18n-audit — проверка локализации страницы или текста")
    ap.add_argument("--file", help="файл с разметкой или текстом")
    ap.add_argument("--locale", default="ru", choices=["ru", "en"], help="ожидаемая локаль")
    ap.add_argument("--config", help="файл с настройками локалей (по умолчанию locales.json)")
    ap.add_argument("--json", action="store_true", help="JSON в stdout")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        text = DEMO_HTML
    elif args.file:
        p = Path(args.file).expanduser()
        if not p.exists():
            print(f"файл не найден: {p}", file=sys.stderr)
            return 1
        text = p.read_text(encoding="utf-8", errors="ignore")
    else:
        ap.print_help()
        return 1

    conf = load_config(Path(args.config) if args.config else None)
    result = audit(text, args.locale, conf)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_report(result))
    return 0  # находки передаются в вывод; ненулевой код означает ошибку выполнения


if __name__ == "__main__":
    sys.exit(main())
