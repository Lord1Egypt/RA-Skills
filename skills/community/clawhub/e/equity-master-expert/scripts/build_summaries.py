#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
逐份摘要生成器：从语料抽取目录骨架、高频主题词、关键数字、政策条款，生成结构化摘要卡片。
输出 assets/摘要卡片.md 供主题知识库撰写引用，也是"全量吸收"的可复核证据。
"""
import json, re
from pathlib import Path
from collections import Counter

BASE = Path("/Users/wdj/.workbuddy/skills/equity-master-expert")
CORPUS = Path("/Users/wdj/WorkBuddy/2026-12-13-20-13-24/.equity-build/corpus")
DB = json.loads((BASE / "assets" / "index_db.json").read_text(encoding="utf-8"))
OUT = BASE / "assets" / "摘要卡片.md"

STOP = set("""的 了 是 在 和 有 也 就 都 而 及 与 或 一个 我们 你们 他们 这个 那个 可以 进行 通过 以及 对于 根据 由于 如果 但是 因为 所以 公司 企业 股东 股权 投资 相关 主要 其中 如下 以下 以上 包括 应当 需要 已经 可能 这样 一种 部分 情况 问题 方式 方法 规定 条款 合同 协议 甲方 乙方""".split())


def outline(text, max_lines=14):
    """抽取目录/标题骨架"""
    lines = text.split("\n")
    heads = []
    for l in lines:
        s = l.strip()
        if not s or len(s) > 40:
            continue
        if re.match(r"^(第[一二三四五六七八九十百\d]+[章节篇部]|Chapter\s*\d|\d+[\.、]\d*\s|[（(]\d+[）)])", s):
            if s not in heads:
                heads.append(s)
    return heads[:max_lines]


def key_phrases(text, top=12):
    """抽取4-8字高频中文词组作为主题词"""
    segs = re.findall(r"[\u4e00-\u9fff]{4,8}", text)
    c = Counter(s for s in segs if s not in STOP)
    return [w for w, _ in c.most_common(top)]


def numbers(text, top=8):
    """抽取带单位的关键数字/比例"""
    pats = re.findall(r"[\d,]+(?:\.\d+)?\s*(?:万元|亿元|%|万|倍|个月|年|日|号令|元)", text)
    c = Counter(pats)
    return [w for w, _ in c.most_common(top)]


def policy_refs(text, top=8):
    """抽取政策文号引用"""
    pats = re.findall(r"(?:财税|国税函|税务总局公告|财政部|证监会|国资委)[〔\[（]?\s*\d{4}\s*[〕\]）]?\s*第?\s*\d+\s*号(?:公告)?", text)
    c = Counter(pats)
    return [w for w, _ in c.most_common(top)]


def main():
    out = ["# 逐份资料摘要卡片", "",
           "> 由 `build_summaries.py` 从 1000 万字语料自动抽取：目录骨架 + 高频主题词 + 关键数字 + 政策引用。",
           "> 用途：主题知识库撰写的事实底稿；每份卡片可溯源到语料文件与源 PDF/EPUB。", "",
           "---", ""]
    for r in DB["items"]:
        p = CORPUS / r["语料文件"]
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        heads = outline(text)
        phrases = key_phrases(text)
        nums = numbers(text)
        pols = policy_refs(text)

        out.append(f"## [{r['编号']}] {r['文件名']}")
        out.append(f"- **主题**: {r['主题ID']} {r['主题']}　**格式**: {r['格式']}　**字数**: {r['字数']:,}")
        out.append(f"- **源路径**: `{r['源文件路径']}`")
        out.append(f"- **语料**: `{r['语料文件']}`")
        if heads:
            out.append(f"- **目录骨架**: {' → '.join(heads)}")
        if phrases:
            out.append(f"- **高频主题词**: {', '.join(phrases)}")
        if nums:
            out.append(f"- **关键数字**: {', '.join(nums)}")
        if pols:
            out.append(f"- **政策引用**: {', '.join(pols)}")
        out.append("")

    OUT.write_text("\n".join(out), encoding="utf-8")
    print(f"摘要卡片生成: {len(DB['items'])} 份 -> {OUT}")
    print(f"文件大小: {OUT.stat().st_size:,} 字节")


if __name__ == "__main__":
    main()
