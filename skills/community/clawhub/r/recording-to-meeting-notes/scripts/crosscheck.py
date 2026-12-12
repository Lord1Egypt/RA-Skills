#!/usr/bin/env python3
"""Compare two transcripts of the same recording and list where they disagree.

Two engines rarely make the same mistake. Where they differ on a number, a name or a
term, one of them is probably wrong, so those are the places to listen to again or to
check before they go into the record.

  crosscheck.py record-work/transcript.json record-work/transcript-b.json \
      --terms "Cloudflare,Soniox" --out record-work/crosscheck.md

Output is a Markdown list, most serious first:
  - [高] 0:12:40 數字：A「三千兩百」 B「三千」 …
Categories: 數字 number (數字寫法 when only 300 vs 三百 differs), 名詞 listed term, 人名 name-like, 英文 English word,
漏句 omission (one engine has text the other lacks), 用字 wording.
Only the Python 3 standard library is required.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path

WINDOW_MS = 60_000
NUM = re.compile(r"[0-9０-９]|[零一二兩三四五六七八九十百千萬億]{2,}|[%％]")
EN = re.compile(r"[A-Za-z]{2,}")
PUNCT = re.compile(r"[\s，。？！、：；「」『』（）()《》〈〉,.?!:;\"'…\-—~～]+")
FILLER = re.compile(r"(嗯+|呃+|欸+|喔+|啊+|哦+|那個|就是|然後)")
SEVERITY_ORDER = {"高": 0, "中": 1, "低": 2}


def fmt_ts(ms: int) -> str:
    s = int(ms // 1000)
    return f"{s // 3600}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def load(path: str) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data.get("segments"), list):
        sys.exit(f"錯誤：{path} 不是 transcribe.py 產生的 transcript.json")
    return data


def windows(data: dict, width: int) -> tuple[dict[int, str], dict[int, list[tuple[int, int]]]]:
    """Normalised text per time window, plus (char offset, startMs) marks to place a difference in time."""
    text: dict[int, str] = {}
    marks: dict[int, list[tuple[int, int]]] = {}
    for s in data["segments"]:
        ms = int(s.get("startMs", 0) or 0)
        k = ms // width
        marks.setdefault(k, []).append((len(text.get(k, "")), ms))
        text[k] = text.get(k, "") + normalise(str(s.get("text", "")))
    return text, marks


def time_at(marks: list[tuple[int, int]], offset: int, fallback: int) -> int:
    ms = fallback
    for off, start in marks:
        if off <= offset:
            ms = start
    return ms


CN_DIGIT = {"零": 0, "一": 1, "二": 2, "兩": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
CN_UNIT = {"十": 10, "百": 100, "千": 1000, "萬": 10000}


def cn_number(t: str) -> int | None:
    if t.isdigit():
        return int(t)
    if not t or any(c not in CN_DIGIT and c not in CN_UNIT for c in t):
        return None
    total, section, digit = 0, 0, None
    for c in t:
        if c in CN_DIGIT:
            digit = CN_DIGIT[c]
        elif c == "萬":
            total += (section + (digit or 0)) * 10000
            section, digit = 0, None
        else:
            section += (1 if digit is None else digit) * CN_UNIT[c]
            digit = None
    return total + section + (digit or 0)


def normalise(text: str) -> str:
    return FILLER.sub("", PUNCT.sub("", text)).lower()


def tokens(text: str) -> list[str]:
    """Latin words and digit runs stay whole, CJK splits per character."""
    return re.findall(r"[a-z]+|[0-9]+|[^\sa-z0-9]", text)


def classify(a: str, b: str, terms: list[str]) -> tuple[str, str]:
    both = a + b
    if (not a or not b) and len(both) >= 6:
        return "漏句", "高" if NUM.search(both) or any(t in both for t in terms) else "中"
    for t in terms:
        if t in both:
            return "名詞", "高"
    if NUM.search(both):
        x, y = cn_number(a), cn_number(b)
        if x is not None and x == y:
            return "數字寫法", "低"
        return "數字", "高"
    if EN.search(both):
        return "英文", "中"
    if not a or not b:
        return "漏句", "低"
    if len(a) <= 4 and len(b) <= 4 and re.fullmatch(r"[一-鿿]+", a + b):
        return "人名", "中"
    return "用字", "低"


def context(text: str, start: int, end: int, pad: int = 8) -> str:
    left = text[max(0, start - pad):start]
    right = text[end:end + pad]
    return f"…{left}【{text[start:end] or '∅'}】{right}…"


def compare(a_win: dict[int, str], b_win: dict[int, str], a_marks: dict, terms: list[str], width: int) -> list[dict]:
    issues: list[dict] = []
    for k in sorted(set(a_win) | set(b_win)):
        a, b = a_win.get(k, ""), b_win.get(k, "")
        if a == b:
            continue
        ta, tb = tokens(a), tokens(b)
        sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
        a_pos = [0]
        for t in ta:
            a_pos.append(a_pos[-1] + len(t))
        b_pos = [0]
        for t in tb:
            b_pos.append(b_pos[-1] + len(t))
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op == "equal":
                continue
            sa, sb = "".join(ta[i1:i2]), "".join(tb[j1:j2])
            if max(len(sa), len(sb)) <= 1 and not NUM.search(sa + sb) and not EN.search(sa + sb):
                continue  # one-character drift: noise
            cat, sev = classify(sa, sb, terms)
            issues.append({
                "ms": time_at(a_marks.get(k, []), a_pos[i1], k * width), "cat": cat, "sev": sev, "a": sa, "b": sb,
                "ctxA": context(a, a_pos[i1], a_pos[i2]), "ctxB": context(b, b_pos[j1], b_pos[j2]),
            })
    return issues


def coverage(a_win: dict[int, str], b_win: dict[int, str]) -> float:
    a, b = "".join(v for _, v in sorted(a_win.items())), "".join(v for _, v in sorted(b_win.items()))
    if not a and not b:
        return 1.0
    return difflib.SequenceMatcher(None, a[:60000], b[:60000], autojunk=False).ratio()


def main() -> None:
    ap = argparse.ArgumentParser(description="比對兩份逐字稿，列出數字、名詞、人名、漏句等不一致的地方。")
    ap.add_argument("a", help="主要逐字稿 transcript.json")
    ap.add_argument("b", help="第二份逐字稿 transcript-b.json")
    ap.add_argument("--terms", help="專有名詞，逗號或頓號分隔，出現差異時列為高風險")
    ap.add_argument("--window", type=int, default=60, help="比對窗口秒數，預設 60")
    ap.add_argument("--max", type=int, default=120, help="最多列幾筆，預設 120")
    ap.add_argument("--out", help="輸出 Markdown 檔，不給就印在畫面上")
    args = ap.parse_args()

    A, B = load(args.a), load(args.b)
    terms = [normalise(t) for t in re.split(r"[,，、]", args.terms or "") if normalise(t)]
    width = max(10, args.window) * 1000
    (a_win, a_marks), (b_win, _) = windows(A, width), windows(B, width)
    issues = compare(a_win, b_win, a_marks, terms, width)
    issues.sort(key=lambda x: (SEVERITY_ORDER[x["sev"]], x["ms"]))
    shown = issues[: args.max]
    ratio = coverage(a_win, b_win)

    counts = {s: sum(1 for i in issues if i["sev"] == s) for s in ("高", "中", "低")}
    lines = [
        "# 逐字稿交叉比對",
        "",
        f"- A：{A.get('engine')}／{A.get('model')}（{len(A['segments'])} 段）",
        f"- B：{B.get('engine')}／{B.get('model')}（{len(B['segments'])} 段）",
        f"- 整體相似度：{ratio:.0%}" + ("（很低，可能其中一份漏了一大段或語言不同，先看漏句）" if ratio < 0.6 else ""),
        f"- 差異：高 {counts['高']}、中 {counts['中']}、低 {counts['低']}" + (f"，只列前 {len(shown)} 筆" if len(shown) < len(issues) else ""),
        "",
        "高：數字、名單上的名詞。寫進紀錄前要確認。中：英文、像人名的短詞、較長的漏句。低：用字或數字寫法（300 和三百）不同，通常不影響。",
        "判斷不了就在紀錄裡標成「待確認」，不要挑一個寫上去。",
        "",
    ]
    for i in shown:
        lines.append(f"- [{i['sev']}] {fmt_ts(i['ms'])} {i['cat']}：A「{i['a'] or '∅'}」 B「{i['b'] or '∅'}」")
        lines.append(f"  - A {i['ctxA']}")
        lines.append(f"  - B {i['ctxB']}")
    if not issues:
        lines.append("兩份逐字稿在比對範圍內沒有明顯差異。")
    report = "\n".join(lines) + "\n"
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(report, encoding="utf-8")
        print(f"完成：{args.out}（高 {counts['高']}、中 {counts['中']}、低 {counts['低']}）", file=sys.stderr)
    else:
        sys.stdout.write(report)


if __name__ == "__main__":
    main()
