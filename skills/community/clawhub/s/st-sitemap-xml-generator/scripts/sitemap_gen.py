#!/usr/bin/env python3
"""sitemap-xml-generator — построение sitemap.xml по папке с HTML-страницами.

Использование:
    python3 sitemap_gen.py --root ./site --base https://example.ru --out sitemap.xml
    python3 sitemap_gen.py --root ./site --base https://example.ru --json
    python3 sitemap_gen.py --demo

Что делает:
  1) Обходит папку, находит .html-файлы, читает <title> и <meta description>.
  2) Строит sitemap.xml с приоритетами и частотами обновления по глубине пути.
  3) Проверяет результат: нет пустых title, нет дублирующихся URL, нет битых
     внутренних ссылок (href на несуществующие .html-файлы).
  4) При --out пишет sitemap.xml, при --json — отчёт.
  Код выхода: 0 — успех, 2 — найдены проблемы, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
DESC_RE = re.compile(r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']',
                      re.I | re.S)
HREF_RE = re.compile(r'href=["\']([^"\']+)["\']', re.I)

PRIORITY = {0: "1.0", 1: "0.8"}
FREQ = {0: "daily", 1: "weekly"}


def load_pages(root: Path) -> list[dict]:
    pages: list[dict] = []
    for p in sorted(root.rglob("*.html")):
        text = p.read_text(encoding="utf-8", errors="ignore")
        m = TITLE_RE.search(text)
        title = html.unescape(m.group(1).strip()) if m else ""
        d = DESC_RE.search(text)
        desc = html.unescape(d.group(1).strip()) if d else ""
        rel = p.relative_to(root).as_posix()
        url_path = rel[:-5] if rel.endswith(".html") else rel
        if url_path == "index":
            url_path = ""
        depth = 0 if "/" not in url_path else url_path.count("/") + 1
        pages.append({"file": str(p), "rel": rel, "url_path": url_path,
                      "title": title, "description": desc, "depth": depth,
                      "links": HREF_RE.findall(text)})
    return pages


def build_sitemap(pages: list[dict], base: str) -> str:
    base = base.rstrip("/")
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for pg in pages:
        loc = f"{base}/{pg['url_path']}" if pg["url_path"] else f"{base}/"
        prio = PRIORITY.get(pg["depth"], "0.6")
        freq = FREQ.get(pg["depth"], "monthly")
        out.append("  <url>")
        out.append(f"    <loc>{escape(loc)}</loc>")
        out.append(f"    <lastmod>{pg.get('lastmod', '')}</lastmod>".replace(
            "<lastmod></lastmod>", ""))
        out.append(f"    <changefreq>{freq}</changefreq>")
        out.append(f"    <priority>{prio}</priority>")
        out.append("  </url>")
    out.append("</urlset>")
    return "\n".join(out) + "\n"


def check(pages: list[dict]) -> dict:
    issues: list[str] = []
    urls: dict[str, str] = {}
    for pg in pages:
        if not pg["title"]:
            issues.append(f"{pg['rel']}: нет <title>")
        if not pg["description"]:
            issues.append(f"{pg['rel']}: нет meta description")
        if pg["url_path"] in urls:
            issues.append(f"дубль URL: /{pg['url_path']}")
        urls[pg["url_path"]] = pg["rel"]
    known = {p["rel"] for p in pages}
    broken: list[str] = []
    for pg in pages:
        for href in pg["links"]:
            if href.startswith(("http://", "https://", "mailto:", "tel:", "#")):
                continue
            target = href.split("#")[0].split("?")[0]
            if not target:
                continue
            if target.startswith("/"):
                cand = target.lstrip("/")
                if cand.endswith("/"):
                    cand += "index.html"
                elif not cand.endswith(".html"):
                    cand += ".html"
            else:
                cand = (Path(pg["rel"]).parent / target).as_posix()
                cand = str(Path(cand))
                if cand.endswith("/"):
                    cand += "index.html"
            if cand not in known:
                broken.append(f"{pg['rel']} → {href}")
    issues.extend(f"битая внутренняя ссылка: {b}" for b in broken)
    return {"issues": issues, "ok": not issues, "pages": len(pages),
            "broken_links": broken}


def build(root: Path, base: str) -> dict:
    pages = load_pages(root)
    chk = check(pages)
    return {"base": base.rstrip("/"), "pages": pages, "checks": chk,
            "sitemap": build_sitemap(pages, base)}


def _self_test() -> int:
    import tempfile
    checks: list[tuple[str, bool]] = []

    def ck(name, cond):
        checks.append((name, bool(cond)))

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "index.html").write_text(
            '<html><head><title>Главная</title>'
            '<meta name="description" content="Описание главной"></head>'
            '<body><a href="about.html">О нас</a></body></html>', encoding="utf-8")
        (root / "about.html").write_text(
            '<html><head><title>О нас</title>'
            '<meta name="description" content="Про нас"></head>'
            '<body><a href="index.html">Главная</a><a href="missing.html">Нет</a></body></html>',
            encoding="utf-8")

        res = build(root, "https://example.ru/")
        ck("страниц две", len(res["pages"]) == 2)
        ck("title прочитан", any(x["title"] == "Главная" for x in res["pages"]))
        ck("description прочитан", any(x["description"] == "Описание главной" for x in res["pages"]))
        ck("sitemap xml", res["sitemap"].startswith("<?xml"))
        ck("в sitemap есть urlset", "<urlset" in res["sitemap"])
        ck("главная с корнем", "https://example.ru/</loc>" in res["sitemap"])
        ck("внутренняя страница в sitemap", "https://example.ru/about</loc>" in res["sitemap"])
        ck("частота daily", "<changefreq>daily</changefreq>" in res["sitemap"])
        ck("битая ссылка найдена", len(res["checks"]["broken_links"]) == 1)
        ck("проверка не пройдена", res["checks"]["ok"] is False)
        ck("url уникальны", len({p["url_path"] for p in res["pages"]}) == 2)

        (root / "about.html").write_text(
            '<html><head><title>О нас</title>'
            '<meta name="description" content="Про нас"></head>'
            '<body><a href="index.html">Главная</a></body></html>', encoding="utf-8")
        res2 = build(root, "https://example.ru")
        ck("после правки битых ссылок нет", res2["checks"]["ok"] is True)
        ck("base без слеша", res2["base"] == "https://example.ru")

        (root / "plain.html").write_text("<html><body>ничего</body></html>", encoding="utf-8")
        res3 = build(root, "https://example.ru")
        ck("пустой title найден", any("нет <title>" in i for i in res3["checks"]["issues"]))
        ck("пустой description найден", any("meta description" in i for i in res3["checks"]["issues"]))

    ck("xml экранируется", escape("a&b") == "a&amp;b")
    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="sitemap-xml-generator — построение sitemap.xml")
    ap.add_argument("--root", help="папка с HTML-страницами")
    ap.add_argument("--base", help="базовый URL сайта")
    ap.add_argument("--out", help="файл для sitemap.xml")
    ap.add_argument("--json", action="store_true", help="вывести отчёт в JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text(
                '<html><head><title>Главная</title><meta name="description" '
                'content="Описание"></head><body><a href="about.html">О нас</a></body></html>',
                encoding="utf-8")
            (root / "about.html").write_text(
                '<html><head><title>О нас</title><meta name="description" '
                'content="Про нас"></head><body></body></html>', encoding="utf-8")
            res = build(root, "https://example.ru")
            print(res["sitemap"])
            if args.out:
                op = Path(args.out).expanduser()
                op.parent.mkdir(parents=True, exist_ok=True)
                op.write_text(res["sitemap"], encoding="utf-8")
                print(f"sitemap записан: {op}")
            return 0

    if not args.root or not args.base:
        ap.print_help()
        return 1
    root = Path(args.root).expanduser()
    if not root.is_dir():
        print(f"Папка не найдена: {root}", file=sys.stderr)
        return 1

    res = build(root, args.base)
    if args.json:
        print(json.dumps({"base": res["base"], "checks": res["checks"],
                          "pages": [{"url_path": p["url_path"], "title": p["title"]}
                                    for p in res["pages"]]},
                         ensure_ascii=False, indent=2))
    else:
        print(res["sitemap"])
        for i in res["checks"]["issues"]:
            print(f"Замечание: {i}", file=sys.stderr)
    if args.out:
        op = Path(args.out).expanduser()
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(res["sitemap"], encoding="utf-8")
        print(f"sitemap записан: {op}")
    return 0 if res["checks"]["ok"] else 2


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
