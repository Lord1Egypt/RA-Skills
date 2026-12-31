#!/usr/bin/env python3
"""pr-description — сборка и проверка описания проекта.

Использование:
    python3 pr_description.py --input meta.json --out DESCRIPTION.md
    python3 pr_description.py --scan ./project --check DESCRIPTION.md
    python3 pr_description.py --demo
    python3 pr_description.py --self-test

Формат meta.json:
{
  "name": "szhmi-csv-cleaner",
  "tagline": "Чистит CSV от мусора",
  "features": ["убирает дубликаты", "нормализует даты"],
  "install": "pip install szhmi-csv-cleaner",
  "usage": "csv-cleaner data.csv",
  "license": "MIT"
}
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED_SECTIONS = ["## Назначение", "## Возможности", "## Установка", "## Использование"]
MAX_CHARS = 8000

DEMO_META = {
    "name": "szhmi-example",
    "tagline": "Пример пакета для проверки сборки описания",
    "features": ["первая возможность", "вторая возможность", "третья возможность"],
    "install": "pip install szhmi-example",
    "usage": "example --help",
    "license": "MIT",
}

DEMO_TEXT = """# szhmi-example

## Назначение

Пример пакета для проверки сборки описания.

## Возможности

- первая возможность
- вторая возможность

## Установка

pip install szhmi-example

## Использование

