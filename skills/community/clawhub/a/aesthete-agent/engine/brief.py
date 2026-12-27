#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""engine/brief.py — 需求 → 候选世界(0.63)。

brief 字段:goal / content(内容类型) / tone / density / hero / avoid(关键词)。
返回按分数排序的候选世界,附命中理由;至少给 3 个候选,强制不同架构。
"""
from .worlds import WORLDS

ARCH_BONUS = {"data": 2.0, "swiss": 1.2, "cinematic": 1.2, "duotone": 1.0,
              "color-field": 1.0, "paper-ink": 0.6}


def _flat(v):
    if isinstance(v, (list, tuple)):
        return " ".join(str(x) for x in v)
    return str(v or "")


def _text(brief):
    parts = [_flat(brief.get("goal")), _flat(brief.get("tone"))]
    parts += [_flat(x) for x in (brief.get("content") or [])]
    return " ".join(p for p in parts if p).lower()


def rank(brief, top=3):
    text = _text(brief)
    avoid = " ".join(brief.get("avoid", [])).lower()
    want_density = brief.get("density")
    want_hero = brief.get("hero")
    scored = []
    for key, w in WORLDS.items():
        score, why = 0.0, []
        hits = [k for k in w.use_for if k.lower() in text]
        if hits:
            score += 2.0 * len(hits)
            why.append("用途命中：" + "/".join(hits))
        bad = [k for k in w.avoid if k.lower() in text or k.lower() in avoid]
        if bad:
            score -= 2.5 * len(bad)
            why.append("回避：" + "/".join(bad))
        if want_density and w.density == want_density:
            score += 1.5
            why.append("密度匹配：" + w.density)
        if want_hero and w.hero == want_hero:
            score += 1.5
            why.append("主视觉匹配：" + w.hero)
        score += ARCH_BONUS.get(w.arch, 0.5)
        if w.status == "planned":
            score -= 1.0
            why.append("计划中（需先建）")
        scored.append((round(score, 2), key, why))
    scored.sort(key=lambda x: -x[0])
    out, seen = [], set()
    for s, k, why in scored:
        if len(out) >= top:
            break
        arch = WORLDS[k].arch
        if arch in seen and len(out) >= 1 and len(scored) > top:
            continue
        seen.add(arch)
        out.append({"world": k, "score": s, "why": why})
    for s, k, why in scored:
        if len(out) >= top:
            break
        if k not in [o["world"] for o in out]:
            out.append({"world": k, "score": s, "why": why})
    return out
