#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""小袁AGI 爆款搞钱万能小袁（货币场方程）v1.1.0 本地确定性诊断脚本。

重要边界：F=v/max(ρ,10) 只是行动诊断的相对量，不是物理学定律、收益预测、
投资建议或信贷审批模型。脚本不联网、不读取个人文件、不编造用户数据。
所有评分由用户自报的 0–100 刻度与客观安全垫月数计算，输出可复核。
"""
from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

LEAK_CHOICES = (
    "gambling",
    "high-interest-borrowing",
    "status-spending",
    "no-stop-loss",
)
LEAK_LABELS = {
    "gambling": "赌博/高波动下注",
    "high-interest-borrowing": "高息借新还旧/借钱投机",
    "status-spending": "撑面子的虚荣消费",
    "no-stop-loss": "无止损地持续投入",
}

FIELD_ACTIONS = {
    "锁死局": "先解锁：盘点最快能回款的小交付与可变现闲置，优先做不新增负债的止血动作。",
    "漏财局": "先停漏：对已识别的漏财行为设硬止损，再谈增收与加码。",
    "起势局": "小步加码：把已验证的交付标准化，测试提价、复购或转介绍，同时设预算上限。",
    "紧缩局": "先保命：暂停新增高风险支出与投资，先争取一笔快速回款或协商分期，只做零成本验证。",
    "过渡局": "先补最短板：从 v 与 ρ 分项中找最低或最高风险的一项，做一项 7 天内可逆的小实验。",
}


def half_up(value: Decimal, places: int) -> Decimal:
    """四舍五入（ROUND_HALF_UP），供第三方复核。"""
    quantum = Decimal(1).scaleb(-places)
    return value.quantize(quantum, rounding=ROUND_HALF_UP)


def decimal_arg(name: str, *, minimum: Decimal | None = None, maximum: Decimal | None = None):
    def parse(text: str) -> Decimal:
        try:
            value = Decimal(str(text).strip())
        except (InvalidOperation, ValueError):
            raise argparse.ArgumentTypeError(f"{name} 必须是数字，收到：{text!r}")
        if not value.is_finite():
            raise argparse.ArgumentTypeError(f"{name} 必须是有限数字")
        if minimum is not None and value < minimum:
            raise argparse.ArgumentTypeError(f"{name} 不能小于 {minimum}")
        if maximum is not None and value > maximum:
            raise argparse.ArgumentTypeError(f"{name} 不能大于 {maximum}")
        return value

    return parse


def safety_profile(months: Decimal) -> dict:
    if months < Decimal("1"):
        return {
            "band": "高危",
            "code": "cash_crisis",
            "floor": Decimal("85"),
            "guardrail": "先止血：停一切新增高风险支出与投资；先做能快速回款的小单或协商分期，不撒钱求回报。",
        }
    if months < Decimal("3"):
        return {
            "band": "紧绷",
            "code": "tight",
            "floor": Decimal("65"),
            "guardrail": "只做低成本、可逆的小实验；不裸辞、不借钱、不加杠杆。",
        }
    if months < Decimal("6"):
        return {
            "band": "有底气",
            "code": "grounded",
            "floor": Decimal("40"),
            "guardrail": "可拿可承受损失的一小笔试错；先设预算上限与止损线。",
        }
    return {
        "band": "厚安全垫",
        "code": "thick_buffer",
        "floor": Decimal("20"),
        "guardrail": "仍设预算上限与止损线；现金宽裕不等于可以加杠杆或 all-in。",
    }


def diagnose(cash: Decimal, essential: Decimal, v_inputs: dict, rho_inputs: dict, leak_signals: list[str]):
    months_raw = cash / essential
    months = half_up(months_raw, 2)
    profile = safety_profile(months)
    # 生存焦虑使用用户自报值与安全垫客观下限的较大者，防止低谷时自我美化。
    survival_used = max(rho_inputs["anxiety"], profile["floor"])
    v_raw = (v_inputs["specificity"] + v_inputs["delivery"] + v_inputs["compounding"]) / Decimal("3")
    rho_raw = (survival_used + rho_inputs["sunk_cost"] + rho_inputs["leverage"]) / Decimal("3")
    v = half_up(v_raw, 1)
    rho = half_up(rho_raw, 1)
    denominator = max(rho, Decimal("10"))
    field_strength = half_up(v / denominator, 1)

    leaks = []
    for item in leak_signals:
        if item not in leaks:
            leaks.append(item)

    if v <= Decimal("20") and rho >= Decimal("70"):
        field = "锁死局"
        rule = "R1：v≤20 且 ρ≥70（先解锁）"
    elif leaks:
        field = "漏财局"
        rule = "R2：存在至少一项漏财信号（先停漏）"
    elif v >= Decimal("60") and rho <= Decimal("45") and months >= Decimal("3"):
        field = "起势局"
        rule = "R3：v≥60、ρ≤45 且安全垫≥3个月（小步加码）"
    elif months < Decimal("3") and v < Decimal("60") and rho >= Decimal("50"):
        field = "紧缩局"
        rule = "R4：安全垫<3个月、v<60 且 ρ≥50（先保命）"
    else:
        field = "过渡局"
        rule = "R5：未落入以上典型组合，先补最短板"

    overlap = []
    if field == "锁死局" and leaks:
        overlap.append("同时存在漏财信号")

    return {
        "schema": "xiaoyuan.money_field.diagnostic.v1",
        "diagnostic_only": True,
        "not_income_prediction": True,
        "not_investment_or_legal_advice": True,
        "equation_note": "F=v/max(ρ,10) 为行动诊断相对值（分母下限固定为10，永不为零），不是物理学定律、收益预测或投资依据。",
        "inputs": {
            "cash": str(cash),
            "monthly_essential": str(essential),
            "ratings": {
                "v": {
                    "value_specificity": str(v_inputs["specificity"]),
                    "delivery_speed": str(v_inputs["delivery"]),
                    "compounding": str(v_inputs["compounding"]),
                },
                "rho": {
                    "anxiety_self_reported": str(rho_inputs["anxiety"]),
                    "sunk_cost": str(rho_inputs["sunk_cost"]),
                    "leverage": str(rho_inputs["leverage"]),
                },
            },
            "leak_signals": leaks,
        },
        "safety_months": str(months),
        "safety_band": profile["band"],
        "safety_code": profile["code"],
        "guardrail": profile["guardrail"],
        "survival_anxiety_floor": str(profile["floor"]),
        "survival_anxiety_used": str(survival_used),
        "v_score": str(v),
        "rho_score": str(rho),
        "F_relative": str(field_strength),
        "field_type": field,
        "matched_rule": rule,
        "overlap_note": "；".join(overlap),
        "field_action": FIELD_ACTIONS[field],
        "leak_labels": [LEAK_LABELS[x] for x in leaks],
        "rounding": "ROUND_HALF_UP；安全垫保留2位小数，v/ρ/F保留1位小数",
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="小袁AGI 爆款搞钱万能小袁（货币场方程）本地诊断计算器；仅作行动诊断，不预测收益。"
    )
    p.add_argument("--cash", required=True, type=decimal_arg("cash", minimum=Decimal("0")), help="可动用现金（元，≥0）")
    p.add_argument("--monthly-essential", required=True, type=decimal_arg("monthly_essential"), help="每月必要开支（元，必须>0）")
    p.add_argument("--value-specificity", required=True, type=decimal_arg("value_specificity", minimum=Decimal("0"), maximum=Decimal("100")), help="v 创造值：问题是否具体、是否有人愿意付钱（0–100）")
    p.add_argument("--delivery-speed", required=True, type=decimal_arg("delivery_speed", minimum=Decimal("0"), maximum=Decimal("100")), help="v 交付/回款速度（0–100）")
    p.add_argument("--compounding", required=True, type=decimal_arg("compounding", minimum=Decimal("0"), maximum=Decimal("100")), help="v 复利性：作品/口碑/复购（0–100）")
    p.add_argument("--anxiety", required=True, type=decimal_arg("anxiety", minimum=Decimal("0"), maximum=Decimal("100")), help="ρ 自报生存焦虑（0–100；实际取它与安全垫下限的较大者）")
    p.add_argument("--sunk-cost", required=True, type=decimal_arg("sunk_cost", minimum=Decimal("0"), maximum=Decimal("100")), help="ρ 执念/沉没成本（0–100）")
    p.add_argument("--leverage", required=True, type=decimal_arg("leverage", minimum=Decimal("0"), maximum=Decimal("100")), help="ρ 杠杆压力：高息债/高月供/借钱投机（0–100）")
    p.add_argument("--leak", action="append", choices=LEAK_CHOICES, default=[], help="可重复：已识别的漏财信号")
    return p


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.monthly_essential <= 0:
        parser.error("--monthly-essential 必须大于 0")
    v_inputs = {
        "specificity": args.value_specificity,
        "delivery": args.delivery_speed,
        "compounding": args.compounding,
    }
    rho_inputs = {
        "anxiety": args.anxiety,
        "sunk_cost": args.sunk_cost,
        "leverage": args.leverage,
    }
    result = diagnose(args.cash, args.monthly_essential, v_inputs, rho_inputs, args.leak)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