example --help
"""


def load_meta(path: str | None) -> dict:
    if not path:
        return json.loads(json.dumps(DEMO_META))
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"файл не найден: {p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("ожидался JSON-объект")
    return data


def build_description(meta: dict) -> str:
    name = str(meta.get("name", "проект")).strip() or "проект"
    out = [f"# {name}", ""]
    tagline = str(meta.get("tagline", "")).strip()
    if tagline:
        out += [tagline, ""]
    out += ["## Назначение", ""]
    purpose = str(meta.get("purpose", "")).strip() or tagline or "Описание не задано."
    out += [purpose, ""]
    out += ["## Возможности", ""]
    features = meta.get("features", []) or []
    if features:
        out += [f"- {str(f).strip()}" for f in features]
    else:
        out.append("- не указано")
    out += ["", "## Установка", ""]
    out += ["```bash", str(meta.get("install", "")).strip() or "# команда не задана", "```", ""]
    out += ["## Использование", ""]
    out += ["```bash", str(meta.get("usage", "")).strip() or "# пример не задан", "```", ""]
    if meta.get("license"):
        out += ["## Лицензия", "", str(meta["license"]), ""]
    return "\n".join(out)


def check_description(text: str) -> dict:
    issues = []
    for sec in REQUIRED_SECTIONS:
        if sec not in text:
            issues.append({"kind": "missing-section", "detail": f"нет раздела {sec}"})
    if len(text) > MAX_CHARS:
        issues.append({"kind": "too-long", "detail": f"длина {len(text)} символов при лимите {MAX_CHARS}"})
    features = re.findall(r"^-\s+.+$", text, re.M)
    if len(features) < 3:
        issues.append({"kind": "few-features", "detail": f"пунктов возможностей: {len(features)} (нужно минимум 3)"})
    if not re.search(r"^#\s+\S", text, re.M):
        issues.append({"kind": "no-title", "detail": "нет заголовка первого уровня"})
    if "http://" in text or "https://" in text:
        issues.append({"kind": "external-link", "detail": "в описании есть внешняя ссылка"})
    return {"issues": issues, "ok": not issues,
            "stats": {"chars": len(text), "words": len(text.split()),
                      "features": len(features),
                      "sections": sum(1 for s in REQUIRED_SECTIONS if s in text)}}


def scan_project(path: str) -> dict:
    p = Path(path).expanduser()
    if not p.exists():
        raise FileNotFoundError(f"путь не найден: {p}")
    files = []
    dirs = set()
    if p.is_file():
        files = [p.name]
    else:
        for f in sorted(p.rglob("*")):
            if any(part in {".git", "__pycache__", "node_modules", ".venv"} for part in f.parts):
                continue
            if f.is_file():
                files.append(str(f.relative_to(p)))
            else:
                dirs.add(str(f.relative_to(p)))
    py = [f for f in files if f.endswith(".py")]
    return {"root": str(p), "files": files, "dirs": sorted(dirs),
            "python_files": py, "count": len(files)}


def render_check(res: dict) -> str:
    out = ["# Проверка описания", "", "| Метрика | Значение |", "|---|---|"]
    for k, v in res["stats"].items():
        out.append(f"| {k} | {v} |")
    out += ["", "## Замечания", ""]
    if res["issues"]:
        out += ["| Тип | Описание |", "|---|---|"]
        for i in res["issues"]:
            out.append(f"| {i['kind']} | {i['detail']} |")
    else:
        out.append("Замечаний нет.")
    out += ["", f"**Готовность: {'готово' if res['ok'] else 'доработать'}**", ""]
    return "\n".join(out)


def self_test() -> int:
    checks = []

    def chk(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    d = build_description(DEMO_META)
    chk("описание собрано", d.startswith("# szhmi-example"))
    chk("есть раздел назначения", "## Назначение" in d)
    chk("есть раздел возможностей", "## Возможности" in d)
    chk("есть раздел установки", "## Установка" in d)
    chk("есть раздел использования", "## Использование" in d)
    chk("пункты возможностей на месте", d.count("\n- ") >= 3)
    chk("проверка полного описания проходит", check_description(d)["ok"])
    bad = check_description("# пусто\n")
    chk("пустое описание не проходит", not bad["ok"])
    chk("недостаток пунктов ловится", any(i["kind"] == "few-features" for i in bad["issues"]))
    tmp = Path("/tmp/pr_project")
    tmp.mkdir(exist_ok=True)
    (tmp / "a.py").write_text("print(1)\n", encoding="utf-8")
    (tmp / "b.txt").write_text("x", encoding="utf-8")
    sc = scan_project(str(tmp))
    chk("скан находит файлы", sc["count"] == 2)
    chk("скан находит python-файлы", sc["python_files"] == ["a.py"])
    chk("отчёт строится", "Проверка описания" in render_check(bad))
    chk("всего проверок не меньше 10", len(checks) >= 10)

    passed = sum(1 for _, ok in checks if ok)
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + f" {name}")
    print(f"PASS {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="pr-description — описание проекта")
    ap.add_argument("--input", help="JSON с данными проекта")
    ap.add_argument("--out", help="файл для описания")
    ap.add_argument("--check", help="файл описания для проверки")
    ap.add_argument("--scan", help="папка проекта для сканирования")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    if args.scan:
        try:
            sc = scan_project(args.scan)
        except FileNotFoundError as e:
            print(str(e), file=sys.stderr)
            return 1
        print(json.dumps(sc, ensure_ascii=False, indent=2))
        if not args.check and not args.input:
            return 0

    if args.demo:
        meta, text = DEMO_META, DEMO_TEXT
    else:
        try:
            meta = load_meta(args.input)
        except (FileNotFoundError, json.JSONDecodeError, ValueError) as e:
            print(f"ошибка входных данных: {e}", file=sys.stderr)
            return 1
        text = ""
        if args.check:
            p = Path(args.check).expanduser()
            if not p.exists():
                print(f"файл не найден: {p}", file=sys.stderr)
                return 1
            text = p.read_text(encoding="utf-8", errors="ignore")

    if args.check:
        res = check_description(text)
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(render_check(res))
        return 0 if res["ok"] else 2

    desc = build_description(meta)
    if args.json:
        print(json.dumps({"description": desc}, ensure_ascii=False, indent=2))
    else:
        print(desc)
    if args.out:
        Path(args.out).expanduser().write_text(desc, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
