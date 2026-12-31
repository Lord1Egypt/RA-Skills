#!/usr/bin/env python3
"""Browser Check — офлайн-проверка веб-флоу по локальным снимкам страниц.

Сеть не используется: страницы берутся из локальных HTML-снимков (--dir или --html),
сценарий — из JSON-файла (--flow). Собственная реализация на стандартной библиотеке.

Использование:
    python3 browser_check.py --demo
    python3 browser_check.py --flow flow.json --dir snapshots/ --out report/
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


class Page(HTMLParser):
    """Простой разбор HTML: теги, атрибуты, видимый текст."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.nodes: list[dict] = []
        self.text: list[str] = []
        self.title: str = ""
        self._in_title = False
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        self.nodes.append({"tag": tag, "attrs": {k: (v or "") for k, v in attrs}})

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self._skip:
            self._skip -= 1
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        s = data.strip()
        if not s:
            return
        if self._in_title:
            self.title += s
        if not self._skip:
            self.text.append(s)

    def visible(self) -> str:
        return " ".join(self.text)

    def find(self, sel: dict) -> list[dict]:
        """Мини-селектор: {tag, id, class, name, text, attr, attr_value}."""
        out = []
        for n in self.nodes:
            a = n["attrs"]
            if sel.get("tag") and n["tag"] != sel["tag"]:
                continue
            if sel.get("id") and a.get("id") != sel["id"]:
                continue
            if sel.get("class"):
                cls = a.get("class", "").split()
                if sel["class"] not in cls:
                    continue
            if sel.get("name") and a.get("name") != sel["name"]:
                continue
            if sel.get("attr"):
                key = sel["attr"]
                want = sel.get("attr_value")
                if want is None:
                    if key not in a:
                        continue
                elif a.get(key) != want:
                    continue
            if sel.get("text"):
                if sel["text"].lower() not in self.visible().lower():
                    continue
            out.append(n)
        return out


def parse_selector(sel: str) -> dict:
    """'button.submit' → {tag: button, class: submit}; '#id' → {id: id}."""
    s = sel.strip()
    out: dict = {}
    if "#" in s:
        s, _, frag = s.partition("#")
        out["id"] = frag.split(".")[0]
    if "." in s:
        s, _, frag = s.partition(".")
        out["class"] = frag
    if s:
        out["tag"] = s
    if not out:
        out = {"text": sel}
    return out


def load_pages(dirs: list[str], html: str | None) -> dict[str, Page]:
    pages: dict[str, Page] = {}
    for d in dirs:
        for f in sorted(Path(d).rglob("*.html")):
            p = Page()
            p.feed(f.read_text(encoding="utf-8"))
            pages["/" + f.relative_to(d).as_posix()] = p
            pages[f.as_posix()] = p
    if html:
        p = Page()
        p.feed(Path(html).read_text(encoding="utf-8"))
        pages["/index.html"] = p
        pages[html] = p
    return pages


def resolve(pages: dict[str, Page], url: str) -> tuple[str | None, Page | None]:
    if url in pages:
        return url, pages[url]
    clean = url.split("#")[0].split("?")[0]
    if clean in pages:
        return clean, pages[clean]
    for key, page in pages.items():
        if key.endswith(clean) or clean.endswith(key):
            return key, page
    return None, None


def check_step(step: dict, pages: dict[str, Page]) -> dict:
    result = {"step": step.get("name") or step.get("goto", ""), "checks": [], "ok": True}
    url = step.get("goto")
    page = None
    if url:
        key, page = resolve(pages, url)
        result["page"] = key or url
        if page is None:
            result["checks"].append({"what": f"страница {url}", "ok": False,
                                     "detail": "снимок не найден"})
            result["ok"] = False
            return result
        result["checks"].append({"what": f"страница {url}", "ok": True,
                                 "detail": f"открыт снимок {key}"})
    if page is None:
        result["checks"].append({"what": "страница", "ok": False, "detail": "шаг без goto и без контекста"})
        result["ok"] = False
        return result

    for expect in step.get("expect_text", []):
        ok = expect.lower() in page.visible().lower()
        result["checks"].append({"what": f"текст «{expect}»", "ok": ok,
                                 "detail": "найден" if ok else "не найден на странице"})
        result["ok"] = result["ok"] and ok
    for sel in step.get("expect", []):
        found = page.find(parse_selector(sel))
        result["checks"].append({"what": f"элемент {sel}", "ok": bool(found),
                                 "detail": f"найдено {len(found)}"})
        result["ok"] = result["ok"] and bool(found)
    for sel in step.get("absent", []):
        found = page.find(parse_selector(sel))
        result["checks"].append({"what": f"отсутствует {sel}", "ok": not found,
                                 "detail": f"найдено {len(found)}" if found else "нет — так и надо"})
        result["ok"] = result["ok"] and not found
    for form in step.get("forms", []):
        inputs = [n for n in page.nodes if n["tag"] in ("input", "textarea", "select")
                  and n["attrs"].get("type") not in ("hidden", "submit", "button")]
        named = {n["attrs"].get("name") for n in inputs if n["attrs"].get("name")}
        missing = [f for f in form.get("fields", []) if f not in named]
        result["checks"].append({"what": f"поля формы {form.get('name', '?')}", "ok": not missing,
                                 "detail": "все на месте" if not missing else "нет: " + ", ".join(missing)})
        result["ok"] = result["ok"] and not missing
    for rule in step.get("checks", []):
        kind = rule.get("kind", "text")
        if kind == "text":
            ok = rule["value"].lower() in page.visible().lower()
        elif kind == "count":
            sel = parse_selector(rule.get("selector", "*"))
            count = len(page.find(sel))
            ok = count == int(rule.get("equals", 1))
        elif kind == "title":
            ok = rule["value"].lower() in page.title.lower()
        else:
            ok = False
        result["checks"].append({"what": f"правило {kind}: {rule.get('value', rule.get('selector', ''))}",
                                 "ok": ok, "detail": "пройдено" if ok else "не пройдено"})
        result["ok"] = result["ok"] and ok
    return result


