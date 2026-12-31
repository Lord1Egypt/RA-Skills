#!/usr/bin/env python3
"""semver-check — разбор, сравнение и проверка версий по SemVer 2.0.0.

Использование:
    python3 semver_check.py --check 1.2.3 1.2.4-beta.1
    python3 semver_check.py --file versions.txt --range '>=1.2.0 <2.0.0'
    python3 semver_check.py --bump minor --version 1.2.3
    python3 semver_check.py --demo

Что делает:
  1) Разбирает версии MAJOR.MINOR.PATCH с пре-релизом и билд-метаданными.
  2) Сравнивает версии по правилам приоритета SemVer.
  3) Проверяет список версий на валидность, дубли и порядок.
  4) Проверяет попадание версии в диапазон с операторами =, >, <, >=, <=, ^, ~.
  5) Предлагает следующий bump: major / minor / patch.
  Код выхода: 0 — успех, 2 — найдены невалидные версии, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SEMVER_RE = re.compile(
    r"^(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\.(?P<patch>0|[1-9]\d*)"
    r"(?:-(?P<pre>(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*)"
    r"(?:\.(?:0|[1-9]\d*|\d*[a-zA-Z-][0-9a-zA-Z-]*))*))?"
    r"(?:\+(?P<build>[0-9a-zA-Z-]+(?:\.[0-9a-zA-Z-]+)*))?$"
)
RANGE_RE = re.compile(r"^(?P<op><=|>=|<|>|=|\^|~)?\s*(?P<ver>.+)$")


class Version:
    def __init__(self, raw: str):
        self.raw = raw
        m = SEMVER_RE.match(raw.strip())
        if not m:
            raise ValueError(f"невалидная версия: {raw}")
        self.major = int(m.group("major"))
        self.minor = int(m.group("minor"))
        self.patch = int(m.group("patch"))
        pre = m.group("pre")
        self.pre = pre.split(".") if pre else []
        self.build = m.group("build")

    def core(self) -> tuple[int, int, int]:
        return (self.major, self.minor, self.patch)

    def _pre_key(self) -> list[tuple[int, int, str]]:
        key: list[tuple[int, int, str]] = []
        for part in self.pre:
            if part.isdigit():
                key.append((0, int(part), ""))
            else:
                key.append((1, 0, part))
        return key

    def precedence_key(self) -> tuple:
        # версия без пре-релиза выше версии с пре-релизом
        if not self.pre:
            return (self.core(), 1, [])
        return (self.core(), 0, self._pre_key())

    def __eq__(self, other) -> bool:
        return self.precedence_key() == other.precedence_key()

    def __lt__(self, other) -> bool:
        return self.precedence_key() < other.precedence_key()

    def __gt__(self, other) -> bool:
        return self.precedence_key() > other.precedence_key()

    def __ge__(self, other) -> bool:
        return self.precedence_key() >= other.precedence_key()

    def __le__(self, other) -> bool:
        return self.precedence_key() <= other.precedence_key()

    def __hash__(self) -> int:
        return hash(str(self.precedence_key()))

    def __repr__(self) -> str:
        return self.raw

    def bump(self, level: str) -> "Version":
        if level == "major":
            return Version(f"{self.major + 1}.0.0")
        if level == "minor":
            return Version(f"{self.major}.{self.minor + 1}.0")
        if level == "patch":
            return Version(f"{self.major}.{self.minor}.{self.patch + 1}")
        raise ValueError(f"неизвестный уровень: {level}")


def parse(raw: str) -> Version:
    return Version(raw.strip().lstrip("vV"))


def cmp_versions(a: Version, b: Version) -> int:
    if a < b:
        return -1
    if a > b:
        return 1
    return 0


def satisfies(version: Version, spec: str) -> bool:
    spec = spec.strip()
    if not spec:
        return False
    for part in spec.split():
        m = RANGE_RE.match(part)
        if not m:
            return False
        op = m.group("op") or "="
        target = parse(m.group("ver"))
        if op == "=":
            if not (version == target):
                return False
        elif op == ">":
            if not (version > target):
                return False
        elif op == ">=":
            if not (version >= target):
                return False
        elif op == "<":
            if not (version < target):
                return False
        elif op == "<=":
            if not (version <= target):
                return False
        elif op == "^":
            if version < target:
                return False
            if target.major > 0:
                if version.major != target.major:
                    return False
            elif target.minor > 0:
                if version.major != 0 or version.minor != target.minor:
                    return False
            elif version.core() != target.core():
                return False
        elif op == "~":
            if version < target:
                return False
            if version.major != target.major or version.minor != target.minor:
                return False
        else:
            return False
    return True


def check_list(versions: list[str], spec: str | None) -> dict:
    parsed: list[Version] = []
    invalid: list[str] = []
    for raw in versions:
        try:
            parsed.append(parse(raw))
        except ValueError:
            invalid.append(raw)
    duplicates = sorted({v.raw for v in parsed if sum(1 for x in parsed if x.raw == v.raw) > 1})
    sorted_ok = True
    for a, b in zip(parsed, parsed[1:]):
        if a > b:
            sorted_ok = False
            break
    out_of_range = [v.raw for v in parsed if spec and not satisfies(v, spec)]
    return {
        "total": len(versions),
        "valid": len(parsed),
        "invalid": invalid,
        "duplicates": duplicates,
        "sorted_ascending": sorted_ok,
        "range": spec,
        "out_of_range": out_of_range,
        "latest": max(parsed).raw if parsed else "",
        "ok": not invalid and not duplicates and not out_of_range,
    }


def render(res: dict, cmp_info: list[str] | None = None) -> str:
    out = ["# Проверка версий", ""]
    out.append(f"Всего версий: {res['total']}, валидных: {res['valid']}.")
    out.append("")
    out.append("| Проверка | Результат |")
    out.append("|---|---|")
    out.append(f"| Невалидные версии | {', '.join(res['invalid']) if res['invalid'] else 'нет'} |")
    out.append(f"| Дубли | {', '.join(res['duplicates']) if res['duplicates'] else 'нет'} |")
    out.append(f"| Порядок по возрастанию | {'да' if res['sorted_ascending'] else 'нет'} |")
    if res["range"]:
        out.append(f"| Вне диапазона {res['range']} | "
                   f"{', '.join(res['out_of_range']) if res['out_of_range'] else 'нет'} |")
    out.append(f"| Последняя версия | {res['latest'] or '—'} |")
    out.append("")
    if cmp_info:
        out.append("## Сравнение")
        out.append("")
        for line in cmp_info:
            out.append(f"- {line}")
        out.append("")
    return "\n".join(out)


DEMO_VERSIONS = ["1.2.3", "1.2.4-beta.1", "1.10.0", "2.0.0"]


def _self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    v = parse("1.2.3")
    check("версия разобрана", v.major == 1 and v.minor == 2 and v.patch == 3)
    check("пре-релиз разобран", parse("1.2.4-beta.1").pre == ["beta", "1"])
    check("билд разобран", parse("1.2.3+build.5").build == "build.5")
    check("префикс v отброшен", parse("v1.2.3").core() == (1, 2, 3))
    try:
        parse("1.2")
        check("невалидная версия ловится", False)
    except ValueError:
        check("невалидная версия ловится", True)

    check("равенство версий", parse("1.2.3") == parse("1.2.3"))
    check("сравнение больше", parse("1.2.4") > parse("1.2.3"))
    check("сравнение меньше", parse("1.2.3") < parse("1.10.0"))
    check("пре-релиз ниже релиза", parse("1.2.4-beta.1") < parse("1.2.4"))
    check("нумераческий пре-релиз ниже буквенного", parse("1.0.0-1") < parse("1.0.0-alpha"))
    check("билд не влияет на приоритет", parse("1.0.0+a") == parse("1.0.0+b"))

    check("диапазон =", satisfies(parse("1.2.3"), "=1.2.3"))
    check("диапазон >=", satisfies(parse("1.5.0"), ">=1.2.0"))
    check("диапазон <", satisfies(parse("1.1.0"), "<1.2.0"))
    check("диапазон не попадает", not satisfies(parse("3.0.0"), "<2.0.0"))
    check("caret в пределах мажора", satisfies(parse("1.9.9"), "^1.2.0"))
    check("caret не переходит мажор", not satisfies(parse("2.0.0"), "^1.2.0"))
    check("tilde в пределах минор", satisfies(parse("1.2.9"), "~1.2.0"))
    check("tilde не переходит минор", not satisfies(parse("1.3.0"), "~1.2.0"))
    check("составной диапазон", satisfies(parse("1.5.0"), ">=1.2.0 <2.0.0"))

    check("bump major", parse("1.2.3").bump("major").raw == "2.0.0")
    check("bump minor", parse("1.2.3").bump("minor").raw == "1.3.0")
    check("bump patch", parse("1.2.3").bump("patch").raw == "1.2.4")

    res = check_list(DEMO_VERSIONS, ">=1.0.0")
    check("список разобран", res["valid"] == 4)
    check("все версии в диапазоне", not res["out_of_range"])
    check("последняя версия", res["latest"] == "2.0.0")
    bad = check_list(["1.0.0", "oops", "1.0.0"], None)
    check("невалидная найдена", bad["invalid"] == ["oops"])
    check("дубли найдены", bad["duplicates"] == ["1.0.0"])
    check("вердикт не ок", bad["ok"] is False)
    check("рендер работает", "Проверка версий" in render(res))
    check("json сериализуется", isinstance(json.dumps(res, ensure_ascii=False), str))

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="semver-check — проверка версий SemVer")
    ap.add_argument("--check", nargs="*", help="версии для проверки")
    ap.add_argument("--file", help="файл со списком версий (по одной в строке)")
    ap.add_argument("--range", dest="rng", help="диапазон, например '>=1.2.0 <2.0.0'")
    ap.add_argument("--bump", choices=["major", "minor", "patch"], help="следующий bump")
    ap.add_argument("--version", help="версия для bump")
    ap.add_argument("--compare", nargs=2, help="две версии для сравнения")
    ap.add_argument("--json", action="store_true", help="вывести JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    versions: list[str] = []
    cmp_info: list[str] = []
    if args.demo:
        versions = DEMO_VERSIONS
    else:
        versions = list(args.check or [])
        if args.file:
            p = Path(args.file).expanduser()
            if not p.is_file():
                print(f"Файл не найден: {p}", file=sys.stderr)
                return 1
            versions += [l.strip() for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
        if not versions and not args.compare and not args.bump:
            ap.print_help()
            return 1

    if args.compare:
        try:
            a, b = parse(args.compare[0]), parse(args.compare[1])
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        c = cmp_versions(a, b)
        cmp_info.append(f"{a.raw} vs {b.raw}: " +
                        ("равны" if c == 0 else (f"{a.raw} меньше" if c < 0 else f"{a.raw} больше")))

    if args.bump:
        if not args.version:
            print("Для --bump нужен --version", file=sys.stderr)
            return 1
        try:
            v = parse(args.version)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 1
        cmp_info.append(f"Следующий {args.bump}: {v.bump(args.bump).raw}")

    res = check_list(versions, args.rng)
    if args.json:
        print(json.dumps({"check": res, "compare": cmp_info}, ensure_ascii=False, indent=2))
    else:
        print(render(res, cmp_info))
    if args.demo:
        return 0
    return 0 if res["ok"] else 2


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
