#!/usr/bin/env python3
"""subtitle-srt — работа с субтитрами SRT: проверка, сдвиг, разбивка, конвертация в VTT.

Использование:
    python3 subtitle_srt.py --file subs.srt --check
    python3 subtitle_srt.py --file subs.srt --shift 1.5 --out subs_fixed.srt
    python3 subtitle_srt.py --file subs.srt --max-chars 42 --max-duration 5 --out split.srt
    python3 subtitle_srt.py --file subs.srt --to-vtt --out subs.vtt
    python3 subtitle_srt.py --demo
    python3 subtitle_srt.py --self-test

Что делает:
  1) Разбирает SRT: номер, таймкоды «00:00:01,000 --> 00:00:03,500», текст реплики.
  2) Проверяет файл: пустые реплики, перекрытия, слишком быстрый текст (символов в секунду),
     слишком длинные реплики, разрывы между репликами.
  3) Сдвигает таймкоды (--shift, положительное — позже), ограничивает длительность и
     разбивает длинные реплики по словам (--max-chars, --max-duration).
  4) Конвертирует SRT в WebVTT (--to-vtt) и пишет результат в файл или stdout.
  Код выхода: 0 — успех, 1 — ошибка ввода, 2 — найдены проблемы в субтитрах.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

TIME_RE = re.compile(r"(?P<h>\d{1,2}):(?P<m>\d{2}):(?P<s>\d{2})[,.](?P<ms>\d{1,3})")


def parse_time(text: str) -> float | None:
    m = TIME_RE.search(text or "")
    if not m:
        return None
    ms = m.group("ms").ljust(3, "0")
    return (int(m.group("h")) * 3600 + int(m.group("m")) * 60 + int(m.group("s"))
            + int(ms) / 1000)


def format_time(seconds: float, sep: str = ",") -> str:
    seconds = max(0.0, seconds)
    total_ms = int(round(seconds * 1000))
    h, rem = divmod(total_ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def parse_srt(text: str) -> list[dict]:
    cues: list[dict] = []
    blocks = re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip())
    for block in blocks:
        lines = [ln for ln in block.split("\n") if ln.strip()]
        if not lines:
            continue
        idx = 0
        if lines[0].strip().isdigit():
            idx = int(lines[0].strip())
            lines = lines[1:]
        if not lines:
            continue
        times = lines[0]
        if "-->" not in times:
            continue
        left, right = times.split("-->", 1)
        start = parse_time(left)
        end = parse_time(right)
        body = "\n".join(lines[1:]).strip()
        cues.append({"index": idx, "start": start, "end": end, "text": body})
    return cues


def render_srt(cues: list[dict]) -> str:
    out = []
    for i, cue in enumerate(cues, start=1):
        out.append(f"{i}\n{format_time(cue['start'])} --> {format_time(cue['end'])}\n{cue['text']}")
    return "\n\n".join(out) + "\n"


def render_vtt(cues: list[dict]) -> str:
    out = ["WEBVTT", ""]
    for cue in cues:
        out.append(f"{format_time(cue['start'], '.')} --> {format_time(cue['end'], '.')}\n{cue['text']}\n")
    return "\n".join(out)


def shift_cues(cues: list[dict], shift: float) -> list[dict]:
    out = []
    for cue in cues:
        start = (cue["start"] or 0.0) + shift
        end = (cue["end"] or 0.0) + shift
        if end < start:
            end = start
        out.append({**cue, "start": start, "end": end})
    return out


def split_long(cues: list[dict], max_chars: int, max_duration: float) -> list[dict]:
    out: list[dict] = []
    for cue in cues:
        text = cue["text"]
        start = cue["start"] or 0.0
        end = cue["end"] or 0.0
        duration = max(0.1, end - start)
        words = text.split()
        if not words:
            out.append(cue)
            continue
        limit = max(1, max_chars)
        chunks: list[list[str]] = []
        current: list[str] = []
        for word in words:
            candidate = " ".join(current + [word])
            if current and len(candidate) > limit:
                chunks.append(current)
                current = [word]
            else:
                current.append(word)
        if current:
            chunks.append(current)
        # если кусок по длине тянется дольше max_duration, делим его ещё пополам
        if max_duration > 0:
            expanded: list[list[str]] = []
            for chunk in chunks:
                chunk_duration = duration / len(chunks)
                if chunk_duration > max_duration and len(chunk) > 1:
                    half = len(chunk) // 2
                    expanded.append(chunk[:half])
                    expanded.append(chunk[half:])
                else:
                    expanded.append(chunk)
            chunks = expanded
        step = duration / len(chunks)
        for i, chunk in enumerate(chunks):
            out.append({"index": 0, "start": start + i * step, "end": start + (i + 1) * step,
                        "text": " ".join(chunk)})
    return out


def check_cues(cues: list[dict], max_cps: float = 20.0, max_chars: int = 84,
               max_duration: float = 7.0) -> list[dict]:
    issues: list[dict] = []
    for i, cue in enumerate(cues, start=1):
        if not cue["text"]:
            issues.append({"type": "empty", "cue": i, "detail": "пустая реплика"})
        if cue["start"] is None or cue["end"] is None:
            issues.append({"type": "bad_time", "cue": i, "detail": "не разобраны таймкоды"})
            continue
        duration = cue["end"] - cue["start"]
        if duration <= 0:
            issues.append({"type": "nonpositive", "cue": i, "detail": "неположительная длительность"})
        if len(cue["text"]) > max_chars:
            issues.append({"type": "long_text", "cue": i,
                           "detail": f"{len(cue['text'])} символов, лимит {max_chars}"})
        if duration > max_duration:
            issues.append({"type": "long_duration", "cue": i,
                           "detail": f"{duration:.1f} с, лимит {max_duration:.1f} с"})
        if duration > 0:
            cps = len(cue["text"]) / duration
            if cps > max_cps:
                issues.append({"type": "fast", "cue": i,
                               "detail": f"{cps:.1f} симв./с, лимит {max_cps:.1f}"})
        if i > 1:
            prev = cues[i - 2]
            if prev["end"] is not None and cue["start"] is not None:
                gap = cue["start"] - prev["end"]
                if gap < 0:
                    issues.append({"type": "overlap", "cue": i,
                                   "detail": f"перекрытие {-gap:.2f} с с предыдущей"})
                elif gap > 2.0:
                    issues.append({"type": "gap", "cue": i, "detail": f"пауза {gap:.1f} с"})
    return issues


def stats(cues: list[dict]) -> dict:
    total_chars = sum(len(c["text"]) for c in cues)
    durations = [(c["end"] or 0) - (c["start"] or 0) for c in cues]
    speech = sum(d for d in durations if d > 0)
    return {
        "cues": len(cues),
        "characters": total_chars,
        "duration_s": round(max((c["end"] or 0) for c in cues), 2) if cues else 0,
        "speech_s": round(speech, 2),
        "avg_cue_s": round(speech / len(cues), 2) if cues else 0,
        "avg_cps": round(total_chars / speech, 1) if speech else 0,
    }


DEMO_SRT = """1
00:00:01,000 --> 00:00:03,500
Первый кадр ролика

