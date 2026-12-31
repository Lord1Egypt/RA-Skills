#!/usr/bin/env python3
"""a11y-audit — проверка доступности разметки: alt у картинок, label у полей,
контраст по эталонной паре, порядок заголовков, фокус, тач-таргеты 44 px.

Использование:
    python3 a11y_audit.py --file page.html
    python3 a11y_audit.py --file page.html --json
    python3 a11y_audit.py --demo
    python3 a11y_audit.py --self-test

Правила и пороги лежат в rules.json рядом со скриптом: их можно менять
без правки кода. Работает офлайн, только стандартная библиотека Python 3.12.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG_PATH = HERE / "rules.json"

DEFAULT_RULES = {
    "min_touch_target_px": 44,
    "min_contrast_ratio": 4.5,
    "min_contrast_large_text": 3.0,
    "heading_levels_allowed": [1, 2, 3, 4, 5, 6],
    "reference_pairs": [
        {"name": "текст на фоне", "fg": "#1a1a1a", "bg": "#ffffff"},
        {"name": "ссылка на фоне", "fg": "#0b5cff", "bg": "#ffffff"},
        {"name": "плашка на тёмном", "fg": "#ffd400", "bg": "#101828"}
    ],
    "focus_outline_required": True
}

TAG_RE = re.compile(r"<(?P<tag>[a-zA-Z0-9-]+)(?P<attrs>[^>]*)>", re.S)
ATTR_RE = re.compile(r"""(?P<name>[a-zA-Z_:][-a-zA-Z0-9_:.]*)\s*=\s*(?P<value>"[^"]*"|'[^']*'|[^\s"'>]+)""")
VOID_TAGS = {"img", "br", "hr", "input", "meta", "link", "source", "area", "base", "col"}

HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
FORM_TAGS = {"input", "select", "textarea"}


def parse_attrs(chunk: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for m in ATTR_RE.finditer(chunk):
        value = m.group("value")
        if value[:1] in "\"'":
            value = value[1:-1]
        out[m.group("name").lower()] = value
    return out


def parse_tags(text: str) -> list[tuple[str, dict[str, str]]]:
    tags: list[tuple[str, dict[str, str]]] = []
    for m in TAG_RE.finditer(text):
        tag = m.group("tag").lower()
        attrs = parse_attrs(m.group("attrs"))
        tags.append((tag, attrs))
    return tags


def hex_to_rgb(value: str) -> tuple[int, int, int] | None:
    v = value.strip().lstrip("#")
    if len(v) == 3:
        v = "".join(ch * 2 for ch in v)
    if len(v) != 6:
        return None
    try:
        return int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)
    except ValueError:
        return None


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    def channel(c: int) -> float:
        s = c / 255
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg: str, bg: str) -> float | None:
    a, b = hex_to_rgb(fg), hex_to_rgb(bg)
    if a is None or b is None:
        return None
    la, lb = relative_luminance(a), relative_luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return round((hi + 0.05) / (lo + 0.05), 2)


def check_alt(text: str) -> list[dict]:
    issues = []
    for tag, attrs in parse_tags(text):
        if tag != "img":
            continue
        alt = attrs.get("alt")
        if alt is None:
            issues.append({"type": "missing_alt", "severity": "high",
                           "where": attrs.get("src", "(без src)"),
                           "detail": "у изображения нет атрибута alt"})
        elif not alt.strip() and attrs.get("role") != "presentation":
            issues.append({"type": "empty_alt", "severity": "medium",
                           "where": attrs.get("src", "(без src)"),
                           "detail": "пустой alt; для декоративного изображения нужен role=\"presentation\""})
    return issues


def check_labels(text: str) -> list[dict]:
    issues = []
    for tag, attrs in parse_tags(text):
        if tag not in FORM_TAGS:
            continue
        if attrs.get("type", "").lower() in {"hidden", "submit", "button", "reset"}:
            continue
        has_label = bool(attrs.get("aria-label")) or bool(attrs.get("aria-labelledby"))
        has_id = "id" in attrs
        # ищем <label for=...>
        if has_id:
            for m in re.finditer(r"<label\b[^>]*>", text):
                la = parse_attrs(m.group(0))
                if la.get("for") == attrs["id"]:
                    has_label = True
                    break
        if not has_label:
            issues.append({"type": "missing_label", "severity": "high",
                           "where": f"{tag}#{attrs.get('id', '?')}",
                           "detail": "поле формы без подписи"})
    return issues


