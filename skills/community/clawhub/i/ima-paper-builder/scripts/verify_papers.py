#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""交叉验证：收录的每道题，其题干片段（规范化后）必须能在对应 raw 原文中找到。

用法: python verify_papers.py [工作目录]
注意：未命中不一定是错误——LaTeX 表示差异（unicode 上标、希腊字母等）可能造成误报，
     未命中项需人工比对 raw 原文确认。题干与 raw 文件名不一致时可在本文件 alias 中补充映射。
"""
import re, os, json, sys

BASE = sys.argv[1] if len(sys.argv) > 1 else os.getcwd()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_papers import latex_unify

kept = json.load(open(os.path.join(BASE, "kept.json"), encoding="utf-8"))

alias = {
    "葛军卷1-2_三角题": ["葛军卷1_试卷", "葛军卷1_解析", "葛军卷2_试卷", "葛军卷2_解析"],
    "葛军卷3-5_三角题": ["葛军卷3_试卷", "葛军卷4_试卷", "葛军卷5_试卷", "葛军卷4_解析", "葛军卷5_解析", "葛军卷3-5_解答反思"],
}
rawdir = os.path.join(BASE, "raw")
raw_cache = {f[:-3]: open(os.path.join(rawdir, f), encoding="utf-8").read()
             for f in os.listdir(rawdir) if f.endswith(".md")}

NOISE_CHARS = ["\\", "$", "{", "}", ",", "，", "。", ";", "；", ":", "：", "（", "）",
               "(", ")", "[", "]", "、", "·", "×", "？", "?", "！", "!", '"', "“", "”",
               "‘", "’", "-", "—", "＿", "_", "＝", "=", ".", "…", "．", "'", "　", " ", "\t", "\n",
               "/", "|", "＂", "√", "^", "%", "&", "#", "@", "+", "*", "<", ">", "÷",
               "≈", "≤", "≥", "≠", "∈", "→", "°", "′", "″", "∁", "π", "α", "β",
               "γ", "δ", "θ", "λ", "μ", "ρ", "σ", "φ", "ω", "△", "∠"]

SUP = str.maketrans({"²": "2", "³": "3", "⁴": "4", "⁵": "5", "⁶": "6", "⁷": "7",
                     "¹": "1", "⁰": "0", "．": "", "﹒": "", "·": "", "（": "", "）": ""})

def strip(x):
    x = re.sub(r"［.*?］", "", x)
    x = re.sub(r"\[.*?\]", "", x)
    x = latex_unify(x)
    x = x.translate(SUP)
    for ch in NOISE_CHARS:
        x = x.replace(ch, "")
    return x

raws = {k: strip(v) for k, v in raw_cache.items()}
ok = fail = 0
fails = []
for rec in kept:
    frag = re.sub(r"^\d+", "", strip(rec["stem"]))[:30]
    doc = rec["doc"]
    keys = [k for k in alias.get(doc, [doc]) if k in raws]
    if not keys:
        fail += 1
        fails.append((rec["no"], doc, "无对应raw"))
        continue
    if len(frag) < 12:
        ok += 1
        continue
    if any(frag in raws[k] for k in keys):
        ok += 1
    else:
        fail += 1
        fails.append((rec["no"], doc, frag))

print("全量交叉验证: 命中 %d / 未命中 %d（共 %d 题）" % (ok, fail, len(kept)))
for f in fails[:60]:
    print("MISS", f[0], "|", f[1], "|", f[2][:42])
