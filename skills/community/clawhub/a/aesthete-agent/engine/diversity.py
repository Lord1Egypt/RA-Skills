#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/diversity.py — 多样性闸门(0.63):防止再出现“版式都一样”。

- palette_distance: 角色色在 OKLab 的平均距离
- layout_distance: 版式原语集合的 1-Jaccard
- voice_distance: 字体语气是否不同
- check(): 已建世界两两比较,过近即报违规
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
import palette_forge as pf  # noqa: E402
from .worlds import BUILT  # noqa: E402


def _oklab(hexv):
    L, C, H = pf.oklch_from_hex(hexv.lstrip("#"))
    r = math.radians(H)
    return (L, C * math.cos(r), C * math.sin(r))


def palette_distance(a, b):
    keys = set(a) & set(b)
    if not keys:
        return 1.0
    tot = 0.0
    for k in keys:
        x, y = _oklab(a[k]), _oklab(b[k])
        tot += math.dist(x, y)
    return round(tot / len(keys), 4)


def layout_distance(a, b):
    sa, sb = set(a), set(b)
    if not sa or not sb:
        return 1.0
    return round(1 - len(sa & sb) / len(sa | sb), 4)


def voice_distance(a, b):
    return 0.0 if a == b else 1.0


def signature(w):
    return f"{w.key}:{w.arch}/{w.type_voice}/{','.join(sorted(w.layout))}"


def check(worlds=None, min_palette=0.10, max_layout=0.55):
    worlds = worlds or BUILT
    bad = []
    for i in range(len(worlds)):
        for j in range(i + 1, len(worlds)):
            a, b = worlds[i], worlds[j]
            pd = palette_distance(a.palette, b.palette)
            ld = layout_distance(a.layout, b.layout)
            vd = voice_distance(a.type_voice, b.type_voice)
            if pd < min_palette and ld < max_layout and vd == 0.0:
                bad.append({"a": a.key, "b": b.key, "palette": pd, "layout": ld, "voice": vd})
    return bad