def check_headings(text: str, rules: dict) -> list[dict]:
    issues = []
    levels = [int(tag[1]) for tag, _ in parse_tags(text) if tag in HEADING_TAGS]
    allowed = rules.get("heading_levels_allowed", [1, 2, 3, 4, 5, 6])
    if levels:
        if levels.count(1) > 1:
            issues.append({"type": "multiple_h1", "severity": "medium",
                           "where": f"h1 x{levels.count(1)}",
                           "detail": "на странице несколько h1"})
        if levels[0] != 1:
            issues.append({"type": "heading_order", "severity": "medium",
                           "where": f"первый заголовок h{levels[0]}",
                           "detail": "первый заголовок должен быть h1"})
        for prev, cur in zip(levels, levels[1:]):
            if cur > prev + 1:
                issues.append({"type": "heading_order", "severity": "medium",
                               "where": f"h{prev} → h{cur}",
                               "detail": "уровень заголовка перепрыгивает"})
    for level in levels:
        if level not in allowed:
            issues.append({"type": "heading_level", "severity": "low",
                           "where": f"h{level}", "detail": "уровень вне списка допустимых"})
    return issues


def check_focus(text: str, rules: dict) -> list[dict]:
    issues = []
    if not rules.get("focus_outline_required", True):
        return issues
    if "outline:none" in text.replace(" ", "").lower():
        issues.append({"type": "no_focus_outline", "severity": "high",
                       "where": "outline:none",
                       "detail": "убран видимый фокус — навигация с клавиатуры ломается"})
    if ":focus" not in text and "focus-visible" not in text:
        issues.append({"type": "no_focus_style", "severity": "medium",
                       "where": ":focus",
                       "detail": "нет стиля фокуса"})
    return issues


def check_touch_targets(text: str, rules: dict) -> list[dict]:
    issues = []
    min_px = int(rules.get("min_touch_target_px", 44))
    for tag, attrs in parse_tags(text):
        if tag not in {"a", "button"}:
            continue
        style = attrs.get("style", "").lower().replace(" ", "")
        w = re.search(r"(?:width|min-width):(\d+)px", style)
        h = re.search(r"(?:height|min-height):(\d+)px", style)
        if w and h:
            if int(w.group(1)) < min_px or int(h.group(1)) < min_px:
                issues.append({"type": "small_touch_target", "severity": "medium",
                               "where": f"{tag} {w.group(1)}x{h.group(1)}",
                               "detail": f"размер меньше {min_px} px"})
    return issues


def check_contrast(rules: dict) -> list[dict]:
    issues = []
    min_ratio = float(rules.get("min_contrast_ratio", 4.5))
    for pair in rules.get("reference_pairs", []):
        ratio = contrast_ratio(pair.get("fg", ""), pair.get("bg", ""))
        if ratio is None:
            issues.append({"type": "bad_color", "severity": "low",
                           "where": pair.get("name", "?"),
                           "detail": "цвет не разобран как hex"})
            continue
        if ratio < min_ratio:
            issues.append({"type": "low_contrast", "severity": "high",
                           "where": f"{pair.get('name', '?')}: {pair.get('fg')} на {pair.get('bg')}",
                           "detail": f"контраст {ratio}:1, нужно не меньше {min_ratio}:1"})
    return issues


def audit(text: str, rules: dict | None = None) -> dict:
    rules = rules or load_config()
    findings: list[dict] = []
    findings += check_alt(text)
    findings += check_labels(text)
    findings += check_headings(text, rules)
    findings += check_focus(text, rules)
    findings += check_touch_targets(text, rules)
    findings += check_contrast(rules)
    order = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda f: (order.get(f["severity"], 3), f["type"]))
    counts: dict[str, int] = {}
    for f in findings:
        counts[f["type"]] = counts.get(f["type"], 0) + 1
    score = max(0, 100 - 12 * counts.get("missing_alt", 0) - 8 * counts.get("empty_alt", 0)
                - 12 * counts.get("missing_label", 0) - 10 * counts.get("low_contrast", 0)
                - 10 * counts.get("no_focus_outline", 0) - 8 * counts.get("no_focus_style", 0)
                - 6 * counts.get("heading_order", 0) - 4 * counts.get("multiple_h1", 0)
                - 6 * counts.get("small_touch_target", 0))
    return {"score": score, "findings": findings, "counts": counts,
            "rules": {"min_touch_target_px": rules.get("min_touch_target_px"),
                      "min_contrast_ratio": rules.get("min_contrast_ratio")}}


