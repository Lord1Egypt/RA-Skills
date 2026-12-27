#!/usr/bin/env python3
"""语言统计：给 AI 味判断提供可复现的数字，再让模型解释和给修改建议。

用法:
    python style_stats.py --text chapters/C01.txt [--out chapters/C01.style.json]

统计项：字数、句长分布、段落长度、对话占比、AI 高频词、
模板句式命中、重复 n-gram、段尾疑似升华。
"""

import argparse
import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

AI_WORDS = [
    "仿佛", "似乎", "不禁", "莫名", "五味杂陈", "然而", "与此同时", "就在这时",
    "缓缓", "微微", "淡淡", "一丝", "一抹", "一股", "难以言喻", "不可名状",
    "嘴角勾起", "眼神复杂", "深吸一口气", "空气中弥漫", "命运的齿轮",
]

TEMPLATES = {
    "不是…而是…": r"不是[^。！？]{1,20}而是",
    "既…又…": r"既[^。！？]{1,15}又",
    "每当…就…": r"每当[^。！？]{1,20}就",
    "仿佛…一般": r"仿佛[^。！？]{1,20}(一般|似的)",
    "眼神/眸中一变": r"(眼神|眸中|眼中)[^。！？]{0,6}(一变|复杂|深邃)",
    "嘴角勾起/上扬": r"嘴角[^。！？]{0,4}(勾起|上扬|微微)",
    "升华式结尾": r"(终于明白|何尝不是|或许这|这就是|原来)[^。！？]{0,30}$",
}

SUB_LIMIT = ["意义", "人生", "命运", "宿命", "终于明白", "何尝不是", "或许", "原来", "终究", "注定"]

SENT_SPLIT = re.compile(r"[。！？!?…]+|(?<=[”』」])")
DIALOGUE = re.compile(r"[“\"「『][^”\"」』]{0,200}[”\"」』]")


def ngrams(text: str, n: int = 4):
    body = re.sub(r"[\s，。、“”‘’！？；：,.!?;:()（）\[\]【】\"'—\-…]+", "", text)
    return [body[i:i + n] for i in range(len(body) - n + 1)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", required=True)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    path = Path(args.text)
    if not path.is_file():
        print(f"[error] 文件不存在: {path}", file=sys.stderr)
        return 1
    text = path.read_text(encoding="utf-8-sig", errors="replace")

    plain = re.sub(r"\s+", "", text)
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    sentences = [s.strip() for s in SENT_SPLIT.split(text) if s and s.strip()]
    sent_lens = [len(re.sub(r"\s+", "", s)) for s in sentences] or [0]

    dialogue_chars = sum(len(m.group(0)) for m in DIALOGUE.finditer(text))
    words = {w: text.count(w) for w in AI_WORDS}
    words = {k: v for k, v in sorted(words.items(), key=lambda kv: -kv[1]) if v > 0}

    tpl_hits = {}
    for name, pat in TEMPLATES.items():
        hits = re.findall(pat, text, flags=re.M)
        if hits:
            tpl_hits[name] = len(hits)

    tail_sub = []
    for p in paragraphs:
        last = [s for s in SENT_SPLIT.split(p) if s and s.strip()]
        if not last:
            continue
        last_sent = last[-1].strip()
        if any(k in last_sent for k in SUB_LIMIT) and len(last_sent) <= 40:
            tail_sub.append(last_sent[:40])

    rep = [(g, c) for g, c in Counter(ngrams(text)).items() if c >= 3 and len(set(g)) > 2]
    rep = sorted(rep, key=lambda x: -x[1])[:15]

    stats = {
        "file": path.name,
        "chars": len(plain),
        "paragraphs": len(paragraphs),
        "avg_paragraph_chars": round(len(plain) / len(paragraphs), 1) if paragraphs else 0,
        "sentences": len(sentences),
        "avg_sentence_chars": round(statistics.mean(sent_lens), 1),
        "median_sentence_chars": statistics.median(sent_lens),
        "max_sentence_chars": max(sent_lens),
        "long_sentences_gt60": sum(1 for x in sent_lens if x > 60),
        "dialogue_ratio": round(dialogue_chars / len(plain), 3) if plain else 0.0,
        "ai_words": words,
        "ai_word_total": sum(words.values()),
        "template_hits": tpl_hits,
        "repeated_ngrams": [{"ngram": g, "count": c} for g, c in rep],
        "paragraph_ending_sublimation": tail_sub[:10],
        "paragraph_ending_sublimation_count": len(tail_sub),
    }

    print(f"{path.name}  字数 {stats['chars']}｜段落 {stats['paragraphs']}｜句 {stats['sentences']}")
    print(f"  句长 均 {stats['avg_sentence_chars']} / 中位 {stats['median_sentence_chars']} / 最长 {stats['max_sentence_chars']}（>60字 {stats['long_sentences_gt60']} 句）")
    print(f"  对话占比 {stats['dialogue_ratio']*100:.1f}%")
    if words:
        print("  AI 高频词：" + "、".join(f"{k}×{v}" for k, v in words.items()))
    else:
        print("  AI 高频词：未命中")
    if tpl_hits:
        print("  模板句：" + "、".join(f"{k}×{v}" for k, v in tpl_hits.items()))
    if rep:
        print("  重复片段：" + "、".join(f"{g}×{c}" for g, c in rep[:5]))
    if tail_sub:
        print(f"  段尾疑似升华 {len(tail_sub)} 段，例：{tail_sub[0]}")

    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"结果已写入: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
