#!/usr/bin/env python3
"""Check a written record against the transcript it came from.

Lists every number, quote and Latin-script term in the manuscript (or the
record HTML) that the transcript does not back up, so a person or an agent can
go back and fix it before the record is shared. It does not judge whether a
speaker was right; that is the web check in references/verification.md.

The 查證備註 section, which quotes outside sources on purpose, is skipped.

What it checks:
  - Numbers: 15, 1,200, 3.5 萬, 十五, 一百五, 兩千, 百分之三十, 二零二六 ...
    Chinese and Arabic numerals count as the same number.
  - Quotes: text inside 「」 or “” of 6 characters or more. A quote passes when
    most of it appears in one place in the transcript; the report shows the
    closest passage, its time and its speaker label so you can check who said it.
  - Latin-script terms: names, products and acronyms (Cloudflare, GPT-4o).

Usage:
  python3 scripts/verify_facts.py record-work/manuscript.md \
      --transcript record-work/transcript.json \
      --source record-work/assets/slides.md --source 與會者名單.txt \
      --out record-work/fact-check.md

--source adds files whose content also counts as a source (slides, the
attendee list, notes the user gave you). Exit code is 0 unless --strict is
given and something did not match.
"""
from __future__ import annotations

import argparse
import difflib
import html
import json
import re
import sys
from pathlib import Path

