#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic 0-100 risk score for Xiaoyuan AGI Job Jump Audit v1.3.0 (higher = riskier).

Default weights stay fixed at 30/25/20/15/10 for comparability. Optional additions:
- a separate real-world constraint dimension (relocation / family care / debt / health etc.)
  under the transparent "reality" profile or user-specified `--weights`;
- `--hard-constraint` for a non-negotiable constraint that cannot be outvoted by a low score;
- a +/- tolerance reading band and top weighted driver so small score differences are not over-read.

The tolerance is a communication rule of thumb, not a statistical confidence interval.
"""
import argparse
import json
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

ORDER = ("info_gap", "cash", "match", "manager", "resume", "constraints")
BASE_ORDER = ORDER[:5]
LABELS = {
    "info_gap": "信息缺口",
    "cash": "现金/退路",
    "match": "岗位匹配",
    "manager": "上级/团队",
    "resume": "履历影响",
    "constraints": "现实约束",
}
STANDARD_WEIGHTS = {
    "info_gap": Decimal("0.30"),
    "cash": Decimal("0.25"),
    "match": Decimal("0.20"),
    "manager": Decimal("0.15"),
    "resume": Decimal("0.10"),
}
REALITY_WEIGHTS = {
    "info_gap": Decimal("0.25"),
    "cash": Decimal("0.15"),
    "match": Decimal("0.15"),
    "manager": Decimal("0.10"),
    "resume": Decimal("0.05"),
    "constraints": Decimal("0.30"),
}


def bounded(name, value):
    if value < 0 or value > 100:
        raise argparse.ArgumentTypeError(f"{name} must be between 0 and 100")
    return value


def round_half_up(value):
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def band_for(total):
    if total <= 24:
        return "低风险"
    if total <= 49:
        return "中风险"
    if total <= 74:
        return "高风险"
    return "极高风险"


def bands_in_range(low, high):
    out = []
    for s in range(low, high + 1):
        b = band_for(s)
        if b not in out:
            out.append(b)
    return out


def dec_display(value, places="0.01"):
    q = Decimal(places)
    if value == value.quantize(q):
        return str(value.quantize(q))
    return format(value.normalize(), "f")


def percent_number(w):
    pct = w * Decimal("100")
    if pct == pct.to_integral_value():
        return int(pct)
    return float(pct)


def parse_custom_weights(raw):
    parts = [x.strip() for x in raw.split(",")]
    if len(parts) not in (5, 6):
        raise ValueError("需要 5 个（标准五维）或 6 个（增加现实约束）以逗号分隔的权重")
    vals = []
    for part in parts:
        try:
            v = Decimal(part)
        except InvalidOperation:
            raise ValueError(f"无法解析权重: {part!r}")
        if not v.is_finite() or v < 0:
            raise ValueError("权重必须是非负数")
        vals.append(v)
    if sum(vals) != Decimal("100"):
        raise ValueError(f"权重合计必须为 100，当前为 {sum(vals)}")
    return vals


def main():
    p = argparse.ArgumentParser(description="Compute Xiaoyuan AGI job-jump risk score (v1.3.0)")
    p.add_argument("--info-gap", type=lambda v: bounded("info-gap", int(v)), required=True, help="0..100 information-gap risk")
    p.add_argument("--cash", type=lambda v: bounded("cash", int(v)), required=True, help="0..100 cash/runway risk")
    p.add_argument("--match", type=lambda v: bounded("match", int(v)), required=True, help="0..100 role-match risk")
    p.add_argument("--manager", type=lambda v: bounded("manager", int(v)), required=True, help="0..100 manager/team uncertainty risk")
    p.add_argument("--resume", type=lambda v: bounded("resume", int(v)), required=True, help="0..100 resume-impact risk")
    p.add_argument("--constraints", type=lambda v: bounded("constraints", int(v)), default=None, help="0..100 real-world constraints risk (relocation/family/debt/health), scored separately")
    p.add_argument("--constraints-note", default=None, help="optional labels, e.g. 异地;父母照护;房贷 (never inferred)")
    p.add_argument("--profile", choices=["standard", "reality"], default=None, help="standard=30/25/20/15/10 (default); reality=25/15/15/10/5 + constraints 30")
    p.add_argument("--weights", default=None, help="custom weights in percent: info,cash,match,manager,resume[,constraints], sum 100")
    p.add_argument("--hard-constraint", action="store_true", help="non-negotiable constraint; caps low/medium score verdict at 建议暂缓")
    p.add_argument("--tolerance", type=int, default=3, help="reading tolerance in points, 0..10, default 3 (not a statistical CI)")
    p.add_argument("--insufficient", action="store_true", help="set verdict to information-insufficient regardless of score")
    p.add_argument("--json", action="store_true", help="emit JSON only")
    a = p.parse_args()

    if not 0 <= a.tolerance <= 10:
        p.error("--tolerance 必须在 0–10")
    if a.constraints_note and a.constraints is None:
        p.error("--constraints-note 需要同时提供 --constraints 0–100（不自动推断标签）")
    if a.hard_constraint and a.constraints is None:
        p.error("--hard-constraint 需要同时提供 --constraints 0–100")
    if a.profile and a.weights:
        p.error("--profile 与 --weights 不能同时使用")

    if a.weights:
        try:
            vals = parse_custom_weights(a.weights)
        except ValueError as exc:
            p.error(str(exc))
        if len(vals) == 6 and a.constraints is None:
            p.error("六维 --weights 需要同时提供 --constraints 0–100")
        if len(vals) == 5 and a.constraints is not None:
            p.error("提供 --constraints 时 --weights 必须为六维（info,cash,match,manager,resume,constraints）")
        keys = BASE_ORDER if len(vals) == 5 else ORDER
        weights = {k: v / Decimal("100") for k, v in zip(keys, vals)}
        weights_source = "custom"
        weights_note = "自定义权重由用户/场景指定、合计 100；它不是客观真值，不可与标准权重分数横向比较，报告时必须披露。"
    elif a.profile == "standard":
        if a.constraints is not None:
            p.error("--profile standard 不接受 --constraints；现实约束请用 --profile reality，或只给 --constraints 自动启用 reality")
        weights = dict(STANDARD_WEIGHTS)
        weights_source = "standard"
        weights_note = "默认标准五维权重（30/25/20/15/10）；保持历史可比性。"
    elif a.profile == "reality":
        if a.constraints is None:
            p.error("--profile reality 需要同时提供 --constraints 0–100")
        weights = dict(REALITY_WEIGHTS)
        weights_source = "profile:reality"
        weights_note = "reality 情景权重（25/15/15/10/5 + 现实约束 30）；现实约束独立计分，不与标准权重报告横向比较分数。"
    else:
        if a.constraints is not None:
            weights = dict(REALITY_WEIGHTS)
            weights_source = "profile:reality(auto)"
            weights_note = "提供 --constraints 且未另选权重时自动采用 reality 情景权重（25/15/15/10/5 + 现实约束 30）；不与标准权重报告横向比较分数。"
        else:
            weights = dict(STANDARD_WEIGHTS)
            weights_source = "standard"
            weights_note = "默认标准五维权重（30/25/20/15/10）；保持历史可比性。"

    scores = {
        "info_gap": a.info_gap,
        "cash": a.cash,
        "match": a.match,
        "manager": a.manager,
        "resume": a.resume,
    }
    if a.constraints is not None:
        scores["constraints"] = a.constraints

    contrib = {k: Decimal(scores[k]) * weights[k] for k in weights}
    raw = sum(contrib.values(), Decimal("0.00"))
    total = round_half_up(raw)
    band = band_for(total)

    tol = a.tolerance
    low = max(0, total - tol)
    high = min(100, total + tol)
    br = bands_in_range(low, high)
    band_stable = len(br) == 1
    if tol == 0:
        band_note = "未启用读数容差（±0）；单点分数仅作脚本计算值。"
    elif band_stable:
        band_note = f"读数稳定：总分±{tol}仍在「{br[0]}」；{tol}分以内的数字差不构成实质差异，先看主要扣分项。"
    else:
        band_note = f"临界：总分±{tol}（{low}–{high}）跨「{'/'.join(br)}」；不要只盯数字差，先按较高风险带核对关键缺口，补证后重算。"

    verdict = "信息不足" if a.insufficient else ("建议跳" if band == "低风险" else ("可试水后再跳" if band == "中风险" else "建议暂缓"))
    verdict_basis = "insufficient" if a.insufficient else "score"
    hard_override = False
    if a.hard_constraint and not a.insufficient and verdict != "建议暂缓":
        verdict = "建议暂缓"
        verdict_basis = "hard_constraint_override"
        hard_override = True
    elif a.hard_constraint:
        verdict_basis = "hard_constraint" if not a.insufficient else "insufficient"

    maxc = max(contrib.values())
    top_drivers = [k for k in ORDER if k in contrib and contrib[k] == maxc]
    top_driver = top_drivers[0]
    contrib_str = {k: dec_display(contrib[k], "0.01") for k in weights}
    weights_percent = {k: percent_number(weights[k]) for k in weights}

    result = {
        "version": "1.3.0",
        "total": total,
        "weighted_raw": dec_display(raw, "0.01"),
        "band": band,
        "verdict": verdict,
        "verdict_basis": verdict_basis,
        "hard_constraint": bool(a.hard_constraint),
        "hard_constraint_override": hard_override,
        "band_stable": band_stable,
        "band_boundary": not band_stable,
        "score_range": {"low": low, "high": high, "tolerance": tol},
        "bands_in_range": br,
        "band_note": band_note,
        "top_driver": top_driver,
        "top_drivers": top_drivers,
        "controls_note": "分数与风险带只用于组织证据与追问，不是对跳槽结果的预测；临界带不要用 1–2 分差替代事实判断。",
        "contributions": contrib_str,
        "weights_source": weights_source,
        "weights_percent": weights_percent,
        "weights_note": weights_note,
        "inputs": scores,
    }
    if a.constraints_note:
        result["constraints_note"] = a.constraints_note

    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    print(f"决策风险：{total}/100｜{band}｜{verdict}")
    if tol == 0:
        print("读数容差：±0（未启用）")
    elif band_stable:
        print(f"读数容差：{total}±{tol}（{low}–{high}）｜稳定在{band}｜{tol}分以内差不构成实质差异")
    else:
        print(f"读数容差：{total}±{tol}（{low}–{high}）｜临界：跨{'/'.join(br)}｜先核对最大扣分项与关键缺口，补证后重算")
    print(f"主要扣分项：{' + '.join(LABELS[k] for k in top_drivers)}（加权贡献 {dec_display(maxc, '0.01')} 分）")
    if weights_source != "standard":
        print("权重镜头：" + weights_source + "（" + " / ".join(f"{LABELS[k]} {weights_percent[k]}%" for k in weights) + "）")
    if a.constraints is not None:
        note = f"；标签：{a.constraints_note}" if a.constraints_note else ""
        print(f"现实约束（独立维度）：严重度 {a.constraints}/100{note}")
    if a.hard_constraint:
        if hard_override:
            print("硬约束：存在不可妥协的现实约束，分数不能推出“建议跳/可试水后再跳”，结论封顶为“建议暂缓”；先解决硬约束再重算。")
        elif a.insufficient:
            print("硬约束：同时存在关键信息不足；结论保持“信息不足”，并优先核对硬约束。")
        else:
            print("硬约束：存在不可妥协的现实约束；结论保持“建议暂缓”，先解决硬约束再重算。")
    if a.insufficient:
        print("说明：关键事实严重不足，结论为“信息不足”，分数仅作暂估。")
    formula = " + ".join(f"{LABELS[k]} {scores[k]}×{weights_percent[k]}%" for k in weights)
    print(f"分项：{formula}；加权原值 {result['weighted_raw']} → 四舍五入 {total}/100")


if __name__ == "__main__":
    main()
