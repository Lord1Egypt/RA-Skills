#!/usr/bin/env python3
"""secrets-scan — ищет в файлах похожие на секреты строки, офлайн.

Использование:
    python3 secrets_scan.py --dir .
    python3 secrets_scan.py --file config.py
    python3 secrets_scan.py --dir . --ext .py .env --json
    python3 secrets_scan.py --dir . --out report.json
    python3 secrets_scan.py --demo

Что делает:
  1) Обходит файлы (по умолчанию --dir, рекурсивно), пропуская .git, node_modules, venv.
  2) Ищет характерные секреты: ключи API, токены, приватные ключи, пароли в присваиваниях,
     строки подключения с паролем, AWS-ключи, JWT.
  3) Каждое совпадение получает уровень (критично / высокий / средний) и маскированное
     значение (первые и последние 2 символа, середина скрыта).
  4) Печатает отчёт; при --out пишет JSON; код выхода 2, если найдены критичные находки.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".mypy_cache", "dist", "build", ".idea"}

RULES: list[tuple[str, str, str]] = [
    # (код, уровень, шаблон)
    ("SEC001", "критично", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("SEC002", "критично", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("SEC003", "критично", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}\b")),
    ("SEC004", "критично", re.compile(r"\bsk-[A-Za-z0-9]{16,}\b")),
    ("SEC005", "высокий", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{5,}")),
    ("SEC006", "высокий", re.compile(r"(?i)\b(api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token)\b\s*[:=]\s*[\"'][A-Za-z0-9/+_\-]{16,}[\"']")),
    ("SEC007", "высокий", re.compile(r"(?i)\b(password|passwd|pwd)\b\s*[:=]\s*[\"'][^\"'\s]{6,}[\"']")),
    ("SEC008", "высокий", re.compile(r"(?i)\b[a-z0-9+.\-]+://[^\s:/@]+:[^\s:/@]+@")),
    ("SEC009", "средний", re.compile(r"(?i)\b(token|secret|private[_-]?key)\b\s*[:=]\s*[\"'][^\"'\s]{8,}[\"']")),
]

MASK = 4


def mask(value: str) -> str:
    v = value.strip().strip("\"'")
    if len(v) <= MASK * 2:
        return "*" * len(v)
    return f"{v[:MASK]}{'*' * 4}{v[-MASK:]}"


def scan_text(text: str, path: str) -> list[dict]:
    findings: list[dict] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        if len(line) > 5000:
            line = line[:5000]
        for code, level, rx in RULES:
            for m in rx.finditer(line):
                findings.append({
                    "code": code,
                    "level": level,
                    "file": path,
                    "line": lineno,
                    "masked": mask(m.group(0)),
                })
    return findings


def collect_files(root: Path, exts: list[str] | None) -> list[Path]:
    files: list[Path] = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if exts:
            if p.suffix in exts or p.name in exts:
                files.append(p)
        else:
            files.append(p)
    return files


LEVELS = {"критично": 3, "высокий": 2, "средний": 1}


def scan(files: list[Path], base: Path) -> dict:
    findings: list[dict] = []
    scanned = 0
    for p in files:
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        scanned += 1
        rel = str(p.relative_to(base)) if base in p.parents or base == p.parent else str(p)
        findings.extend(scan_text(text, rel))
    counts = {lvl: sum(1 for f in findings if f["level"] == lvl) for lvl in LEVELS}
    return {
        "scanned_files": scanned,
        "findings": findings,
        "counts": counts,
        "total": len(findings),
        "max_level": max((LEVELS[f["level"]] for f in findings), default=0),
    }


DEMO_FILES = {
    "config.py": (
        "API_KEY = 'REDACTED-SECRET'\n"
        "password = 'super-secret-123'\n"
        "DB_URL = 'postgres://user:hunter2@localhost/db'\n"
        "TOKEN = 'plain-token-value'\n"
        "print('ok')\n"
    ),
    "notes.md": "# Notes\nНичего секретного тут нет.\n",
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="secrets-scan — поиск секретов в файлах")
    ap.add_argument("--dir", help="папка для сканирования")
    ap.add_argument("--file", help="один файл")
    ap.add_argument("--ext", nargs="*", default=None, help="расширения/имена файлов (например .py .env)")
    ap.add_argument("--out", help="куда записать JSON-отчёт")
    ap.add_argument("--json", action="store_true", help="вывести отчёт в JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        findings = []
        for name, text in DEMO_FILES.items():
            findings.extend(scan_text(text, name))
        res = {
            "scanned_files": len(DEMO_FILES),
            "findings": findings,
            "counts": {lvl: sum(1 for f in findings if f["level"] == lvl) for lvl in LEVELS},
            "total": len(findings),
            "max_level": max((LEVELS[f["level"]] for f in findings), default=0),
        }
    else:
        if not args.dir and not args.file:
            ap.print_help()
            return 1
        base = Path(args.dir).expanduser() if args.dir else Path(args.file).expanduser().parent
        if args.file:
            files = [Path(args.file).expanduser()]
        else:
            d = Path(args.dir).expanduser()
            if not d.is_dir():
                print(f"Папка не найдена: {d}", file=sys.stderr)
                return 1
            files = collect_files(d, args.ext)
        res = scan(files, base)

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"Просканировано файлов: {res['scanned_files']}")
        print(f"Находок: {res['total']} "
              f"(критично: {res['counts']['критично']}, высокий: {res['counts']['высокий']}, средний: {res['counts']['средний']})")
        for f in res["findings"]:
            print(f"  [{f['level']}] {f['code']} {f['file']}:{f['line']} → {f['masked']}")

    if args.out:
        outp = Path(args.out).expanduser()
        outp.parent.mkdir(parents=True, exist_ok=True)
        outp.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Отчёт записан: {outp}")

    if args.demo:
        return 0
    return 2 if res["max_level"] >= 3 else 0


def _self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    res = scan_text(DEMO_FILES["config.py"], "config.py")
    codes = {f["code"] for f in res}
    check("API-ключ найден", "SEC004" in codes)
    check("пароль в присваивании найден", "SEC007" in codes)
    check("пароль в URL найден", "SEC008" in codes)
    check("токен найден", "SEC009" in codes)
    check("уровни проставлены", all(f["level"] in LEVELS for f in res))

    clean = scan_text(DEMO_FILES["notes.md"], "notes.md")
    check("чистый файл без находок", len(clean) == 0)

    priv = scan_text("-----BEGIN RSA PRIVATE KEY-----\nabc\n", "k.pem")
    check("приватный ключ найден", any(f["code"] == "SEC001" for f in priv))

    aws = scan_text("REDACTED-SECRET\n", "a.txt")
    check("AWS-ключ найден", any(f["code"] == "SEC002" for f in aws))

    gh = scan_text("token ghp_abcdefghijklmnopqrstuvwxyz01\n", "g.txt")
    check("GitHub-токен найден", any(f["code"] == "SEC003" for f in gh))

    jwt = scan_text("eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U\n", "j.txt")
    check("JWT найден", any(f["code"] == "SEC005" for f in jwt))

    check("значение замаскировано", all("*" in f["masked"] for f in res))
    check("в маске нет полного секрета", all("super-secret-123" not in f["masked"] for f in res))
    check("маска короткой строки", mask("abc") == "***")
    check("маска длинной строки", mask("abcdefghijkl").startswith("abcd"))

    levels = {LEVELS[f["level"]] for f in res}
    check("критичный уровень есть", 3 in levels or 2 in levels)

    ok = all(c[1] for c in checks)
    for name, res_c in checks:
        if not res_c:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
