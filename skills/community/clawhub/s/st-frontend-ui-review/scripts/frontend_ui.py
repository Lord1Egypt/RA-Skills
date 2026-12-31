#!/usr/bin/env python3
"""Frontend UI — офлайн-разбор интерфейса и генерация правок.

Собственная реализация на стандартной библиотеке: html.parser + регулярки по CSS.
Чужой код не копировался.

Использование:
    python3 frontend_ui.py --demo
    python3 frontend_ui.py --file page.html --out .st/ui/
    python3 frontend_ui.py --html '<html>...</html>'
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
from html.parser import HTMLParser
from pathlib import Path

SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}

BAD_LINK_TEXT = {"click here", "here", "more", "read more", "подробнее", "нажмите сюда", "здесь"}
COLOR_RE = re.compile(r"#([0-9a-fA-F]{3,8})\b")


def _lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) < 6:
        return 0.5
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(c1: str, c2: str) -> float:
    l1, l2 = _lum(c1), _lum(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


class Collector(HTMLParser):
    """Собирает элементы, атрибуты и стили страницы."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[dict] = []
        self.stack: list[str] = []
        self.text_parts: list[str] = []
        self.link_text: dict[str, str] = {}
        self._pending: dict | None = None
        self.style_texts: dict[int, str] = {}
        self._style_buf: list[str] = []
        self._in_style = False
        self._style_node: dict | None = None

    def handle_starttag(self, tag: str, attrs) -> None:
        a = {k: (v or "") for k, v in attrs}
        node = {"tag": tag, "attrs": a, "depth": len(self.stack),
                "text": "", "line": self.getpos()[0]}
        self.tags.append(node)
        self.stack.append(tag)
        if tag == "style":
            self._in_style = True
            self._style_buf = []
            self._style_node = node
        self._pending = node if tag in ("a", "button", "label") else None

    def handle_endtag(self, tag: str) -> None:
        if tag == "style" and self._in_style:
            self.style_texts[id(self._style_node)] = "".join(self._style_buf)
            self._in_style = False
        if tag in self.stack:
            while self.stack:
                t = self.stack.pop()
                if t == tag:
                    break

    def handle_data(self, data: str) -> None:
        if self._in_style:
            self._style_buf.append(data)
            return
        s = data.strip()
        if not s:
            return
        self.text_parts.append(s)
        for node in reversed(self.tags):
            if node["tag"] in ("a", "button", "label"):
                node["text"] = (node["text"] + " " + s).strip()
                break


def parse_css_pairs(css: str) -> list[tuple[str, str]]:
    """Пары (цвет текста, цвет фона) из простых CSS-правил вида color/background."""
    pairs: list[tuple[str, str]] = []
    for block in re.findall(r"\{([^{}]*)\}", css):
        fg = re.search(r"(?<!-)\bcolor\s*:\s*(#[0-9a-fA-F]{3,8})\b", block)
        bg = re.search(r"background(?:-color)?\s*:\s*(#[0-9a-fA-F]{3,8})\b", block)
        if fg and bg:
            pairs.append((fg.group(1), bg.group(1)))
    return pairs


