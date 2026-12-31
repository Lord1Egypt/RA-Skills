#!/usr/bin/env python3
"""Разбор размытой просьбы в конкретное ТЗ ролика.

Вход: текст просьбы (строка или файл).
Выход: ТЗ в JSON (+ Markdown) по структуре format / duration_sec / scenes / voice / music_lufs /
badge / cta / qc, плюс needs_questions (не больше 3) — если не хватает формата, хронометража,
цифры или CTA.

Логика: сначала сжатие просьбы через Промпт-компрессор (MCP spru_squeeze, level medium) —
только если оператор явно задал переменную окружения SPRU_SQUEEZE_URL; иначе — локальные
правила, без сетевых вызовов. Затем извлечение фактов, подбор сцен из библиотеки
промтов, сборка хука из главной цифры, дефолты 1080×1920 / 17 с / 6 планов.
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
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from video_core import (build_tz, dumps, estimate_savings, extract_facts, missing_info,  # noqa: E402
                        strip_fillers, tz_to_markdown, SCENE_LIBRARY)

# Сетевое сжатие включается только явной настройкой оператора:
# переменная окружения SPRU_SQUEEZE_URL. Без неё — только локальные правила,
# сеть не используется вообще.
SQUEEZE_ENV = "SPRU_SQUEEZE_URL"
SQUEEZE_LEVEL = "medium"


def squeeze_urls():
    """Список адресов MCP-сжатия: только явно заданный SPRU_SQUEEZE_URL."""
    url = (os.environ.get(SQUEEZE_ENV) or "").strip()
    return [url] if url else []


def _post_json(url: str, payload: dict, timeout: int = 60) -> dict:
    """Отправляет запрос на удалённое сжатие.

    Используется только когда оператор явно задал переменную окружения
    SPRU_SQUEEZE_URL; сам HTTP-клиент лежит в scripts/squeeze_client.py.
    """
    from squeeze_client import post_json

    return post_json(url, payload, timeout)


def try_squeeze(request: str) -> dict:
    """Сжать просьбу через Промпт-компрессор. Недоступен — возвращаем локальную обработку."""
    for url in squeeze_urls():
        try:
            resp = _post_json(url, {
                "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": "spru_squeeze", "arguments": {
                    "prompt": request, "level": SQUEEZE_LEVEL}}})
            text = ""
            for item in resp.get("result", {}).get("content", []):
                if item.get("type") == "text":
                    text += item.get("text", "")
            if not text:
                continue
            try:
                payload = json.loads(text)
            except json.JSONDecodeError:
                payload = {"squeezed": text}
            squeezed = payload.get("squeezed") or payload.get("command") or text
            return {"source": "mcp:spru_squeeze", "squeezed": squeezed, "raw_payload": payload}
        except Exception:  # noqa: BLE001 — сеть недоступна, работаем на локальных правилах
            continue
    squeezed = strip_fillers(request)
    return {"source": "local-rules", "squeezed": squeezed, "raw_payload": {}}


def main() -> int:
    ap = argparse.ArgumentParser(description="Разбор размытой просьбы в ТЗ ролика")
    ap.add_argument("--request", default="", help="текст просьбы")
    ap.add_argument("--file", default=None, help="файл с текстом просьбы")
    ap.add_argument("--out", default=None, help="куда сохранить JSON с ТЗ")
    ap.add_argument("--markdown", action="store_true", help="печатать ТЗ в Markdown")
    ap.add_argument("--questions", action="store_true", help="печатать только уточняющие вопросы")
    ap.add_argument("--duration", type=int, default=None)
    ap.add_argument("--format", default=None)
    ap.add_argument("--cta", default=None)
    args = ap.parse_args()

    request = args.request
    if args.file:
        request = open(args.file, encoding="utf-8").read()
    if not request.strip():
        raise SystemExit("Пустой запрос: передай --request или --file")

    squeeze = try_squeeze(request)
    squeezed = squeeze["squeezed"]
    facts = extract_facts(squeezed)
    if not facts.get("numbers") and not facts.get("prices"):
        extra = extract_facts(request)
        for k, v in extra.items():
            if v and not facts.get(k):
                facts[k] = v
    questions = missing_info(request, facts)
    tz = build_tz(request, facts=facts, duration=args.duration, fmt=args.format, cta=args.cta)
    tz["squeeze"] = {"source": squeeze["source"], **estimate_savings(request, squeezed)}
    tz["needs_questions"] = questions
    tz["prompts_library"] = [{"key": s["key"], "title": s["title"]} for s in SCENE_LIBRARY]

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(dumps(tz))

    if args.questions:
        print(dumps({"needs_questions": questions, "squeeze": tz["squeeze"]}))
        return 0
    if args.markdown:
        print(tz_to_markdown(tz))
        if questions:
            print("\nУточнения (до 3):")
            for q in questions:
                print(f"  - {q['question']}")
        print(f"\nСжатие: {tz['squeeze']['source']}, экономия ~{tz['squeeze']['saving_pct']}%")
        return 0
    print(dumps(tz))
    return 0


if __name__ == "__main__":
    sys.exit(main())
