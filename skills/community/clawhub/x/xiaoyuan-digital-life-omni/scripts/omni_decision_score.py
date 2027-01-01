#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""小袁AGI 万能小袁（决策审计）v1.1.0 本地确定性评分脚本。

边界：只把用户自报的五项 0–100 风险刻度做公开加权，帮助审计决策结构；
不联网、不读取个人文件、不编造事实，不替用户做决定，也不预测结果。
"""
from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, ROUND_HALF_UP

DIMENSIONS = (
    ("information_gap", "信息缺口", Decimal("0.35")),
    ("constraint_unclear", "约束不清", Decimal("0.25")),
    ("reversibility_risk", "可逆性风险", Decimal("0.20")),
    ("external_dependency", "外部依赖", Decimal("0.10")),
    ("time_pressure", "时间压力", Decimal("0.10")),
)
WEIGHT_MAP = {key: weight for key, _, weight in DIMENSIONS}
LABEL_MAP = {key: label for key, label, _ in DIMENSIONS}

BANDS = (
    {
        "max": 24,
        "band": "低不确定",
        "code": "low",
        "range": "0–24",
        "action": "可以设止损小步行动：先做 24 小时内可逆动作，同时保留退出选项。",
    },
    {
        "max": 49,
        "band": "中不确定",
        "code": "moderate",
        "range": "25–49",
        "action": "先补 1–2 个关键证据：本周只做可逆小实验，不急着做不可逆承诺。",
    },
    {
        "max": 74,
        "band": "高不确定",
        "code": "high",
        "range": "50–74",
        "action": "只做低成本可逆实验：暂缓辞职、签字、大额投入等不可逆决定。",
    },
    {
        "max": 100,
        "band": "极高不确定",
        "code": "critical",
        "range": "75–100",
        "action": "暂缓重大不可逆决定：先处理安全、时间压力与信息缺口，再评估是否推进。",
    },
)

QUESTION_SEED = {
    "information_gap": "关于这件事，哪一个关键事实一旦核实，就可能改变你的选择？24 小时内怎么核实？",
    "constraint_unclear": "你的预算上限、可投入时间和不可退让的底线分别是什么？",
    "reversibility_risk": "如果明天发现判断错了，退回原状需要付出什么代价？能不能先做可撤回的小版本？",
    "external_dependency": "这件事最关键的外部依赖是谁/什么？如果对方不配合，你的备选方案是什么？",
    "time_pressure": "这个截止时间是真的不能动，还是可以争取 24–72 小时？仓促决定的最坏后果是什么？",
    "none": "把最坏情况、可逆性和截止时间各写一句，确认是否漏掉了风险。",
}

RED_FLAG_CHOICES = (
    "immediate-danger",
    "medical",
    "legal",
    "major-financial",
)
RED_FLAG_LABELS = {
    "immediate-danger": "人身安全/危机风险",
    "medical": "医疗诊断/治疗",
    "legal": "法律/重大合同",
    "major-financial": "重大财务/高杠杆投资",
}


def half_up(value: Decimal, places: int) -> Decimal:
    """四舍五入（ROUND_HALF_UP），供第三方复核。"""
    quantum = Decimal(1).scaleb(-places)
    return value.quantize(quantum, rounding=ROUND_HALF_UP)


def rating_arg(name: str):
    def parse(text: str) -> int:
        try:
            value = int(str(text).strip())
        except (TypeError, ValueError):
            raise argparse.ArgumentTypeError(f"{name} 必须是 0–100 的整数，收到：{text!r}")
        if value < 0 or value > 100:
            raise argparse.ArgumentTypeError(f"{name} 必须在 0–100 之间，收到：{value}")
        return value

    return parse


def pick_band(score: int) -> dict:
    for band in BANDS:
        if score <= band["max"]:
            return band
    return BANDS[-1]


def audit(inputs: dict, red_flags: list[str]):
    exact_contrib = {key: Decimal(inputs[key]) * WEIGHT_MAP[key] for key, _, _ in DIMENSIONS}
    raw = sum(exact_contrib.values(), Decimal("0"))
    score = int(half_up(raw, 0))
    band = pick_band(score)

    # 并列时按固定维度顺序取第一个；所有维度均为 0 时诚实输出 none。
    top_key = "none"
    top_value = Decimal("0")
    for key, _, _ in DIMENSIONS:
        if exact_contrib[key] > top_value:
            top_key = key
            top_value = exact_contrib[key]

    flags = []
    for flag in red_flags:
        if flag not in flags:
            flags.append(flag)
    flag_labels = [RED_FLAG_LABELS[x] for x in flags]
    referral_required = bool(flags)
    if referral_required:
        action_ceiling = "先联系相应持证专业人士或可信任的人；" + band["action"]
        referral_note = (
            "已触发转介标记（" + "、".join(flag_labels) + "）：请优先咨询相应持证专业人士或可信任的人；"
            "本工具不提供医疗诊断、法律结论或投资建议，也不替代紧急援助。"
        )
    else:
        action_ceiling = band["action"]
        referral_note = (
            "未触发专业转介标记；如实际涉及医疗、法律、重大财务或人身安全，"
            "请以持证专业人士意见为准。"
        )

    return {
        "schema": "xiaoyuan.omni_decision.diagnostic.v1",
        "decision_audit_only": True,
        "does_not_decide_for_user": True,
        "not_professional_advice": True,
        "scoring_note": (
            "不确定性分数=信息缺口×35%+约束不清×25%+可逆性风险×20%+外部依赖×10%+时间压力×10%；"
            "分数越高越不建议立刻做不可逆决定，仅反映用户自报刻度下的决策信息质量，不预测结果。"
        ),
        "inputs": {key: str(inputs[key]) for key, _, _ in DIMENSIONS},
        "weights": {key: str(weight) for key, _, weight in DIMENSIONS},
        "contributions": {
            key: str(half_up(exact_contrib[key], 2)) for key, _, _ in DIMENSIONS
        },
        "uncertainty_raw": str(half_up(raw, 2)),
        "uncertainty_score": str(score),
        "score_band": band["band"],
        "score_code": band["code"],
        "band_range": band["range"],
        "action_ceiling": action_ceiling,
        "top_driver": top_key,
        "top_driver_label": "无明显单一驱动" if top_key == "none" else LABEL_MAP[top_key],
        "question_seed": QUESTION_SEED[top_key],
        "red_flag_labels": flag_labels,
        "referral_required": referral_required,
        "referral_note": referral_note,
        "rounding": "ROUND_HALF_UP；各加权分保留2位小数，总分对精确加权和四舍五入到整数；档位按显示总分判定",
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="小袁AGI 万能小袁（决策审计）本地不确定性评分器；仅做决策结构审计，不替用户拍板。"
    )
    p.add_argument("--info-gap", required=True, type=rating_arg("info_gap"), help="信息缺口风险 0–100：关键事实有多少还靠猜")
    p.add_argument("--constraint-unclear", required=True, type=rating_arg("constraint_unclear"), help="约束不清风险 0–100：预算/时间/底线有多不清楚")
    p.add_argument("--reversibility-risk", required=True, type=rating_arg("reversibility_risk"), help="可逆性风险 0–100：做错后撤回代价有多大")
    p.add_argument("--external-dependency", required=True, type=rating_arg("external_dependency"), help="外部依赖风险 0–100：结果多受制于他人/平台/政策")
    p.add_argument("--time-pressure", required=True, type=rating_arg("time_pressure"), help="时间压力风险 0–100：是否被逼着立刻决定")
    p.add_argument("--red-flag", action="append", choices=RED_FLAG_CHOICES, default=[], help="可重复：专业转介/安全标记（只追加转介提示，不改分数）")
    return p


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    inputs = {
        "information_gap": args.info_gap,
        "constraint_unclear": args.constraint_unclear,
        "reversibility_risk": args.reversibility_risk,
        "external_dependency": args.external_dependency,
        "time_pressure": args.time_pressure,
    }
    result = audit(inputs, args.red_flag)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
