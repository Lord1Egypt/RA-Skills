#!/usr/bin/env python3
"""thumbnail-plan — план обложек и кадров для ролика (вертикальное видео).

Использование:
    python3 thumbnail_plan.py --file reel.json
    python3 thumbnail_plan.py --file reel.json --out plan.md
    python3 thumbnail_plan.py --file reel.json --json
    python3 thumbnail_plan.py --demo

Что делает:
  1) Читает описание ролика (JSON): title, price, area, object, duration,
     frames — список кадров с таймингом и текстом.
  2) Строит план обложек: главный кадр (обложка), варианты текста на обложке,
     требования к кадру и к текстовому слою (размер, контраст, лимиты).
  3) Проверяет тайминг: длительность ролика, длину текста на кадре, порядок
     кадров, наличие CTA и хука.
  4) Печатает план, при --out пишет Markdown, при --json — JSON.
  Код выхода: 0 — успех, 2 — есть замечания к плану, 1 — ошибка ввода.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CANVAS = {"width": 1080, "height": 1920, "fps": 30}
SAFE_TOP = 180
SAFE_BOTTOM = 320
MAX_TEXT_CHARS = 26
HOOK_MAX_SEC = 3.0
CTA_MARKERS = ("напишите", "пишите", "запишите", "подпишитесь", "напиши")


def load_json(path: str, what: str = "файл"):
    p = Path(path).expanduser()
    if not p.is_file():
        raise FileNotFoundError(f"{what.capitalize()} не найден: {p}")
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{what.capitalize()} не является JSON: {exc}") from exc


def cover_options(reel: dict) -> list[dict]:
    title = str(reel.get("title") or "Объект")
    price = reel.get("price")
    area = reel.get("area")
    obj = str(reel.get("object") or title)
    price_txt = ""
    if price not in (None, ""):
        try:
            price_txt = f"{int(float(price)):,}".replace(",", " ") + " ₽"
        except (TypeError, ValueError):
            price_txt = str(price)
    opts = [
        {"id": "A", "headline": price_txt or obj, "subline": area or title,
         "logic": "цена или площадь в заголовке — быстрый охват"},
        {"id": "B", "headline": obj, "subline": price_txt or title,
         "logic": "название объекта — узнаваемость"},
        {"id": "C", "headline": title, "subline": price_txt,
         "logic": "заголовок ролика + цена"},
    ]
    return [o for o in opts if o["headline"]]


def check_cover(opt: dict) -> list[str]:
    issues: list[str] = []
    if len(opt["headline"]) > MAX_TEXT_CHARS:
        issues.append(f"заголовок обложки длиннее {MAX_TEXT_CHARS} символов")
    if opt.get("subline") and len(opt["subline"]) > MAX_TEXT_CHARS:
        issues.append(f"подпись обложки длиннее {MAX_TEXT_CHARS} символов")
    if not opt["headline"].strip():
        issues.append("пустой заголовок обложки")
    return issues


def check_frames(frames: list[dict], duration: float) -> list[str]:
    issues: list[str] = []
    if not frames:
        issues.append("нет ни одного кадра")
        return issues
    prev_end = 0.0
    for i, f in enumerate(frames, 1):
        start = float(f.get("start", prev_end))
        end = float(f.get("end", start + 2.0))
        if end <= start:
            issues.append(f"кадр {i}: конец не больше начала")
        if start < prev_end - 1e-6:
            issues.append(f"кадр {i}: пересекается с предыдущим")
        text = str(f.get("text") or "")
        if len(text) > 60:
            issues.append(f"кадр {i}: слишком много текста ({len(text)} символов)")
        prev_end = end
    if duration and prev_end > duration + 0.5:
        issues.append(f"кадры выходят за длительность ролика ({prev_end:.1f} > {duration:.1f} с)")
    first_text = str(frames[0].get("text") or "").lower()
    has_hook = any(ch.isdigit() for ch in first_text) or len(first_text) >= 8
    if not has_hook:
        issues.append("в первом кадре нет цифры или короткого хука")
    last_text = str(frames[-1].get("text") or "").lower()
    if not any(m in last_text for m in CTA_MARKERS):
        issues.append("в последнем кадре нет призыва к действию")
    return issues


def build_plan(reel: dict) -> dict:
    duration = float(reel.get("duration", 0) or 0)
    frames = reel.get("frames") or []
    covers = []
    for opt in cover_options(reel):
        covers.append({**opt, "canvas": dict(CANVAS),
                       "safe_area": {"top": SAFE_TOP, "bottom": SAFE_BOTTOM},
                       "issues": check_cover(opt)})
    frame_issues = check_frames(frames, duration)
    return {
        "title": str(reel.get("title") or ""),
        "canvas": dict(CANVAS),
        "duration": duration,
        "covers": covers,
        "frames": frames,
        "frame_count": len(frames),
        "issues": frame_issues,
        "ok": not frame_issues and all(not c["issues"] for c in covers),
    }


def render(plan: dict) -> str:
    out = ["# План обложек и кадров", ""]
    out.append(f"Ролик: {plan['title'] or '—'}")
    out.append(f"Холст: {plan['canvas']['width']}x{plan['canvas']['height']}, "
               f"{plan['canvas']['fps']} fps. Длительность: {plan['duration']:.0f} с. "
               f"Кадров: {plan['frame_count']}.")
    out.append("")
    out.append("## Обложки")
    out.append("")
    for c in plan["covers"]:
        out.append(f"### Вариант {c['id']} — {c['logic']}")
        out.append(f"- Заголовок: «{c['headline']}»")
        out.append(f"- Подпись: «{c.get('subline') or ''}»")
        out.append(f"- Безопасная зона: сверху {c['safe_area']['top']} px, "
                   f"снизу {c['safe_area']['bottom']} px")
        out.append("- Замечания: " + ("; ".join(c["issues"]) if c["issues"] else "нет"))
        out.append("")
    out.append("## Кадры")
    out.append("")
    out.append("| # | Тайминг | Текст |")
    out.append("|---|---|---|")
    for i, f in enumerate(plan["frames"], 1):
        st = float(f.get("start", 0))
        en = float(f.get("end", st + 2))
        out.append(f"| {i} | {st:.1f}–{en:.1f} | {f.get('text') or '—'} |")
    out.append("")
    if plan["issues"]:
        out.append("## Замечания")
        out.append("")
        for i in plan["issues"]:
            out.append(f"- {i}")
        out.append("")
    return "\n".join(out)


DEMO_REEL = {
    "title": "Квартира 46,9 м2",
    "price": 8900000,
    "area": "46,9 м2",
    "object": "ЖК Крокус",
    "duration": 18,
    "frames": [
        {"start": 0, "end": 3, "text": "8 900 000 ₽ за 46,9 м2"},
        {"start": 3, "end": 8, "text": "Планировка: снятая крыша"},
        {"start": 8, "end": 13, "text": "Отделка под ключ"},
        {"start": 13, "end": 18, "text": "Напишите КВАРТИРА"},
    ],
}


def _self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def ck(name, cond):
        checks.append((name, bool(cond)))

    ck("холст задан", CANVAS["width"] == 1080 and CANVAS["height"] == 1920)
    opts = cover_options(DEMO_REEL)
    ck("варианты обложки", len(opts) == 3)
    ck("цена в заголовке", "8 900 000" in opts[0]["headline"])
    ck("объект в заголовке", "ЖК Крокус" in opts[1]["headline"])

    plan = build_plan(DEMO_REEL)
    ck("план построен", plan["frame_count"] == 4)
    ck("план валиден", plan["ok"] is True)
    ck("замечаний нет", plan["issues"] == [])
    ck("тайминг кадров", plan["frames"][0]["start"] == 0)

    bad = build_plan({**DEMO_REEL, "frames": [
        {"start": 0, "end": 3, "text": ""},
        {"start": 2, "end": 5, "text": "x"},
        {"start": 5, "end": 6, "text": "y" * 100},
        {"start": 6, "end": 40, "text": "z"},
    ]})
    ck("пересечение кадров найдено", any("пересекается" in i for i in bad["issues"]))
    ck("длинный текст найден", any("слишком много текста" in i for i in bad["issues"]))
    ck("выход за длительность найден", any("длительность" in i for i in bad["issues"]))
    ck("нет cta найден", any("призыва" in i for i in bad["issues"]))

    empty = build_plan({"frames": []})
    ck("пустые кадры", any("нет ни одного кадра" in i for i in empty["issues"]))

    long_opt = {"headline": "а" * 40, "subline": ""}
    ck("длинный заголовок найден", any("длиннее" in i for i in check_cover(long_opt)))

    ck("рендер работает", "Обложки" in render(plan))
    ck("json сериализуется", isinstance(json.dumps(plan, ensure_ascii=False), str))
    ck("номера кадров в рендере", "| 1 |" in render(plan))

    ok = all(c[1] for c in checks)
    for name, r in checks:
        if not r:
            print(f"FAIL: {name}")
    print(f"PASS {sum(1 for c in checks if c[1])}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="thumbnail-plan — план обложек и кадров ролика")
    ap.add_argument("--file", help="JSON с описанием ролика")
    ap.add_argument("--out", help="файл для Markdown-плана")
    ap.add_argument("--json", action="store_true", help="вывести JSON")
    ap.add_argument("--demo", action="store_true", help="демонстрационный прогон")
    args = ap.parse_args(argv)

    if args.demo:
        reel = DEMO_REEL
    else:
        if not args.file:
            ap.print_help()
            return 1
        try:
            reel = load_json(args.file, "описание ролика")
        except (FileNotFoundError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            return 1
        if not isinstance(reel, dict):
            print("Ожидался JSON-объект", file=sys.stderr)
            return 1

    plan = build_plan(reel)
    if args.json:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
    else:
        print(render(plan))
    if args.out:
        op = Path(args.out).expanduser()
        op.parent.mkdir(parents=True, exist_ok=True)
        op.write_text(render(plan), encoding="utf-8")
        print(f"План записан: {op}")

    if args.demo:
        return 0
    return 0 if plan["ok"] else 2


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--self-test":
        sys.exit(_self_test())
    sys.exit(main())
