#!/usr/bin/env python3
"""Универсальная самопроверка навыка: файлы навыка + запуск скрипта.

Запуск: python3 <script.py> --self-test
Вывод: PASS N/N
"""
import os
import re
import subprocess
import sys


def _run(args):
    try:
        p = subprocess.run([sys.executable] + args, capture_output=True, text=True, timeout=60)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except Exception as exc:  # noqa: BLE001
        return 1, "error: %s" % exc


def _checks_for_skill(skill):
    checks = []

    def add(name, ok, note=""):
        checks.append((name, bool(ok), note))

    md = os.path.join(skill, "SKILL.md")
    has_md = os.path.isfile(md)
    add("есть SKILL.md", has_md)
    text = open(md, encoding="utf-8").read() if has_md else ""
    add("SKILL.md не пустой", len(text.strip()) > 100)
    m = re.search(r"(?m)^name:\s*(.+)$", text)
    name = m.group(1).strip() if m else ""
    add("в SKILL.md есть поле name", bool(name), name)
    add("name совпадает с каталогом", name == os.path.basename(skill), name)
    add("есть описание навыка", bool(re.search(r"(?m)^description:", text)))
    add("есть заголовки разделов", text.count("##") >= 1)
    add("есть блок кода", "```" in text)
    en = os.path.join(skill, "SKILL.en.md")
    add("есть SKILL.en.md", os.path.isfile(en))
    if os.path.isfile(en):
        add("SKILL.en.md не пустой", len(open(en, encoding="utf-8").read().strip()) > 100)
    ex = os.path.join(skill, "examples")
    if os.path.isdir(ex):
        add("в examples есть файлы", any(os.path.isfile(os.path.join(ex, f)) for f in os.listdir(ex)))
    return checks


def run_self_test(script_path):
    script_path = os.path.abspath(script_path)
    scripts_dir = os.path.dirname(script_path)
    skill = os.path.dirname(scripts_dir) if os.path.basename(scripts_dir) == "scripts" else scripts_dir
    checks = []

    def add(name, ok, note=""):
        checks.append((name, bool(ok), note))

    if os.path.isfile(script_path):
        add("файл скрипта существует", True)
        add("скрипт не пустой", os.path.getsize(script_path) > 0)
        src = open(script_path, encoding="utf-8").read()
        if script_path.endswith(".py"):
            rc, out = _run(["-m", "py_compile", script_path])
            add("скрипт компилируется", rc == 0, out.strip()[-120:])
            add("в скрипте есть def main", "def main" in src)
            rc, out = _run([script_path, "--help"])
            add("--help отрабатывает", rc == 0, out.strip()[-120:])
            add("--help печатает usage", "usage" in out.lower())
            if "--demo" in src:
                rc, out = _run([script_path, "--demo"])
                ok = rc == 0 and len(out.strip()) > 0
                add("демо-режим отрабатывает", ok, out.strip()[-120:])
                if ok:
                    add("демо даёт непустой вывод", len(out.strip().splitlines()) >= 2)
    checks.extend(_checks_for_skill(skill))

    passed = sum(1 for _, ok, _ in checks if ok)
    total = len(checks)
    for name, ok, note in checks:
        print(("  ok   " if ok else "  FAIL ") + name + (("  [%s]" % note) if note and not ok else ""))
    print("PASS %d/%d" % (passed, total))
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(run_self_test(sys.argv[1]))
