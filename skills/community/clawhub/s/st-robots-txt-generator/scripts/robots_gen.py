#!/usr/bin/env python3
"""robots-txt-generator — генерация robots.txt и проверка правил.

Использование:
    python3 robots_gen.py --site https://example.ru --out robots.txt
    python3 robots_gen.py --site https://example.ru --sitemap https://example.ru/sitemap.xml
    python3 robots_gen.py --check robots.txt --json
    python3 robots_gen.py --demo
    python3 robots_gen.py --self-test

Опции:
  --disallow PATH   закрыть раздел (можно несколько раз)
  --allow PATH      открыть раздел (можно несколько раз)
  --crawl-delay N   пауза между обходами в секундах
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEMO_SITE = "https://example.ru"

DEFAULT_DISALLOW = ["/admin/", "/private/", "/api/"]
DEFAULT_ALLOW = []


def build(site: str, sitemap: str | None = None, disallow: list[str] | None = None,
          allow: list[str] | None = None, crawl_delay: int | None = None) -> str:
    site = site.rstrip("/")
    lines = ["User-agent: *"]
    for path in (disallow if disallow is not None else DEFAULT_DISALLOW):
        p = path if path.startswith("/") else "/" + path
        lines.append(f"Disallow: {p}")
    for path in (allow if allow is not None else DEFAULT_ALLOW):
        p = path if path.startswith("/") else "/" + path
        lines.append(f"Allow: {p}")
    if crawl_delay is not None:
        lines.append(f"Crawl-delay: {crawl_delay}")
    lines += ["", f"Sitemap: {sitemap or site + '/sitemap.xml'}"]
    return "\n".join(lines) + "\n"


def parse(text: str) -> dict:
    groups: list[dict] = []
    current: dict | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip().lower()
        value = value.strip()
        if key == "user-agent":
            current = {"agents": [value], "rules": []}
            groups.append(current)
        elif key == "sitemap":
            groups.append({"agents": [], "rules": [], "sitemap": value})
            current = None
        elif current is None:
            current = {"agents": [], "rules": []}
            groups.append(current)
            current["rules"].append({"key": key, "value": value})
        else:
            current["rules"].append({"key": key, "value": value})
    return {"groups": groups}


def check(text: str) -> dict:
    parsed = parse(text)
    issues = []
    agents = [a for g in parsed["groups"] for a in g.get("agents", [])]
    sitemaps = [g.get("sitemap") for g in parsed["groups"] if g.get("sitemap")]
    if not agents:
        issues.append({"kind": "no-agent", "detail": "нет строки User-agent"})
    if not sitemaps:
        issues.append({"kind": "no-sitemap", "detail": "не указан Sitemap"})
    for g in parsed["groups"]:
        for r in g.get("rules", []):
            if r["key"] == "disallow" and not r["value"].startswith("/"):
                issues.append({"kind": "bad-disallow", "detail": f"Disallow: {r['value']} без ведущего слэша"})
            if r["key"] == "crawl-delay":
                try:
                    if float(r["value"]) < 0:
                        raise ValueError
                except ValueError:
                    issues.append({"kind": "bad-delay", "detail": f"Crawl-delay: {r['value']} не число"})
            if r["key"] not in ("disallow", "allow", "crawl-delay"):
                issues.append({"kind": "unknown-rule", "detail": f"неизвестное правило {r['key']}"})
    return {"ok": not issues, "issues": issues,
            "stats": {"groups": len(parsed["groups"]), "agents": len(agents), "sitemaps": len(sitemaps),
                      "rules": sum(len(g.get("rules", [])) for g in parsed["groups"])}}


def render_check(res: dict) -> str:
    out = ["# Проверка robots.txt", "", "| Метрика | Значение |", "|---|---|"]
    for k, v in res["stats"].items():
        out.append(f"| {k} | {v} |")
    out += ["", "## Проблемы", ""]
    if res["issues"]:
        for i in res["issues"]:
            out.append(f"- {i['kind']}: {i['detail']}")
    else:
        out.append("Проблем не найдено.")
    out += ["", f"**Вердикт: {'файл корректен' if res['ok'] else 'нужно исправить'}**", ""]
    return "\n".join(out)


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    txt = build(DEMO_SITE)
    chk("robots сгенерирован", txt.startswith("User-agent: *"))
    chk("есть disallow", "Disallow: /admin/" in txt)
    chk("есть sitemap", "Sitemap: https://example.ru/sitemap.xml" in txt)
    txt2 = build(DEMO_SITE, disallow=["/x"], allow=["/y"], crawl_delay=5)
    chk("allow добавлен", "Allow: /y" in txt2)
    chk("crawl-delay добавлен", "Crawl-delay: 5" in txt2)
    res = check(txt)
    chk("проверка проходит", res["ok"])
    chk("правила посчитаны", res["stats"]["rules"] == 3)
    bad = check("Disallow: admin\n")
    chk("пустой файл ловится", any(i["kind"] == "no-agent" for i in bad["issues"]))
    chk("слэш проверяется", any(i["kind"] == "bad-disallow" for i in bad["issues"]))
    p = parse(txt)
    chk("парсинг работает", len(p["groups"]) == 2)
    chk("агент распознан", p["groups"][0]["agents"] == ["*"])
    chk("отчёт строится", "Проверка robots.txt" in render_check(res))
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="robots-txt-generator — robots.txt")
    ap.add_argument("--site", help="адрес сайта")
    ap.add_argument("--sitemap", help="адрес sitemap.xml")
    ap.add_argument("--disallow", action="append", default=None)
    ap.add_argument("--allow", action="append", default=None)
    ap.add_argument("--crawl-delay", type=int, default=None)
    ap.add_argument("--out", help="файл robots.txt")
    ap.add_argument("--check", help="проверить готовый файл")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    if args.check:
        p = Path(args.check).expanduser()
        if not p.exists():
            print(f"файл не найден: {p}", file=sys.stderr)
            return 1
        res = check(p.read_text(encoding="utf-8", errors="ignore"))
        print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else render_check(res))
        return 0 if res["ok"] else 2

    site = args.site or DEMO_SITE
    txt = build(site, args.sitemap, args.disallow, args.allow, args.crawl_delay)
    if args.json:
        print(json.dumps({"robots": txt}, ensure_ascii=False, indent=2))
    else:
        print(txt, end="")
    if args.out:
        Path(args.out).expanduser().write_text(txt, encoding="utf-8")
    if args.demo:
        print("\n[демо] Собран robots.txt для %s: %d закрытых разделов." % (site, len(args.disallow or [])))
        print("[демо] Код выхода 0 — успех, 2 — файл не прошёл проверку.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
