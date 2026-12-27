#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/wow.py — 惊艳闸(0.66)。

只回答一个问题:这一页是不是“只有骨架、没有主视觉/签名交互/内容密度”的半成品?
四道硬条件(全过才算成品):

1. 主视觉:image/plate 世界必须有 hero 图;type 世界必须有巨标;data 世界必须有 KPI/图表。
2. 签名交互:plates/form/table/kpis 至少一种(不是纯段落)。
3. 内容密度:字符 ≥ 400,或图片 ≥ 3(低密度世界允许以图代字)。
4. 模块数:≥3 个 section,且 ≥3 种不同 type。

输出 {pass, score, reasons};score 0..4,每过一条 +1。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from engine.worlds import WORLDS


def _chars(doc):
    n = len(str(doc.get("lead", "")))
    for s in doc.get("sections") or []:
        n += len(str(s.get("title", ""))) + len(str(s.get("lead", "")))
        for p in s.get("paras") or []:
            n += len(str(p))
        for it in s.get("items") or []:
            n += len(str(it))
        for r in s.get("rows") or []:
            n += sum(len(str(c)) for c in r)
        for f in s.get("fields") or []:
            n += len(str(f))
    return n


def _images(doc):
    n = 1 if (doc.get("hero") or {}).get("image") else 0
    for s in doc.get("sections") or []:
        n += len(s.get("items") or []) if s.get("type") == "plates" else 0
    return n


def check(doc, world_key=None):
    key = world_key or doc.get("world")
    w = WORLDS.get(key)
    if not w:
        return {"pass": False, "score": 0, "reasons": [f"未知世界 {key!r}"]}
    secs = doc.get("sections") or []
    types = [s.get("type") for s in secs]
    reasons = []
    score = 0

    hero_ok = False
    if w.hero in ("image", "plate"):
        hero_ok = bool((doc.get("hero") or {}).get("image")) and _images(doc) >= 3
    elif w.hero == "type":
        hero_ok = bool(doc.get("h1")) and len(str(doc.get("h1"))) >= 2
    elif w.hero == "data":
        hero_ok = bool({"kpis", "table"} & set(types))
    elif w.hero == "product":
        hero_ok = bool((doc.get("hero") or {}).get("image")) or "table" in types
    if hero_ok:
        score += 1
    else:
        reasons.append(f"主视觉不足({w.hero} 世界)")

    sig = {"plates", "form", "table", "kpis"} & set(types)
    if sig:
        score += 1
    else:
        reasons.append("缺签名交互(plates/form/table/kpis)")

    chars, imgs = _chars(doc), _images(doc)
    if chars >= 400 or imgs >= 3:
        score += 1
    else:
        reasons.append(f"内容密度不足(chars={chars}, images={imgs})")

    if len(secs) >= 3 and len(set(types)) >= 3:
        score += 1
    else:
        reasons.append(f"模块不足(sections={len(secs)}, types={len(set(types))})")

    return {"pass": score == 4, "score": score, "reasons": reasons,
            "chars": chars, "images": imgs}


def main():
    if len(sys.argv) < 2:
        print("usage: wow.py <doc.json>")
        return 2
    with open(sys.argv[1], encoding="utf-8") as f:
        doc = json.load(f)
    r = check(doc)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