2
00:00:03,400 --> 00:00:06,000
Второй кадр ролика с очень длинным текстом, который точно не поместится в одну строку и будет разбит

3
00:00:09,000 --> 00:00:10,000
Третий кадр
"""


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def check(name: str, cond: bool) -> None:
        checks.append((name, bool(cond)))

    cues = parse_srt(DEMO_SRT)
    check("реплики разобраны", len(cues) == 3)
    check("таймкод старта", abs((cues[0]["start"] or 0) - 1.0) < 1e-6)
    check("таймкод конца", abs((cues[0]["end"] or 0) - 3.5) < 1e-6)
    check("текст реплики", cues[0]["text"] == "Первый кадр ролика")
    check("формат времени", format_time(1.5) == "00:00:01,500")
    check("формат vtt", format_time(1.5, ".") == "00:00:01.500")
    check("разбор времени", parse_time("00:01:02,250") == 62.25)
    shifted = shift_cues(cues, 1.5)
    check("сдвиг вперёд", abs((shifted[0]["start"] or 0) - 2.5) < 1e-6)
    check("сдвиг назад", abs(((shift_cues(cues, -2.0)[0]["start"]) or 0) + 1.0) < 1e-6)
    issues = check_cues(cues)
    check("найдено перекрытие", any(i["type"] == "overlap" for i in issues))
    check("найдено превышение длины", any(i["type"] == "long_text" for i in issues))
    check("найдена пауза", any(i["type"] == "gap" for i in issues))
    split = split_long(cues, 40, 5)
    check("длинная реплика разбита", len(split) > len(cues))
    check("после разбия куски короткие", all(len(c["text"]) <= 60 for c in split))
    srt_out = render_srt(cues)
    check("srt собирается", srt_out.startswith("1\n") and "-->" in srt_out)
    check("srt reparsable", len(parse_srt(srt_out)) == 3)
    vtt = render_vtt(cues)
    check("vtt начинается с WEBVTT", vtt.startswith("WEBVTT"))
    check("vtt использует точку", "00:00:01.000 -->" in vtt)
    st = stats(cues)
    check("статистика посчитана", st["cues"] == 3 and st["characters"] > 0)
    check("json сериализуется", json.dumps(st, ensure_ascii=False) is not None)

    failed = [n for n, ok in checks if not ok]
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    print(f"{'PASS' if not failed else 'FAIL'} {len(checks) - len(failed)}/{len(checks)}")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="subtitle-srt — проверка и правка субтитров SRT")
    ap.add_argument("--file", "-f", help="файл SRT")
    ap.add_argument("--shift", type=float, default=0.0, help="сдвиг таймкодов, секунды")
    ap.add_argument("--max-chars", type=int, default=42, help="максимум символов в реплике")
    ap.add_argument("--max-duration", type=float, default=5.0, help="максимум секунд на реплику")
    ap.add_argument("--to-vtt", action="store_true", help="конвертировать в WebVTT")
    ap.add_argument("--check", action="store_true", help="только проверка, не править")
    ap.add_argument("--json", action="store_true", help="вывод в JSON")
    ap.add_argument("--out", help="файл для записи результата")
    ap.add_argument("--demo", action="store_true", help="демо-пример")
    ap.add_argument("--self-test", action="store_true", help="самопроверка")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        cues = parse_srt(DEMO_SRT)
        print("Демо: проверка субтитров")
        st = stats(cues)
        print(f"Реплик: {st['cues']}, символов: {st['characters']}, "
              f"средняя скорость: {st['avg_cps']} симв./с")
        for issue in check_cues(cues):
            print(f"  [{issue['type']}] реплика {issue['cue']}: {issue['detail']}")
        print()
        print("Разбитая длинная реплика:")
        for cue in split_long(cues, args.max_chars, args.max_duration):
            print(f"  {format_time(cue['start'])} --> {format_time(cue['end'])} | {cue['text']}")
        return 0

    if not args.file:
        ap.error("нужен --file (см. --help)")
    path = Path(args.file)
    if not path.exists():
        print(f"Файл не найден: {path}", file=sys.stderr)
        return 1
    cues = parse_srt(path.read_text(encoding="utf-8", errors="replace"))
    if not cues:
        print("Субтитры не разобраны: нет корректных блоков SRT", file=sys.stderr)
        return 2
    issues = check_cues(cues, max_chars=max(84, args.max_chars),
                         max_duration=max(7.0, args.max_duration))
    if args.check:
        report = {"file": str(path), "stats": stats(cues), "issues": issues}
        print(json.dumps(report, ensure_ascii=False, indent=2) if args.json
              else "\n".join([f"Реплик: {report['stats']['cues']}, проблем: {len(issues)}"] +
                             [f"  [{i['type']}] реплика {i['cue']}: {i['detail']}" for i in issues]))
        return 2 if issues else 0
    result = cues
    if args.shift:
        result = shift_cues(result, args.shift)
    result = split_long(result, args.max_chars, args.max_duration)
    text = render_vtt(result) if args.to_vtt else render_srt(result)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"Записано: {out}")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