def load_config(path: Path | None = None) -> dict:
    p = Path(path) if path else CONFIG_PATH
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return json.loads(json.dumps(DEFAULT_RULES))
        merged = json.loads(json.dumps(DEFAULT_RULES))
        merged.update(data or {})
        return merged
    return json.loads(json.dumps(DEFAULT_RULES))


def render_report(result: dict) -> str:
    lines = [f"Оценка доступности: {result['score']}/100",
             f"Проблем: {len(result['findings'])}", ""]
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
<head>
  <style>
    a:focus { outline: 2px solid #0b5cff; }
    .btn { width: 32px; height: 32px; }
  </style>
</head>
<body>
  <h1>Каталог квартир</h1>
  <h3>Подбор по цене</h3>
  <img src="plan.jpg">
  <img src="decor.jpg" alt="">
  <form>
    <input type="text" id="phone">
    <input type="text" id="email" aria-label="Электронная почта">
    <label for="name">Имя</label>
    <input type="text" id="name">
    <button class="btn" style="width:32px;height:32px">→</button>
  </form>
</body>
</html>
"""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def chk(name: str, ok: bool) -> None:
        checks.append((name, bool(ok)))

    rules = load_config()
    chk("в правилах есть порог 44 px", rules["min_touch_target_px"] == 44)
    chk("в правилах есть порог контраста", rules["min_contrast_ratio"] == 4.5)
    chk("есть эталонные пары цветов", len(rules["reference_pairs"]) >= 1)

    chk("контраст чёрный на белом = 21", contrast_ratio("#000000", "#ffffff") == 21.0)
    chk("контраст одинаковых цветов = 1", contrast_ratio("#777777", "#777777") == 1.0)
    chk("контраст жёлтый на тёмном выше порога",
        (contrast_ratio("#ffd400", "#101828") or 0) > rules["min_contrast_ratio"])
    chk("плохой цвет не разбирается", hex_to_rgb("#zzz") is None)

    chk("картинка без alt найдена", len(check_alt('<img src="a.jpg">')) == 1)
    chk("картинка с alt чиста", check_alt('<img src="a.jpg" alt="План">') == [])
    chk("пустой alt помечен", check_alt('<img src="a.jpg" alt="">')[0]["type"] == "empty_alt")
    chk("декоративная картинка не помечается",
        check_alt('<img src="a.jpg" alt="" role="presentation">') == [])

    chk("поле без подписи найдено", len(check_labels('<input type="text" id="a">')) == 1)
    chk("aria-label засчитан", check_labels('<input type="text" id="a" aria-label="Имя">') == [])
    chk("label for засчитан",
        check_labels('<label for="a">Имя</label><input type="text" id="a">') == [])
    chk("скрытое поле пропущено",
        check_labels('<input type="hidden" id="a">') == [])

    chk("перепрыгивание заголовка найдено", len(check_headings("<h1>a</h1><h3>b</h3>", rules)) == 1)
    chk("порядок заголовков без ошибок", check_headings("<h1>a</h1><h2>b</h2>", rules) == [])
    chk("несколько h1 помечаются", len(check_headings("<h1>a</h1><h1>b</h1>", rules)) == 1)

    chk("outline:none найден",
        any(f["type"] == "no_focus_outline"
            for f in check_focus("<style>a{outline:none}</style>", rules)))
    chk("есть стиль фокуса — чисто", check_focus("<style>a:focus{color:red}</style>", rules) == [])

    chk("мелкий тач-таргет найден",
        len(check_touch_targets('<button style="width:32px;height:32px">x</button>', rules)) == 1)
    chk("нормальный тач-таргет чист",
        check_touch_targets('<button style="width:48px;height:48px">x</button>', rules) == [])

    res = audit(DEMO_HTML, rules)
    chk("найдена хотя бы одна находка", len(res["findings"]) > 0)
    chk("оценка в диапазоне 0..100", 0 <= res["score"] <= 100)
    chk("отчёт содержит таблицу", "| Тип | Важность | Где |" in render_report(res))
    chk("пустой текст не падает", isinstance(audit("", rules)["findings"], list))

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="a11y-audit — проверка доступности разметки")
    ap.add_argument("--file", help="файл с HTML или разметкой")
    ap.add_argument("--config", help="файл с правилами (по умолчанию rules.json)")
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

    rules = load_config(Path(args.config) if args.config else None)
    result = audit(text, rules)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(render_report(result))
    return 0  # находки передаются в вывод; ненулевой код означает ошибку выполнения


if __name__ == "__main__":
    sys.exit(main())