def to_markdown(report: dict) -> str:
    L = ["# Проверка веб-флоу", ""]
    L.append(f"Шагов: {report['steps']} · пройдено: {report['passed']} · "
             f"провалено: {report['failed']}")
    L.append("")
    for s in report["results"]:
        L.append(f"## {'✓' if s['ok'] else '✗'} {s['step']}")
        for c in s["checks"]:
            L.append(f"- [{'ок' if c['ok'] else 'нет'}] {c['what']} — {c['detail']}")
        L.append("")
    return "\n".join(L)


DEMO_FLOW = {
    "name": "Оставка заявки на лендинге",
    "steps": [
        {"name": "Главная", "goto": "/index.html",
         "expect": ["button", "h1"],
         "expect_text": ["Квартира в ЖК «Крокус»"]},
        {"name": "Форма заявки", "goto": "/index.html",
         "forms": [{"name": "lead", "fields": ["name", "phone"]}],
         "expect": ["form.lead"]},
        {"name": "Страница результата", "goto": "/thanks.html",
         "expect_text": ["Заявка принята"],
         "absent": ["form.lead"]},
    ],
}

DEMO_INDEX = """<!DOCTYPE html><html lang="ru"><head><title>Квартира в ЖК «Крокус»</title></head>
<body><h1>Квартира в ЖК «Крокус»</h1>
<form class="lead"><input name="name"><input name="phone"><button>Отправить</button></form>
</body></html>"""

DEMO_THANKS = """<!DOCTYPE html><html lang="ru"><head><title>Спасибо</title></head>
<body><h1>Заявка принята</h1><p>Мы перезвоним в течение 15 минут.</p></body></html>"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="browser-qa-check",
        description="Офлайн-проверка веб-флоу по локальным снимкам HTML: шаги, ожидания, отчёт.",
    )
    ap.add_argument("--flow", help="JSON-сценарий флоу")
    ap.add_argument("--dir", action="append", default=[], help="каталог со снимками HTML")
    ap.add_argument("--html", help="один HTML-снимок")
    ap.add_argument("--out", help="каталог для отчёта")
    ap.add_argument("--json", action="store_true", help="вывод в JSON")
    ap.add_argument("--demo", action="store_true", help="офлайн-пример: встроенный флоу и снимки")
    args = ap.parse_args(argv)

    if args.demo:
        import tempfile as _tf
        tmp = Path(_tf.mkdtemp(prefix="browser-qa-check-demo-"))
        tmp.mkdir(parents=True, exist_ok=True)
        (tmp / "index.html").write_text(DEMO_INDEX, encoding="utf-8")
        (tmp / "thanks.html").write_text(DEMO_THANKS, encoding="utf-8")
        flow = DEMO_FLOW
        dirs = [str(tmp)]
    elif args.flow:
        p = Path(args.flow)
        if not p.is_file():
            print(f"Файл не найден: {args.flow}")
            return 2
        flow = json.loads(p.read_text(encoding="utf-8"))
        dirs = args.dir
    else:
        ap.error("нужен --demo или --flow")
        return 2

    pages = load_pages(dirs, args.html)
    results = [check_step(s, pages) for s in flow.get("steps", [])]
    report = {
        "flow": flow.get("name", "флоу"),
        "steps": len(results),
        "passed": sum(1 for r in results if r["ok"]),
        "failed": sum(1 for r in results if not r["ok"]),
        "results": results,
    }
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
    return 0 if report["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
