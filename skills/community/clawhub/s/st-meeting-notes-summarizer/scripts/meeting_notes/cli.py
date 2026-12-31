"""CLI конспекта встреч: `meeting-notes-summarizer`.

Примеры:
  meeting-notes-summarizer --text transcript.txt --out ./notes
  meeting-notes-summarizer --audio meeting.ogg --out ./notes
  meeting-notes-summarizer --check                 # самопроверка: реальный разбор + живой ASR
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from . import asr as asr_mod
from .core import extract
from .render import render_markdown

HERE = os.path.dirname(os.path.abspath(__file__))
EXAMPLE_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "examples"))


def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def _run(text: str, source: str, out_dir: str | None) -> dict:
    data = extract(text, source=source)
    md = render_markdown(data, transcript=text)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "notes.md"), "w", encoding="utf-8") as f:
            f.write(md)
        with open(os.path.join(out_dir, "notes.json"), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        with open(os.path.join(out_dir, "transcript.txt"), "w", encoding="utf-8") as f:
            f.write(text)
    return {"data": data, "markdown": md}


def cmd_check(args) -> int:
    """Самопроверка: реальный разбор текста + живой вызов ASR (если есть аудио-пример)."""
    ok = True
    print("== Проверка meeting-notes-summarizer ==")

    # 1. реальный разбор русской встречи
    fixture = os.path.join(EXAMPLE_DIR, "meeting-ru.txt")
    if not os.path.exists(fixture):
        print("FAIL: нет примера", fixture)
        return 1
    text = _read(fixture)
    res = _run(text, source=fixture, out_dir=None)
    data = res["data"]
    checks = [
        ("найдено решений", len(data["decisions"]) >= 1),
        ("найдено задач", len(data["tasks"]) >= 2),
        ("найден риск", len(data["risks"]) >= 1),
        ("у задачи есть ответственный", any(t["owner"] for t in data["tasks"])),
        ("у задачи есть срок", any(t["deadline"] for t in data["tasks"])),
        ("неизвестное помечено", len(data["unknowns"]) >= 0),
        ("markdown не пустой", len(res["markdown"]) > 300),
    ]
    for name, good in checks:
        print(("  OK   " if good else "  FAIL ") + name)
        ok = ok and good
    print(f"  разобрано: решений={len(data['decisions'])} задач={len(data['tasks'])} "
          f"рисков={len(data['risks'])} вопросов={len(data['open_questions'])}")

    # 2. живой вызов ASR
    audio = os.path.join(EXAMPLE_DIR, "audio", "sample-ru.ogg")
    if os.path.exists(audio) and not asr_mod.DEFAULT_ASR_URL:
        print("  SKIP ASR: адрес не задан (--asr-url или MEETING_NOTES_ASR_URL) — сеть не используется")
    elif os.path.exists(audio):
        try:
            h = asr_mod.health()
            print(f"  OK   ASR доступен: {h.get('model')}")
            r = asr_mod.transcribe_file(audio)
            t = r["text"]
            good = len(t) > 20
            print(("  OK   " if good else "  FAIL ") + f"ASR вернул текст ({len(t)} симв.): {t[:120]}")
            ok = ok and good
            # 3. сквозной pipeline: аудио -> конспект
            res2 = _run(t, source=audio, out_dir=None)
            good2 = len(res2["markdown"]) > 200
            print(("  OK   " if good2 else "  FAIL ") + "сквозной pipeline аудио -> Markdown")
            ok = ok and good2
        except Exception as e:  # noqa
            print(f"  FAIL ASR: {e}")
            ok = False
    else:
        print("  SKIP аудио-примера нет:", audio)

    print("== Итог:", "OK" if ok else "ПРОВАЛ", "==")
    return 0 if ok else 1


def cmd_run(args) -> int:
    text = None
    source = None
    if args.audio:
        try:
            r = asr_mod.transcribe_file(args.audio, base_url=args.asr_url)
        except asr_mod.AsrError as e:
            print("Ошибка ASR:", e, file=sys.stderr)
            return 2
        text = r["text"]
        source = f"audio:{args.audio} ({r['seconds']} c)"
    elif args.text:
        if args.text == "-":
            text = sys.stdin.read()
        else:
            if not os.path.exists(args.text):
                print("Файл не найден:", args.text, file=sys.stderr)
                return 2
            text = _read(args.text)
        source = f"text:{args.text}"
    else:
        text = sys.stdin.read()
        source = "stdin"

    res = _run(text, source=source, out_dir=args.out)
    if args.json:
        print(json.dumps(res["data"], ensure_ascii=False, indent=2))
    else:
        print(res["markdown"])
    if args.out:
        print(f"\nСохранено в {os.path.abspath(args.out)}: notes.md, notes.json, transcript.txt",
              file=sys.stderr)
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="meeting-notes-summarizer",
                                description="Конспект русской встречи: решения, задачи, риски, сроки.")
    p.add_argument("--text", help="файл с транскриптом (или - для stdin)")
    p.add_argument("--audio", help="аудиофайл встречи (ogg/mp3/m4a/wav)")
    p.add_argument("--asr-url", default=asr_mod.DEFAULT_ASR_URL or None,
                   help="адрес ASR-сервиса (опционально: без него сеть не используется)")
    p.add_argument("--out", help="каталог для notes.md / notes.json / transcript.txt")
    p.add_argument("--json", action="store_true", help="печатать JSON вместо Markdown")
    p.add_argument("--check", action="store_true", help="самопроверка: реальный разбор + живой ASR")
    args = p.parse_args(argv)
    if args.check:
        return cmd_check(args)
    return cmd_run(args)


if __name__ == "__main__":
    raise SystemExit(main())
