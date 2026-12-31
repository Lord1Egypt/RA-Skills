"""Адаптер навыка «dev-workflow-planner»: единый контракт поверх бизнес-логики.

Контракт: {ok, data, warnings, errors}, коды 0/1/2/3,
сеть запрещена, --dry-run ничего не пишет (запись отключается).

Безопасность входа: принимаются только флаги, объявленные самим скриптом
(--demo, --self-test, --spec, --text, --format, --checklist, --out); значения-пути
проверяются — без «..», не системные каталоги, для записи — только файл отчёта
с известным расширением.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# skill_core ищем в нескольких местах: корень пакета (на два уровня выше навыка),
# родитель каталога skills, сам каталог навыка и его родитель — берём первый,
# где пакет skill_core реально лежит (после установки навыка он лежит рядом).
for _core_root in (os.path.join(ROOT, ".."), os.path.dirname(ROOT), ROOT, HERE):
    if os.path.isdir(os.path.join(_core_root, "skill_core")):
        if _core_root not in sys.path:
            sys.path.insert(0, _core_root)
        break

from skill_core import SkillRunner, emit, load_manifest, main as core_main  # noqa: E402
from skill_core.core import SkillError  # noqa: E402

SCRIPT = os.path.join(HERE, "scripts", "dev_flow.py")

# флаги, объявленные скриптом: флаг -> metavar (пусто, если значение не нужно)
FLAGS = {'--spec': 'SPEC', '--text': 'TEXT', '--format': 'FORMAT',
         '--checklist': 'CHECKLIST', '--out': 'OUT',
         '--demo': '', '--self-test': ''}
# флаги, значение которых — путь к файлу или каталогу
PATH_FLAGS = ['--spec']
# флаги, в которые навык пишет результат
WRITE_FLAGS = ['--out']
# флаги, у которых значение обязательно (берутся и после «--», и через «=»)
VALUE_FLAGS = {'--spec', '--text', '--format', '--checklist', '--out'}
# основной флаг входа из файла и основной флаг текстового входа
FILE_FLAG = '--spec'
TEXT_FLAG = '--text'
# поддерживает ли скрипт --dry-run
DRY_RUN = False

DENY_DIRS = ("/etc", "/usr", "/bin", "/sbin", "/boot", "/proc", "/sys",
             "/root", "/var", "/lib", "/dev", "/opt")
OUT_EXT = (".md", ".markdown", ".json", ".txt", ".csv", ".tsv", ".html", ".htm",
           ".xml", ".srt", ".vtt", ".svg", ".py", ".ts", ".yaml", ".yml",
           ".pdf", ".docx", ".xlsx", ".pptx", ".png", ".jpg", ".jpeg", ".gif",
           ".log")


def _path_ok(value, write=False):
    """Проверить путь: без «..», не системный каталог, для записи — известное расширение."""
    if not isinstance(value, str):
        return False
    value = value.strip()
    if not value or len(value) > 400:
        return False
    if "\n" in value or "\x00" in value:
        return False
    if ".." in value.replace("\\", "/").split("/"):
        return False
    path = os.path.abspath(os.path.expanduser(value))
    for denied in DENY_DIRS:
        if path == denied or path.startswith(denied + os.sep):
            return False
    if write:
        if os.path.splitext(path)[1].lower() not in OUT_EXT:
            return False
        parent = os.path.dirname(path) or "."
        return os.path.isdir(parent)
    return os.path.exists(path)


def _path_safe(value):
    """Проверить путь без требования существования файла.

    Используется для --spec: если файла нет, сам скрипт честно сообщает
    «файл не найден» и возвращает код 1, а не молчит и не пишет отчёт.
    """
    if not isinstance(value, str):
        return False
    value = value.strip()
    if not value or len(value) > 400:
        return False
    if "\n" in value or "\x00" in value:
        return False
    if ".." in value.replace("\\", "/").split("/"):
        return False
    path = os.path.abspath(os.path.expanduser(value))
    for denied in DENY_DIRS:
        if path == denied or path.startswith(denied + os.sep):
            return False
    return True


def _value_ok(flag, value):
    """Проверить значение флага: короткая строка без управляющих символов."""
    if not isinstance(value, str):
        return False
    if len(value) > 2000:
        return False
    if "\x00" in value:
        return False
    if flag == '--text':
        # это текст постановки: переносы строк допустимы, путь не проверяем
        return True
    if flag == '--spec':
        return _path_safe(value)
    if flag in WRITE_FLAGS:
        return _path_ok(value, write=True)
    if flag == '--format':
        # неизвестный формат пусть разрулит сам скрипт (код выхода 2)
        return bool(re.fullmatch(r"[A-Za-z0-9_.]{1,40}", value.strip()))
    if flag == '--checklist':
        # неизвестный чек-лист пусть разрулит сам скрипт (код выхода 3)
        return bool(re.fullmatch(r"[A-Za-z0-9_.-]{1,40}", value.strip()))
    if "\n" in value:
        return False
    return True


def _sanitize(raw):
    """Оставить только объявленные флаги с безопасными значениями."""
    safe = []
    dropped = []
    items = [str(x) for x in (raw or [])]
    i = 0
    while i < len(items):
        token = items[i]
        i += 1
        if not token.startswith("--"):
            dropped.append(token)
            continue
        flag, _, inline = token.partition("=")
        if flag not in FLAGS:
            dropped.append(flag)
            continue
        if inline:
            value = inline
        elif flag in VALUE_FLAGS:
            # значение идёт отдельным словом: «--text значение»
            if i < len(items) and not items[i].startswith("--"):
                value = items[i]
                i += 1
            else:
                dropped.append(flag)
                continue
        else:
            value = None
        if value is not None:
            if not _value_ok(flag, value):
                dropped.append(flag)
                continue
            safe += [flag, value]
        else:
            safe.append(flag)
    return safe, dropped


def _run(payload, dry_run=False):
    args = []
    warnings = []
    if payload.get("demo"):
        args.append("--demo")
    raw_input = payload.get("input")
    if not raw_input:
        raw_input = payload.get("text")
    if isinstance(raw_input, str) and raw_input.strip():
        if FILE_FLAG and _path_safe(raw_input) and os.path.exists(raw_input):
            args += [FILE_FLAG, raw_input]
        elif TEXT_FLAG:
            args += [TEXT_FLAG, raw_input]
        else:
            warnings.append("вход не является файлом и нет текстового флага — вход не передан")
    if dry_run and DRY_RUN:
        args.append("--dry-run")
    extra, dropped = _sanitize(payload.get("args"))
    if dry_run and not DRY_RUN:
        # скрипт не умеет --dry-run: запись отключаем на уровне адаптера
        kept = []
        skip = False
        for token in extra:
            if skip:
                skip = False
                continue
            if token.split("=", 1)[0] in WRITE_FLAGS:
                skip = True
                continue
            kept.append(token)
        extra = kept
        warnings.append("режим --dry-run: запись отключена, отчёт не сохранён")
    args += extra
    if dropped:
        warnings.append("отброшены недопустимые аргументы: " + ", ".join(sorted(set(dropped))[:5]))
    proc = subprocess.run([sys.executable, SCRIPT] + args,
                          capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        message = proc.stderr.strip()[:500] or f"код выхода {proc.returncode}"
        # коды скрипта совпадают с кодами контракта: 1 — плохой ввод,
        # 2 — сбой во время работы, 3 — неверный запрос (чек-лист)
        code = proc.returncode if proc.returncode in (1, 2, 3) else 2
        raise SkillError(message, code)
    data = {"stdout": proc.stdout, "exit_code": proc.returncode}
    return data, warnings


def build():
    manifest = load_manifest(os.path.join(HERE, "skill.yaml"))
    return SkillRunner(manifest, _run)


if __name__ == "__main__":
    runner = build()
    sys.exit(core_main(runner))