def analyze(html: str, css: str = "") -> dict:
    c = Collector()
    c.feed(html)
    tags = c.tags
    findings: list[dict] = []

    def add(severity: str, rule: str, message: str, fix: str = "", where: str = ""):
        findings.append({"severity": severity, "rule": rule, "message": message,
                         "fix": fix, "where": where})

    meta = {t["tag"]: t for t in tags if t["tag"] == "meta"}
    has_viewport = any("viewport" in (t["attrs"].get("name", "") + t["attrs"].get("property", "")).lower()
                       for t in tags if t["tag"] == "meta")
    if not has_viewport:
        add("critical", "viewport", "Нет meta viewport — вёрстка поедет на телефоне.",
            '<meta name="viewport" content="width=device-width, initial-scale=1">')
    if not any(t["tag"] == "html" and t["attrs"].get("lang") for t in tags):
        add("high", "lang", "У <html> нет lang — неверно читается озвучка и перевод.",
            '<html lang="ru">')
    if not any(t["tag"] == "title" for t in tags):
        add("high", "title", "Нет <title> — вкладка и шаринг без имени.",
            "<title>Название страницы</title>")

    imgs = [t for t in tags if t["tag"] == "img"]
    no_alt = [t for t in imgs if "alt" not in t["attrs"]]
    if no_alt:
        add("high", "img-alt", f"Изображений без alt: {len(no_alt)}.",
            'Все <img> получают alt="описание"; декоративные — alt="".')
    empty_alt = [t for t in imgs if t["attrs"].get("alt", "").strip() == ""]
    if empty_alt and not no_alt:
        add("low", "img-alt", f"Декоративных картинок с пустым alt: {len(empty_alt)} — проверь, что они действительно декоративные.")

    inputs = [t for t in tags if t["tag"] in ("input", "select", "textarea")]
    labelled = {t["attrs"].get("id") for t in tags if t["tag"] == "label" and t["attrs"].get("for")}
    aria = {t["attrs"].get("aria-label") for t in inputs}
    aria_ids = {t["attrs"].get("aria-labelledby") for t in inputs}
    orphan = []
    for t in inputs:
        if t["tag"] == "input" and t["attrs"].get("type") in ("hidden", "submit", "button"):
            continue
        tid = t["attrs"].get("id")
        has_label = bool(tid) and tid in labelled
        has_aria = bool(t["attrs"].get("aria-label")) or (
            bool(t["attrs"].get("aria-labelledby")) and t["attrs"].get("aria-labelledby") in aria_ids)
        if not has_label and not has_aria:
            orphan.append(t)
    if orphan:
        add("high", "form-label", f"Полей формы без подписи: {len(orphan)}.",
            "Каждому полю — <label for> или aria-label.")

    links = [t for t in tags if t["tag"] == "a"]
    no_name = [t for t in links if not t["text"] and not t["attrs"].get("aria-label")
               and not t["attrs"].get("title")]
    if no_name:
        add("high", "link-name", f"Ссылок без доступного имени: {len(no_name)}.",
            "Текст ссылки либо aria-label.")
    vague = [t for t in links if t["text"].lower() in BAD_LINK_TEXT]
    if vague:
        add("medium", "link-text", f"Неинформативный текст ссылки: {len(vague)}.",
            "Опишите, куда ведёт ссылка: «Скачать договор», а не «нажмите сюда».")
    empty_href = [t for t in links if t["attrs"].get("href", "").strip() in ("", "#")]
    if empty_href:
        add("medium", "link-href", f"Ссылок с пустым href: {len(empty_href)}.",
            "Либо реальный адрес, либо <button>.")

    buttons = [t for t in tags if t["tag"] == "button"]
    no_btn_name = [t for t in buttons if not t["text"] and not t["attrs"].get("aria-label")]
    if no_btn_name:
        add("high", "button-name", f"Кнопок без подписи: {len(no_btn_name)}.",
            "Текст на кнопке или aria-label.")

    h1 = [t for t in tags if t["tag"] == "h1"]
    if len(h1) != 1:
        add("medium", "heading-h1", f"Заголовков h1: {len(h1)} (нужен ровно один).",
            "Один h1 — главный заголовок страницы.")

    style_tags = [t for t in tags if t["tag"] == "style"]
    inline_css = " ".join(t["attrs"].get("style", "") for t in tags)
    all_css = "\n".join(filter(None, [css, inline_css])) + "\n" + "\n".join(
        c.style_texts.get(id(t), "") for t in style_tags)
    if not all_css.strip():
        add("medium", "no-styles", "Страница без стилей — структура есть, вида нет.",
            "Добавьте CSS: ширина контейнера, шрифт, отступы.")

    for fg, bg in parse_css_pairs(all_css):
        try:
            ratio = contrast(fg, bg)
        except ValueError:
            continue
        if ratio < 4.5:
            add("critical" if ratio < 3 else "high", "contrast",
                f"Контраст {fg} на {bg} = {ratio:.2f} — ниже 4.5.",
                "Усильте контраст: светлее фон или темнее текст.")
        elif ratio > 21:
            add("low", "contrast-flat", f"Контраст {fg} на {bg} = {ratio:.2f} — текст слишком резкий.",
                "Немного смягчите цвет текста.")

    fixed_sizes = re.findall(r"font-size\s*:\s*(\d+)px", all_css)
    tiny = [s for s in fixed_sizes if int(s) < 14]
    if tiny:
        add("medium", "font-size", f"Размеров шрифта меньше 14px: {len(tiny)}.",
            "Минимум 16px для основного текста, лучше rem.")

    hard = re.findall(r"width\s*:\s*(\d{3,4})px", all_css)
    overflow = [w for w in hard if int(w) > 480]
    if overflow:
        add("medium", "fixed-width", f"Фиксированных ширин больше 480px: {len(overflow)}.",
            "Ширина через max-width и flex/grid — иначе горизонтальный скролл.")

    findings.sort(key=lambda f: (SEV_ORDER.get(f["severity"], 9), f["rule"]))
    summary = {s: sum(1 for f in findings if f["severity"] == s) for s in ("critical", "high", "medium", "low")}
    return {"findings": findings, "summary": summary,
            "stats": {"tags": len(tags), "images": len(imgs), "links": len(links),
                      "inputs": len(inputs), "buttons": len(buttons)}}


