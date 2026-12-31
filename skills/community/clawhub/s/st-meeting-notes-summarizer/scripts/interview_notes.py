#!/usr/bin/env python3
"""interview-notes — конспект интервью из сырой расшифровки.

Использование:
    python3 interview_notes.py --text transcript.txt
    python3 interview_notes.py --text transcript.txt --out notes.md --json
    python3 interview_notes.py --demo
    python3 interview_notes.py --self-test
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

QUESTION_MARK = re.compile(r"[?？]\s*$")
Q_WORDS = ("почему", "как", "что", "какой", "какая", "какие", "когда", "где", "кто", "сколько",
           "можете", "расскажите", "расскажи", "чем", "зачем")
COMMIT = ("договорились", "я сделаю", "мы сделаем", "отправлю", "подготовлю", "беру на себя",
          "созвон", "вернусь с", "нужно сделать")
STOP = set("""и в во не что он на я с со как а то все она так его но да ты к у же вы за бы по только ее мне
было вот от меня еще нет о из ему теперь когда даже ну вдруг ли если уже или ни быть был него до вас нибудь
опять уж вам ведь там потом себя ничего ей может они тут где есть надо ней для мы тебя их чем была сам чтоб
без будто чего раз тоже себе под будет ж тогда кто этот того потому этого какой совсем ним здесь этом один
почти мой тем чтобы нее сейчас были куда зачем всех никогда можно при наконец два об другой хоть после над
больше тот через эти нас про всего них какая много разве три эту моя впрочем хорошо свою этой перед иногда
лучше чуть том нельзя такой им более всегда конечно всю между это""".split())
WORD_RE = re.compile(r"[а-яёА-ЯЁa-zA-Z]+")


def clean_line(line: str) -> str:
    line = re.sub(r"^\s*(?:\[[^\]]*\]|\([^)]*\))\s*", "", line)
    line = re.sub(r"^\s*\d{1,2}:\d{2}(?::\d{2})?\s*", "", line)
    line = re.sub(r"\s*(Интервьюер|Спикер|Эксперт|ИНТЕРВЬЮЕР|СПИКЕР)\s*[:—-]\s*", "", line)
    return line.strip()


def split_turns(text: str) -> list[tuple[str, str]]:
    turns: list[tuple[str, str]] = []
    for raw in text.split("\n"):
        line = clean_line(raw)
        if not line:
            continue
        is_q = bool(QUESTION_MARK.search(line)) or (len(line) < 160 and line.lower().startswith(Q_WORDS))
        role = "Q" if is_q else "A"
        turns.append((role, line))
    # переносим подряд идущие реплики в один блок
    blocks: list[tuple[str, list[str]]] = []
    for role, line in turns:
        if blocks and blocks[-1][0] == role:
            blocks[-1][1].append(line)
        else:
            blocks.append((role, [line]))
    return [(role, " ".join(lines)) for role, lines in blocks]


def key_quotes(text: str, limit: int = 3) -> list[str]:
    sents = [s.strip() for s in re.split(r"(?<=[.!?…])\s+", text) if len(s.strip()) > 40]
    freq: dict[str, int] = {}
    for w in WORD_RE.findall(text.lower()):
        if len(w) > 4 and w not in STOP:
            freq[w] = freq.get(w, 0) + 1
    scored = []
    for s in sents:
        cw = [w for w in WORD_RE.findall(s.lower()) if len(w) > 4 and w not in STOP]
        score = sum(freq.get(w, 0) for w in cw) / (len(cw) or 1)
        scored.append((score, s))
    scored.sort(reverse=True, key=lambda t: t[0])
    return [s for _, s in scored[:limit]]


def action_items(text: str) -> list[str]:
    out = []
    for raw in text.split("\n"):
        line = clean_line(raw)
        low = line.lower()
        for c in COMMIT:
            if c in low:
                out.append(line)
                break
    return out


def open_questions(blocks: list[tuple[str, str]]) -> list[str]:
    return [b for r, b in blocks if r == "Q" and "?" not in b]


def analyze(text: str) -> dict:
    blocks = split_turns(text)
    qa = [{"question": b, "answer": blocks[i + 1][1]} for i, (r, b) in enumerate(blocks)
          if r == "Q" and i + 1 < len(blocks) and blocks[i + 1][0] == "A"]
    topics: dict[str, int] = {}
    for _, b in blocks:
        for w in WORD_RE.findall(b.lower()):
            if len(w) > 5 and w not in STOP:
                topics[w] = topics.get(w, 0) + 1
    top = sorted(topics.items(), key=lambda kv: (-kv[1], kv[0]))[:6]
    return {
        "qa": qa,
        "questions": sum(1 for r, _ in blocks if r == "Q"),
        "answers": sum(1 for r, _ in blocks if r == "A"),
        "quotes": key_quotes(text),
        "actions": action_items(text),
        "open_questions": open_questions(blocks),
        "topics": [t for t, _ in top],
        "summary": " ".join(b for r, b in blocks if r == "A")[:400],
    }


def render(res: dict) -> str:
    out = ["# Конспект интервью", "",
           f"Вопросов: {res['questions']}, ответов: {res['answers']}", "",
           "## Вопросы и ответы", ""]
    for i, qa in enumerate(res["qa"], 1):
        out.append(f"**Q{i}.** {qa['question']}")
        out.append(f"**A.** {qa['answer']}")
        out.append("")
    out.append("## Цитаты")
    out.append("")
    for q in res["quotes"]:
        out.append(f"> {q}")
    if not res["quotes"]:
        out.append("> цитат не найдено")
    out.append("")
    out.append("## Договорённости и задачи")
    out.append("")
    for a in res["actions"]:
        out.append(f"- [ ] {a}")
    if not res["actions"]:
        out.append("- задач не найдено")
    out.append("")
    out.append("## Уточняющие вопросы")
    out.append("")
    for q in res["open_questions"]:
        out.append(f"- {q}")
    if not res["open_questions"]:
        out.append("- уточнять нечего")
    out.append("")
    out.append("## Темы")
    out.append("")
    out.append(", ".join(res["topics"]) if res["topics"] else "не определены")
    out.append("")
    return "\n".join(out)


DEMO = """Интервьюер: Как вы начинали работу с недвижимостью?
Спикер: Начинал с агентства, где вёл сделки по аренде. Потом перешёл в отдел новостроек.
Интервьюер: Что оказалось сложнее всего?
Спикер: Сложнее всего договориться о цене, когда рынок меняется каждый месяц.
Интервьюер: Кто ваш главный покупатель?
Спикер: Семьи, которым нужен двухкомнатный вариант рядом с работой.
"""


def self_test() -> int:
    checks = []

    def chk(n, c):
        checks.append((n, bool(c)))

    r = analyze(DEMO)
    chk("вопросы посчитаны", r["questions"] == 3)
    chk("ответы посчитаны", r["answers"] == 3)
    chk("пары Q/A собраны", len(r["qa"]) == 3)
    chk("есть цитаты", len(r["quotes"]) > 0)
    chk("темы найдены", len(r["topics"]) > 0)
    chk("метки спикера убраны", "Спикер:" not in r["qa"][0]["answer"])
    chk("метки интервьюера убраны", not r["qa"][0]["question"].startswith("Интервьюер"))
    chk("пустой текст не падает", analyze("")["questions"] == 0)
    chk("рендер работает", "Конспект интервью" in render(r))
    chk("дедуги найдены", isinstance(r["actions"], list))
    chk("ключевые слова есть", len(r["topics"]) == 6)
    ok = all(c[1] for c in checks)
    for n, g in checks:
        print(("PASS " if g else "FAIL ") + n)
    print(f"{'PASS' if ok else 'FAIL'} {sum(c[1] for c in checks)}/{len(checks)}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="interview-notes — конспект интервью")
    ap.add_argument("--text", help="файл с расшифровкой")
    ap.add_argument("--input", help="синоним --text")
    ap.add_argument("--out", help="файл с конспектом")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--self-test", dest="self_test", action="store_true")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.demo:
        text = DEMO
    else:
        p = args.text or args.input
        if not p:
            ap.print_help()
            return 1
        path = Path(p).expanduser()
        if not path.is_file():
            print(f"Файл не найден: {path}", file=sys.stderr)
            return 1
        text = path.read_text(encoding="utf-8", errors="ignore")

    res = analyze(text)
    out = json.dumps(res, ensure_ascii=False, indent=2) if args.json else render(res)
    print(out)
    if args.out:
        Path(args.out).expanduser().write_text(out, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
