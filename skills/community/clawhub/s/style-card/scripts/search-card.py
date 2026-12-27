#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
search-card.py — style-card 风格库自然语言检索

用法:
    python3 scripts/search-card.py "赛博朋克 科技 海报"
    python3 scripts/search-card.py "书评 温暖" --top 5
    python3 scripts/search-card.py "" --list          # 列出全部卡（一行一张）

逻辑:
    把 query 分词，对每张卡的 name / vibe / use_cases / tags 做加权命中打分
    （tags 权重最高），按分数降序返回 Top N，并附命中理由。

零依赖、离线可跑。
"""
import sys, os, json, re

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_PATH = os.path.join(SKILL_DIR, "library", "INDEX.json")

# 分词：中英混排，按空格 + 常见标点切；英文保留单词，中文按 2-4 字滑窗切子词以提升召回
_SEP = re.compile(r"[\s,，。、;；:：/\\|·]+")

def _tokenize(q):
    raw = [t for t in _SEP.split(q.lower()) if t]
    toks = []
    for t in raw:
        # 英文/数字词直接保留
        if re.search(r"[a-z0-9]", t):
            toks.append(t)
            continue
        # 纯中文：整词 + 2字滑窗（覆盖长词的部分匹配）
        toks.append(t)
        if len(t) >= 2:
            for i in range(len(t) - 1):
                toks.append(t[i:i+2])
    # 去重保序
    seen = set()
    out = []
    for t in toks:
        if t not in seen:
            seen.add(t); out.append(t)
    return out

def _haystack(card):
    """拼出某卡的可检索文本，返回 (文本, tags列表)"""
    parts = [card.get("name", "")]
    parts.append(card.get("vibe", ""))
    parts.extend(card.get("use_cases", []))
    tags = card.get("tags", [])
    parts.extend(tags)
    return parts, tags

def search(query, top=3):
    cards = json.load(open(INDEX_PATH))["cards"]
    toks = _tokenize(query)
    if not toks:
        return []

    scored = []
    for c in cards:
        parts, tags = _haystack(c)
        score = 0.0
        hits = []  # 命中的原始词
        for tk in toks:
            # 在 tags 里命中权重最高
            for tg in tags:
                if tk in tg or tg in tk:
                    score += 3.0
                    if tg not in hits:
                        hits.append(tg)
                    break
            # 在 name 里命中
            if tk in c.get("name", ""):
                score += 2.0
                if c["name"] not in hits:
                    hits.append(c["name"])
            # 在 vibe 里命中
            if tk in c.get("vibe", ""):
                score += 1.5
            # 在 use_cases 里命中
            for uc in c.get("use_cases", []):
                if tk in uc:
                    score += 1.0
                    break
        # 补充：query 整体作为一个词也测一遍（长 query 场景）
        if query in c.get("vibe", "") or query in c.get("name", ""):
            score += 2.0

        if score > 0:
            scored.append((score, c, hits))

    scored.sort(key=lambda x: -x[0])
    return scored[:top]

def _fmt(card, score, hits):
    eng = card.get("engine", "?")
    ver = "✅" if card.get("verified") else "⚪草稿"
    vibe = card.get("vibe", "")
    tags_hit = "、".join(hits[:4]) if hits else "—"
    return (f"[{score:.1f}] {card['name']}  ({eng}, {ver})\n"
            f"     {vibe}\n"
            f"     命中: {tags_hit}")

def main():
    args = [a for a in sys.argv[1:]]
    top = 3
    list_mode = False
    query = ""

    i = 0
    while i < len(args):
        if args[i] == "--top":
            top = int(args[i+1]); i += 2
        elif args[i] == "--list":
            list_mode = True; i += 1
        else:
            query = args[i]; i += 1

    cards = json.load(open(INDEX_PATH))["cards"]
    print(f"风格库共 {len(cards)} 张卡 · version {json.load(open(INDEX_PATH))['version']}\n")

    if list_mode:
        for c in cards:
            ver = "✅" if c.get("verified") else "⚪草稿"
            print(f"- {c['name']}  ({c.get('engine','?')}, {ver})  {c.get('vibe','')}")
        return

    if not query:
        print("用法: python3 scripts/search-card.py \"关键词\" [--top N] [--list]")
        return

    print(f"查询: {query}\n")
    res = search(query, top)
    if not res:
        print("（未命中任何卡，换个词试试，或用 --list 看全部）")
        return
    for i, (score, c, hits) in enumerate(res, 1):
        print(f"{i}. {_fmt(c, score, hits)}\n")

if __name__ == "__main__":
    main()