def to_markdown(report: dict) -> str:
    L = ["# Разбор интерфейса", ""]
    st = report["stats"]
    L.append(f"Элементов: {st['tags']} · картинок: {st['images']} · ссылок: {st['links']} · "
             f"полей: {st['inputs']} · кнопок: {st['buttons']}")
    L.append("")
    s = report["summary"]
    L.append(f"critical: {s['critical']} · high: {s['high']} · medium: {s['medium']} · low: {s['low']}")
    L.append("")
    L.append("## Замечания")
    L.append("")
    if not report["findings"]:
        L.append("Замечаний не найдено.")
    for f in report["findings"]:
        L.append(f"- **[{f['severity']}] {f['rule']}** — {f['message']}")
        if f["fix"]:
            L.append(f"  - правка: {f['fix']}")
    L.append("")
    return "\n".join(L)


DEMO_HTML = """<!DOCTYPE html>
<html>
<head>
<title>Квартира в ЖК «Крокус»</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body { background: #ffffff; color: #cccccc; }
.hero { width: 960px; font-size: 12px; }
</style>
</head>
<body>
<h1>Квартира в ЖК «Крокус»</h1>
<h1>Второй заголовок</h1>
<img src="plan.jpg">
<img src="view.jpg" alt="Вид из окна">
<a href="#">Нажмите сюда</a>
<a href="/docs.pdf">Скачать договор</a>
<form>
  <input type="text" name="phone">
  <button>Отправить</button>
  <button aria-label="Закрыть">×</button>
</form>
</body>
</html>"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="frontend-ui-review-review",
        description="Офлайн-разбор HTML/CSS: доступность, контраст, вёрстка → список правок.",
    )
    ap.add_argument("--file", help="HTML-файл для разбора")
    ap.add_argument("--html", help="HTML-код строкой")
    ap.add_argument("--css", help="отдельный CSS-файл")
    ap.add_argument("--out", help="каталог для отчёта (report.md, report.json)")
    ap.add_argument("--json", action="store_true", help="вывод в JSON")
    ap.add_argument("--strict", action="store_true", help="ненулевой код возврата при critical")
    ap.add_argument("--demo", action="store_true", help="офлайн-пример на встроенной странице")
    args = ap.parse_args(argv)

    if args.demo:
        html, css = DEMO_HTML, ""
    elif args.file:
        p = Path(args.file)
        if not p.is_file():
            print(f"Файл не найден: {args.file}")
            return 2
        html = p.read_text(encoding="utf-8")
        css = Path(args.css).read_text(encoding="utf-8") if args.css else ""
    elif args.html:
        html, css = args.html, ""
    else:
        ap.error("нужен --demo, --file или --html")
        return 2

    report = analyze(html, css)
    md = to_markdown(report)

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(md)
        if args.out:
            d = Path(args.out)
            d.mkdir(parents=True, exist_ok=True)
            (d / "report.md").write_text(md, encoding="utf-8")
            (d / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            print(f"Отчёт записан: {d}/report.md, {d}/report.json")

    crit = report["summary"]["critical"]
    return 1 if (args.strict and crit) else 0


if __name__ == "__main__":
    raise SystemExit(main())
