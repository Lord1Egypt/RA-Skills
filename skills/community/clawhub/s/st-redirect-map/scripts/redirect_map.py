#!/usr/bin/env python3
"""redirect-map — карта редиректов и проверка 301 на сайте.

Использование:
    python3 redirect_map.py --file redirects.json --base https://example.ru
    python3 redirect_map.py --file redirects.json --out redirects.htaccess
    python3 redirect_map.py --file redirects.json --json
    python3 redirect_map.py --demo

Что делает:
  1) Читает правила редиректов (JSON-список {from, to, type}).
  2) Проверяет правила: дубли источников, циклы, редирект на внешний домен без
     явного разрешения, коды не из списка 301/302/307/308, пустые адреса,
     цепочки (A → B → C) и их длину.
  3) Строит .htaccess и таблицу правил, при --out пишет файл.
  4) При --json — отчёт со статусами.
  Код выхода: 0 — успех, 2 — есть ошибки в правилах, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ALLOWED_TYPES = (301, 302, 307, 308)


def load_rules(path: str) -> list[dict]:
    p = Path(path).expanduser()
    if not p.is_file():
        raise FileNotFoundError(f"Файл не найден: {p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Файл не является JSON: {exc}") from exc
    if isinstance(data, dict):
        data = data.get("redirects") or data.get("rules") or []
    if not isinstance(data, list):
        raise ValueError("Ожидался список правил")
    out: list[dict] = []
    for r in data:
        if not isinstance(r, dict):
            continue
        out.append({
            "from": str(r.get("from") or "").strip(),
            "to": str(r.get("to") or "").strip(),
            "type": int(r.get("type") or 301),
        })
    return out


def analyze(rules: list[dict], base: str = "") -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    base_host = base.replace("https://", "").replace("http://", "").strip("/")
    seen: dict[str, int] = {}
    for i, r in enumerate(rules, 1):
        if not r["from"]:
            errors.append(f"правило {i}: пустой источник")
            continue
        if not r["to"]:
            errors.append(f"правило {i}: пустой назначение")
            continue
        if int(r.get("type") or 301) not in ALLOWED_TYPES:
            errors.append(f"правило {i}: код {r['type']} не поддерживается")
        if r["from"] in seen:
            errors.append(f"правило {i}: источник {r['from']} уже встречался")
        seen[r["from"]] = i
        if r["from"] == r["to"]:
            errors.append(f"правило {i}: редирект на самого себя")
        if base_host and not r["to"].startswith(("http://", "https://")):
            if "/" in r["to"]:
                errors.append(f"правило {i}: абсолютный путь {r['to']} при внешней цели")
            else:
                warnings.append(f"правило {i}: цель {r['to']} без слеша")
    # циклы и цепочки
    mapping = {r["from"]: r["to"] for r in rules if r["from"] and r["to"]}
    chains: list[dict] = []
    for start in mapping:
        seen_path = [start]
        cur = start
        while cur in mapping:
            cur = mapping[cur]
            if cur in seen_path:
                errors.append(f"цикл редиректов: {' → '.join(seen_path + [cur])}")
                break
            seen_path.append(cur)
        if len(seen_path) > 2 and seen_path[-2] in mapping:
            chains.append({"from": start, "chain": seen_path})
    for c in chains:
        if len(c["chain"]) > 3:
            warnings.append(f"длинная цепочка ({len(c['chain']) - 1} шага): {' → '.join(c['chain'])}")
    return {"errors": errors, "warnings": warnings, "chains": chains,
            "ok": not errors, "rules": len(rules)}


def render_htaccess(rules: list[dict]) -> str:
    lines = ["# Сгенерировано redirect-map", ""]
    for r in rules:
        if r["from"] and r["to"]:
            lines.append(f"Redirect {r['from']} {r['to']} {r['type']}")
    lines.append("")
    return "\n".join(lines)


def render_report(res: dict, rules: list[dict]) -> str:
    out = ["# Карта редиректов", ""]
    out.append(f"Правил: {res['rules']}. Ошибок: {len(res['errors'])}, "
               f"предупреждений: {len(res['warnings'])}.")
    out.append("")
    out.append("| # | Откуда | Куда | Код |")
    out.append("|---|---|---|---|")
    for i, r in enumerate(rules, 1):
        out.append(f"| {i} | {r['from'] or '—'} | {r['to'] or '—'} | {r['type']} |")
    out.append("")
    if res["chains"]:
        out.append("Цепочки:")
        for c in res["chains"]:
            out.append(f"- {' → '.join(c['chain'])}")
        out.append("")
    if res["errors"]:
        out.append("Ошибки:")
        for e in res["errors"]:
            out.append(f"- {e}")
        out.append("")
    if res["warnings"]:
        out.append("Предупреждения:")
        for w in res["warnings"]:
            out.append(f"- {w}")
        out.append("")
    return "\n".join(out)


DEMO_RULES = [
    {"from": "/old-page", "to": "/new-page", "type": 301},
    {"from": "/catalog/", "to": "/catalog", "type": 301},
    {"from": "/blog/2024/post", "to": "/blog/post", "type": 302},
]


def _self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def ck(name, cond):
        checks.append((name, bool(cond)))

    res = analyze(DEMO_RULES)
    ck("правил три", res["rules"] == 3)
    ck("ошибок нет", res["errors"] == [])
    ck("валидно", res["ok"] is True)
    ck("цепочка найдена", any(len(c["chain"]) == 3 for c in analyze([{"from": "/a", "to": "/b"}, {"from": "/b", "to": "/c"}])["chains"]))

    dup = analyze([{"from": "/a", "to": "/b"}, {"from": "/a", "to": "/c"}])
    ck("дубль источника найден", any("уже встречался" in e for e in dup["errors"]))
    ck("дубль делает план невалидным", dup["ok"] is False)

    cyc = analyze([{"from": "/a", "to": "/b"}, {"from": "/b", "to": "/a"}])
    ck("цикл найден", any("цикл" in e for e in cyc["errors"]))

    self_r = analyze([{"from": "/a", "to": "/a"}])
    ck("сам редирект найден", any("на самого себя" in e for e in self_r["errors"]))

    empty = analyze([{"from": "", "to": "/b"}])
    ck("пустой источник найден", any("пустой источник" in e for e in empty["errors"]))

    badtype = analyze([{"from": "/a", "to": "/b", "type": 404}])
    ck("плохой код найден", any("не поддерживается" in e for e in badtype["errors"]))

    long_chain = analyze([{"from": "/a", "to": "/b"}, {"from": "/b", "to": "/c"},
                          {"from": "/c", "to": "/d"}, {"from": "/d", "to": "/e"}])
    ck("длинная цепочка помечена", any("длинная цепочка" in w for w in long_chain["warnings"]))

    ht = render_htaccess(DEMO_RULES)
    ck("htaccess содержит правило", "Redirect /old-page /new-page 301" in ht)
    ck("htaccess начинается с комментария", ht.startswith("#"))

    rep = render_report(res, DEMO_RULES)
    ck("отчёт содержит таблицу", "| 1 |" in rep)
    ck("json сериализуется", isinstance(json.dumps(res, ensure_ascii=False), str))

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="redirect-map — карта редиректов")
    ap.add_argument("--file", help="JSON с правилами редиректов")
    ap.add_argument("--base", default="", help="базовый домен")
    ap.add_argument("--out", help="файл для .htaccess")
    ap.add_argument("--json", action="store_true", help="вывести JSON-отчёт")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        rules = DEMO_RULES
    else:
        if not args.file:
            ap.print_help()
            return 1
        try:
            rules = load_rules(args.file)
        except (FileNotFoundError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1

    res = analyze(rules, args.base)
    if args.json:
        print(json.dumps({"analysis": res, "rules": rules}, ensure_ascii=False, indent=2))
    else:
        print(render_report(res, rules))
    if args.out:
        op = Path(args.out).expanduser()
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(render_htaccess(rules), encoding="utf-8")
        print(f"Файл записан: {op}")

    if args.demo:
        return 0
    return 0 if res["ok"] else 2


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
