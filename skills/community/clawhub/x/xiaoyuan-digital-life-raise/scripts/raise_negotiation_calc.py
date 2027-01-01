#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""小袁AGI 加薪谈判（年终奖谈判助手）v1.1.0：薪酬区间与老板口头上限情景的本地确定性算术脚本。"""
from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

CENT = Decimal("0.01")
HUNDRED = Decimal("100")
MAX_MONEY = Decimal("100000000")


def q2(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def money(raw: str) -> Decimal:
    text = raw.strip()
    try:
        value = Decimal(text)
    except (InvalidOperation, ValueError):
        raise argparse.ArgumentTypeError(f"不是有效数字：{raw!r}")
    if not value.is_finite():
        raise argparse.ArgumentTypeError("金额必须是有限数字")
    if value <= 0:
        raise argparse.ArgumentTypeError("金额必须大于 0")
    if value > MAX_MONEY:
        raise argparse.ArgumentTypeError("金额超过脚本上限 100000000")
    if value != q2(value):
        raise argparse.ArgumentTypeError("金额最多保留 2 位小数")
    return q2(value)


def months_type(raw: str) -> int:
    try:
        value = int(raw)
    except ValueError:
        raise argparse.ArgumentTypeError("months 必须是整数")
    if value < 1 or value > 24:
        raise argparse.ArgumentTypeError("months 必须在 1–24 之间")
    return value


def f2(value: Decimal) -> str:
    return format(q2(value), "f")


def pct(gap: Decimal, base: Decimal) -> Decimal:
    return q2(gap / base * HUNDRED)


def stretch_band(current: Decimal, target: Decimal) -> tuple[str, str]:
    raw_pct = (target - current) / current * HUNDRED
    if raw_pct <= Decimal("10"):
        return "within_10pct", "≤10%（相对当前月薪的算术幅度）"
    if raw_pct <= Decimal("20"):
        return "10_to_20pct", ">10% 且 ≤20%（相对当前月薪的算术幅度）"
    if raw_pct <= Decimal("35"):
        return "20_to_35pct", ">20% 且 ≤35%（相对当前月薪的算术幅度）"
    return "over_35pct", ">35%（相对当前月薪的算术幅度）"


def cap_eval(cap: Decimal, target: Decimal, acceptable: Decimal, bottom: Decimal) -> tuple[str, str]:
    if cap >= target:
        return "meets_target", "对方数字已覆盖理想目标：仍要核对书面金额、生效日期、对应职责与审批人。"
    if cap >= acceptable:
        return "between_acceptable_and_target", "落在可接受与理想之间：可争取向目标靠拢，并把非现金项或书面复核日期谈清。"
    if cap >= bottom:
        return "between_bottom_and_acceptable", "低于可接受但未破底线：先不急着答应，确认预算窗口、复核日期、职级或奖金等补偿后再决定。"
    return "below_bottom", "低于底线：不现场接受；按 BATNA 与替代路径评估，礼貌保留答复并设复核时间。"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="raise_negotiation_calc.py",
        description="小袁AGI 加薪谈判 v1.1.0：月薪区间、年化差额、目标幅度档与老板口头上限情景的确定性计算（仅标准库、不联网）。",
    )
    p.add_argument("--current-monthly", required=True, type=money, help="当前月薪（元，>0，最多2位小数）")
    p.add_argument("--target-monthly", required=True, type=money, help="理想目标月薪（元，必须大于当前月薪）")
    p.add_argument("--acceptable-monthly", required=True, type=money, help="可接受方案月薪（元，必须介于底线与目标之间）")
    p.add_argument("--bottom-monthly", required=True, type=money, help="底线月薪（元，必须不低于当前月薪、不高于可接受值）")
    p.add_argument("--months", type=months_type, default=12, help="年化月数，1–24 的整数，默认 12")
    p.add_argument("--employer-cap-monthly", type=money, default=None, help="可选：老板口头给出的月薪预算上限，用于情景对照")
    return p


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    current = args.current_monthly
    target = args.target_monthly
    acceptable = args.acceptable_monthly
    bottom = args.bottom_monthly
    months = args.months
    if target <= current:
        parser.error("--target-monthly 必须大于 --current-monthly")
    if not (current <= bottom <= acceptable <= target):
        parser.error("金额顺序必须满足 current <= bottom <= acceptable <= target")

    def slice_result(dest: Decimal) -> dict:
        gap = dest - current
        return {
            "monthly": f2(dest),
            "monthly_gap": f2(gap),
            "pct": f2(pct(gap, current)),
            "annualized": f2(dest * months),
            "annual_gap": f2(gap * months),
        }

    band_code, band_label = stretch_band(current, target)
    out = {
        "schema": "xiaoyuan.raise_negotiation.math.v1",
        "brand": "小袁AGI 加薪谈判（年终奖谈判助手）v1.1.0",
        "currency": "CNY",
        "unit": "monthly_base",
        "inputs": {
            "current_monthly": f2(current),
            "target_monthly": f2(target),
            "acceptable_monthly": f2(acceptable),
            "bottom_monthly": f2(bottom),
            "months": months,
            "employer_cap_monthly": f2(args.employer_cap_monthly) if args.employer_cap_monthly is not None else None,
        },
        "current_to_target": slice_result(target),
        "current_to_acceptable": slice_result(acceptable),
        "current_to_bottom": slice_result(bottom),
        "range": {
            "target_minus_acceptable_monthly": f2(target - acceptable),
            "acceptable_minus_bottom_monthly": f2(acceptable - bottom),
            "target_minus_bottom_monthly": f2(target - bottom),
        },
        "target_stretch_band": band_code,
        "target_stretch_label": band_label,
        "band_note": "幅度档只按本人当前月薪做算术分档，不是市场行情、岗位薪酬带或加薪资格标准，也不预测批准概率。",
    }
    if args.employer_cap_monthly is None:
        out["employer_cap"] = {
            "provided": False,
            "cap_monthly": None,
            "cap_minus_target_monthly": None,
            "cap_minus_acceptable_monthly": None,
            "cap_minus_bottom_monthly": None,
            "status": "not_provided",
            "guidance": "未提供老板口头上限；若对方给出数字，再用 --employer-cap-monthly 重算情景。",
        }
    else:
        cap = args.employer_cap_monthly
        status, guidance = cap_eval(cap, target, acceptable, bottom)
        out["employer_cap"] = {
            "provided": True,
            "cap_monthly": f2(cap),
            "cap_minus_target_monthly": f2(cap - target),
            "cap_minus_acceptable_monthly": f2(cap - acceptable),
            "cap_minus_bottom_monthly": f2(cap - bottom),
            "status": status,
            "guidance": guidance,
        }
    out["settlement_rule"] = {
        "bottom_monthly": f2(bottom),
        "if_offer_below_bottom": "不现场接受；礼貌保留答复并按 BATNA 评估替代路径。",
        "if_offer_at_or_above_acceptable": "仍先核对书面金额、生效日期、职责与审批，再决定是否接受。",
        "note": "仅为算术与流程提示，不替代本人判断及法律、税务、劳动或 HR 专业意见。",
    }
    out["guard"] = {
        "does_not_predict_raise": True,
        "does_not_guarantee_outcome": True,
        "not_legal_tax_hr_advice": True,
        "must_not_fabricate": True,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