CN_DIGITS = {"零": 0, "〇": 0, "一": 1, "壹": 1, "二": 2, "兩": 2, "两": 2, "三": 3, "四": 4,
             "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
CN_SMALL = {"十": 10, "百": 100, "千": 1000}
CN_BIG = {"萬": 10_000, "万": 10_000, "億": 100_000_000, "亿": 100_000_000}
CN_CHARS = "".join(CN_DIGITS) + "".join(CN_SMALL) + "".join(CN_BIG)

# Characters that make a lone Chinese numeral a real quantity rather than part of a word (一起, 一下).
UNIT_AFTER = "個位人名次年月日號点點分秒元塊萬億%％成倍場頁張章週周天小時歲屆期本篇集條件台臺組家間份項種輪趟票筆杯支隻部堂門句段遍層樓排桌箱包碗公度款版季代席比"

TIMESTAMP = re.compile(r"\[?\b\d{1,2}:\d{2}(?::\d{2})?\b\]?"
                       r"|\d+\s*小時\s*\d+\s*分(?:\s*\d+\s*秒)?|\d+\s*分\s*\d+\s*秒")  # times and lengths of the recording
URL = re.compile(r"https?://\S+")
ARABIC = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?\s*([萬万億亿])?")
CHINESE = re.compile(rf"(百分之)?([{CN_CHARS}]+)(?:[點点]([{''.join(CN_DIGITS)}]+))?")
QUOTE = re.compile(r"「([^「」]{6,})」|“([^“”]{6,})”")
LATIN = re.compile(r"(?<![A-Za-z0-9])[A-Za-z][A-Za-z0-9]*(?:[.+#\-'][A-Za-z0-9]+)*\+*")
COMMON_LATIN = {"ok", "okay", "vs", "etc", "eg", "ie", "pm", "am", "id", "url", "faq", "qa", "q", "a"}


def parse_cn_int(s: str) -> int | None:
    """Parse a Chinese numeral: 十五, 一百五, 三萬五千, 兩千零六, 二零二六."""
    if not s:
        return None
    if not any(c in CN_SMALL or c in CN_BIG for c in s):
        # Digit by digit (二零二六) or a single digit.
        if all(c in CN_DIGITS for c in s):
            return int("".join(str(CN_DIGITS[c]) for c in s))
        return None
    total, section, num = 0, 0, None
    last_unit = None
    for c in s:
        if c in CN_DIGITS:
            num = CN_DIGITS[c]
        elif c in CN_SMALL:
            unit = CN_SMALL[c]
            section += (num if num is not None else 1) * unit
            num, last_unit = None, unit
        elif c in CN_BIG:
            unit = CN_BIG[c]
            section += num or 0
            total += (section or 1) * unit
            section, num, last_unit = 0, None, unit
        else:
            return None
    if num is not None:
        # 一百五 = 150, 三萬五 = 35,000: a trailing digit takes the next lower place.
        if last_unit and s[-2] not in "零〇" and last_unit >= 10:
            section += num * (last_unit // 10)
        else:
            section += num
    return total + section


def number_values(text: str, lenient: bool = False) -> list[tuple[float, str, int, str]]:
    """Return (value, surface form, position, unit after it) for every quantity in the text.

    lenient=True also counts a lone Chinese digit (七 in 十二比七), for the source side."""
    text = TIMESTAMP.sub(" ", URL.sub(" ", text))
    out: list[tuple[float, str, int, str]] = []
    for m in ARABIC.finditer(text):
        whole = int(m.group(1).replace(",", ""))
        val = float(f"{whole}.{m.group(2)}") if m.group(2) else float(whole)
        if m.group(3):
            val *= CN_BIG[m.group(3)]
        out.append((val, m.group(0).strip(), m.start(), unit_after(text, m.end())))
    for m in CHINESE.finditer(text):
        body = m.group(2)
        nxt = text[m.end():m.end() + 1]
        if len(body) == 1 and body in CN_DIGITS and not m.group(1) and not m.group(3) and nxt not in UNIT_AFTER and not lenient:
            continue  # 一起, 三人行 is fine, 一下 is not a number
        if len(body) == 1 and body in CN_BIG:
            continue  # 萬一
        val = parse_cn_int(body)
        if val is None:
            continue
        if m.group(3):
            val = float(f"{val}.{''.join(str(CN_DIGITS[c]) for c in m.group(3))}")
        out.append((float(val), m.group(0), m.start(), unit_after(text, m.end())))
    return out


UNIT_SAME = {"號": "日", "点": "點", "周": "週", "个": "個", "位": "個", "人": "個", "名": "個", "塊": "元",
             "万": "萬", "亿": "億", "％": "%", "臺": "台"}


def unit_after(text: str, end: int) -> str:
    """The measure word right after a number (15 票, 十五號), normalised so 號 and 日 compare equal."""
    m = re.match(r"\s*(\S)", text[end:end + 3])
    if not m or m.group(1) not in UNIT_AFTER:
        return ""
    return UNIT_SAME.get(m.group(1), m.group(1))


def norm(s: str) -> str:
    return re.sub(r"[\s\W_]+", "", s).lower()


def bigrams(s: str) -> set[str]:
    n = norm(s)
    return {n[i:i + 2] for i in range(len(n) - 1)}


def strip_html(src: str) -> str:
    src = re.sub(r"<(style|script|record-style|record-meta)\b[\s\S]*?</\1>", " ", src, flags=re.I)
    src = re.sub(r"<[^>]+>", " ", src)
    return html.unescape(src)


def load_transcript(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["segments"] if isinstance(data, dict) else data


def hms(ms: int) -> str:
    s = int(ms // 1000)
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


def context(text: str, pos: int, width: int = 22) -> str:
    a, b = max(0, pos - width), min(len(text), pos + width)
    return re.sub(r"\s+", " ", text[a:b]).strip()


def best_quote_match(quote: str, windows: list[tuple[set, str, dict]]) -> tuple[float, dict | None]:
    """Find the transcript passage (a segment and its neighbours) closest to the quote."""
    q = norm(quote)
    qb = bigrams(quote)
    shortlist = sorted(windows, key=lambda w: len(qb & w[0]), reverse=True)[:20]
    best: tuple[float, dict | None] = (0.0, None)
    for _, text, seg in shortlist:
        sm = difflib.SequenceMatcher(None, q, norm(text), autojunk=False)
        score = sum(blk.size for blk in sm.get_matching_blocks()) / len(q)
        if score > best[0]:
            best = (score, seg)
    return best


def main() -> int:
    ap = argparse.ArgumentParser(description="Check numbers, quotes and terms in a record against the transcript.")
    ap.add_argument("record", help="manuscript.md, record.md or record(.fragment).html")
    ap.add_argument("--transcript", required=True, help="transcript.json")
    ap.add_argument("--source", action="append", default=[], help="another file that counts as a source (repeatable)")
    ap.add_argument("--quote-threshold", type=float, default=0.8,
                    help="share of a quote's characters that must appear in one transcript passage (default 0.8)")
    ap.add_argument("--out", help="write the Markdown report here (default: print)")
    ap.add_argument("--strict", action="store_true", help="exit 1 when anything does not match")
    args = ap.parse_args()

    rec_path = Path(args.record)
    record = rec_path.read_text(encoding="utf-8")
    # The 查證備註 section quotes outside sources on purpose, so it is not held to the transcript.
    record = re.sub(r"<h2\b[^>]*>\s*查證備註\s*</h2>[\s\S]*?(?=<h2\b|</article>|$)", "", record)
    record = re.sub(r"^#{1,3}\s*查證備註[^\n]*\n[\s\S]*?(?=^#{1,3}\s|\Z)", "", record, flags=re.M)
    if rec_path.suffix.lower() in (".html", ".htm"):
        record = strip_html(record)

    segs = load_transcript(Path(args.transcript))
    transcript_text = "\n".join(s["text"] for s in segs)
    sources = [Path(p).read_text(encoding="utf-8", errors="replace") for p in args.source]
    source_text = "\n".join(sources)

    known = {round(v, 4) for v, *_ in number_values(transcript_text + "\n" + source_text, lenient=True)}
    source_known = {round(v, 4) for v, *_ in number_values(source_text, lenient=True)} if source_text else set()
    # A quantity also counts when its parts were said: 3.5 萬 ← 三萬五, 1200 ← 一千兩百.
    known |= {round(v * k, 4) for v in list(known) for k in (10_000, 100_000_000)}

    # Each sentence is matched to the transcript passages it most likely came from. A number has to
    # appear there; one that appears only somewhere else in the transcript is still worth a look,
    # because that is how 15 people turns into 50 people.
    windows = []
    for i in range(len(segs)):
        chunk = segs[max(0, i - 1):i + 2]
        text = "".join(x["text"] for x in chunk)
        windows.append((bigrams(text), text, segs[i]))
    numbers, elsewhere, seen = [], [], set()
    for sent in re.split(r"(?<=[。！？!?；;\n])", record):
        for val, surface, pos, unit in number_values(sent):
            key = round(val, 4)
            if (surface, key) in seen or key in source_known:
                continue
            if key not in known:
                seen.add((surface, key))
                numbers.append((surface, context(sent, pos)))
                continue
            # Rank passages by the words around this number, not the whole sentence, so a sentence
            # with several numbers is matched number by number.
            around = sent[max(0, pos - 14):pos + len(surface) + 14]
            ab = bigrams(re.sub(r"[\d零〇一二兩三四五六七八九十百千萬億点點.,]", "", around))
            if len(ab) < 3:
                continue  # a bare chart label or table cell: too little text to place it
            ranked = sorted(windows, key=lambda w: len(ab & w[0]), reverse=True)[:3]
            ok = False
            for _, text, _ in ranked:
                for v, _, _, u in number_values(text, lenient=True):
                    if round(v, 4) in (key, round(key / 10_000, 4), round(key / 100_000_000, 4)) and (not unit or not u or u == unit):
                        ok = True
            if not ok:
                seen.add((surface, key))
                elsewhere.append((surface, context(sent, pos), ranked[0][2] if ranked else None))

    quotes = []
    for m in QUOTE.finditer(record):
        q = m.group(1) or m.group(2)
        score, seg = best_quote_match(q, windows)
        in_source = norm(q) in norm(source_text) if source_text else False
        if score >= args.quote_threshold or in_source:
            continue
        quotes.append((q, score, seg))

    t_low = transcript_text.lower() + "\n" + source_text.lower()
    terms, seen_terms = [], set()
    for m in LATIN.finditer(TIMESTAMP.sub(" ", URL.sub(" ", record))):
        term = m.group(0)
        low = term.lower()
        if len(term) < 2 or low in COMMON_LATIN or low in seen_terms:
            continue
        seen_terms.add(low)
        if low in t_low:
            continue
        close = difflib.get_close_matches(low, set(re.findall(r"[a-z][a-z0-9.+#\-']+", t_low)), n=1, cutoff=0.7)
        terms.append((term, close[0] if close else ""))

    lines = ["# 對逐字稿查證", ""]
    lines.append(f"紀錄：`{rec_path.name}`　逐字稿：`{Path(args.transcript).name}`"
                 + (f"　其他來源：{', '.join(f'`{Path(p).name}`' for p in args.source)}" if args.source else ""))
    lines.append("")
    total = len(numbers) + len(elsewhere) + len(quotes) + len(terms)
    if not total:
        lines.append("數字、引句、英文詞都對得上逐字稿。")
    else:
        lines.append(f"有 {total} 處對不上。每一處回逐字稿那個時段聽或讀一次：是紀錄寫錯就改紀錄；"
                     "逐字稿本身可能聽錯，就移到「沒把握的地方」；來自使用者給的資料，就用 --source 加進來再跑一次。")
    if numbers:
        lines += ["", "## 逐字稿裡沒有的數字", ""]
        lines += [f"- **{s}**：…{c}…" for s, c in numbers]
    if elsewhere:
        lines += ["", "## 數字在逐字稿別段出現過，但這句對應的段落裡沒有（或單位不同）", ""]
        for s_, c, seg in elsewhere:
            near = f"（這句最像 {hms(seg.get('startMs', 0))} 那段）" if seg else ""
            lines.append(f"- **{s_}**：…{c}…{near}")
    if quotes:
        lines += ["", "## 對不上的引句", ""]
        for q, score, seg in quotes:
            where = (f"最接近的是 {hms(seg.get('startMs', 0))} 講者{seg.get('speaker', '?')}：「{seg['text'][:60]}」"
                     if seg else "逐字稿裡找不到相近的段落")
            lines.append(f"- 「{q}」（吻合 {score:.0%}）。{where}")
    if terms:
        lines += ["", "## 逐字稿裡沒有的英文詞", ""]
        for t, close in terms:
            hint = f"逐字稿寫成 `{close}`" if close else "逐字稿裡沒有相近的寫法"
            lines.append(f"- `{t}`：{hint}。如果是查證後改的拼法，藍圖裡要有「（拼法已查證）」。")
    lines.append("")
    report = "\n".join(lines)

    if args.out:
        Path(args.out).write_text(report, encoding="utf-8")
        print(f"{total} 處對不上，報告寫在 {args.out}")
    else:
        print(report)
    return 1 if (args.strict and total) else 0


if __name__ == "__main__":
    sys.exit(main())
