#!/usr/bin/env python3
"""按月复核 SaaS 模型，金额统一为元。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "SaaS 与企业级商业模型财务复算器（ARR/NRR/LTV/CAC/回本周期/烧钱倍数/跑道）"
DISCLAIMER = "仅供财务建模辅助复核，不构成注册会计师审计报告或最终审计结论。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
RED, WATCH, TARGET = D("6"), D("12"), D("3")
ZERO, HUNDRED = D("0"), D("100")
COUNTS = ("opening_customers", "new_customers", "lost_customers")
AMOUNTS = (
    "begin_arr", "new_arr", "expansion_arr", "contraction_arr", "churned_arr",
    "end_arr", "revenue", "cogs", "sm_spend", "arpa", "cash_in", "cash_out",
    "cash", "prior_year_revenue", "fcf", "quarter_revenue",
    "prior_quarter_revenue", "prior_quarter_sm",
)
LABELS = {
    "expected_arr": "复算期末 ARR", "end_arr": "申报期末 ARR", "arr_gap": "申报减复算",
    "net_new_arr": "净新增 ARR", "grr_pct": "毛收入留存率 GRR", "nrr_pct": "净收入留存率 NRR",
    "logo_churn_pct": "客户流失率", "dollar_churn_pct": "流失客户收入占比",
    "gross_margin_pct": "毛利率", "cac": "获客成本 CAC", "ltv": "客户终身价值 LTV",
    "ltv_cac": "LTV/CAC", "payback_months": "回本月数", "magic_number": "季度 Magic Number",
    "net_burn": "月净烧钱额", "burn_multiple": "烧钱倍数", "growth_pct": "收入同比增速",
    "fcf_margin_pct": "自由现金流率", "rule_of_40_pct": "40 法则合计", "runway_months": "现金跑道（月）",
}


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,2})?", value):
        raise ValueError(f"{key} 十进制格式错误")
    n = D(value)
    if (not n.is_finite() or n.copy_abs() > D("1000000000000000")
            or n.as_tuple().exponent < -2 or (key != "fcf" and n < ZERO)):
        raise ValueError(f"{key} 超出数值范围或精度")
    if key in COUNTS and n != n.to_integral_value():
        raise ValueError(f"{key} 必须是整数")
    return n if n else ZERO


def display(n):
    if n is None:
        return None
    rounded = n.quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def divide(top, bottom):
    return top / bottom if bottom else None


def audit(row):
    x = {k: number(row[k], k) for k in COUNTS + AMOUNTS}
    opening, added, lost = (x[k] for k in COUNTS)
    begin, expansion = x["begin_arr"], x["expansion_arr"]
    losses = x["contraction_arr"] + x["churned_arr"]
    if lost > opening or losses > begin:
        raise ValueError("流失客户或存量 ARR 损失超过期初")
    if (begin and not opening) or (x["new_arr"] and not added) or (x["churned_arr"] and not lost):
        raise ValueError("ARR 缺少对应客户")
    if opening == lost and (expansion or x["contraction_arr"] or begin != x["churned_arr"]):
        raise ValueError("无留存客户时存量 ARR 必须全部流失且无扩缩容")

    retained = begin - losses
    expected = retained + expansion + x["new_arr"]
    gap = x["end_arr"] - expected
    net_new = expected - begin
    revenue, spend = x["revenue"], x["sm_spend"]
    gross = revenue - x["cogs"]
    # 保留分子与分母，避免毛利率、流失率和 CAC 的中间舍入。
    contribution_num = x["arpa"] * gross
    ltv_num = contribution_num * opening
    ltv_den = revenue * lost
    ratio_num, ratio_den = ltv_num * added, ltv_den * spend
    burn = x["cash_out"] - x["cash_in"]
    cash, prior = x["cash"], x["prior_year_revenue"]
    growth_num = (revenue - prior) * HUNDRED
    fcf_num = x["fcf"] * HUNDRED
    metrics = dict(
        expected_arr=expected, end_arr=x["end_arr"], arr_gap=gap, net_new_arr=net_new,
        grr_pct=divide(retained * HUNDRED, begin),
        nrr_pct=divide((retained + expansion) * HUNDRED, begin),
        logo_churn_pct=divide(lost * HUNDRED, opening),
        dollar_churn_pct=divide(x["churned_arr"] * HUNDRED, begin),
        gross_margin_pct=divide(gross * HUNDRED, revenue), cac=divide(spend, added),
        ltv=divide(ltv_num, ltv_den), ltv_cac=divide(ratio_num, ratio_den) if added else None,
        payback_months=divide(spend * revenue, added * contribution_num)
        if contribution_num > ZERO else None,
        magic_number=divide((x["quarter_revenue"] - x["prior_quarter_revenue"]) * D("4"),
                            x["prior_quarter_sm"]),
        net_burn=burn, burn_multiple=burn / net_new if net_new > ZERO else None,
        growth_pct=divide(growth_num, prior), fcf_margin_pct=divide(fcf_num, revenue),
        rule_of_40_pct=divide(growth_num * revenue + fcf_num * prior, revenue * prior),
        runway_months=cash / burn if burn > ZERO else None,
    )
    alerts = []

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    if gap:
        alert("CRITICAL", "ARR_GAP", "期末 ARR 与复算值不符，净新增按复算值计算")
    if burn > ZERO and cash < RED * burn:
        alert("CRITICAL", "RUNWAY_CRITICAL", f"现金跑道不足 {RED} 个月（{POLICY}）")
    elif burn > ZERO and cash < WATCH * burn:
        alert("WARN", "RUNWAY_WARN", f"现金跑道不足 {WATCH} 个月（{POLICY}）")
    if added and ratio_den and ratio_num < TARGET * ratio_den:
        alert("WARN", "LOW_LTV_CAC", f"LTV/CAC 低于 {TARGET}（{POLICY}）")
    return dict(month=row["month"], metrics={k: display(v) for k, v in metrics.items()}, alerts=alerts)


def calculate(data):
    if (not isinstance(data, dict) or set(data) != {"months"}
            or not isinstance(data["months"], list) or not 1 <= len(data["months"]) <= 1200):
        raise ValueError("仅接受 months 数组，长度 1 至 1200")
    results = []
    previous = ""
    with localcontext() as ctx:
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        for row in data["months"]:
            if not isinstance(row, dict) or set(row) != {"month", *COUNTS, *AMOUNTS}:
                raise ValueError("月度字段缺失或多余")
            month = row["month"]
            if (not isinstance(month, str) or not re.fullmatch(r"[1-9][0-9]{3}-(0[1-9]|1[0-2])", month)
                    or month <= previous):
                raise ValueError("month 须为 YYYY-MM，唯一且严格递增")
            previous = month
            results.append(audit(row))
    return dict(title=TITLE, disclaimer=DISCLAIMER, policy=POLICY, months=results)


def build_demo_data():
    base = dict(month="2025-01", begin_arr=120000, new_arr=24000, expansion_arr=6000,
                contraction_arr=1200, churned_arr=4800, end_arr=144000,
                opening_customers=100, new_customers=20, lost_customers=4,
                revenue=12000, cogs=2400, sm_spend=10000, arpa=100,
                cash_in=12000, cash_out=16000, cash=60000, prior_year_revenue=8000,
                fcf=-1200, quarter_revenue=33000, prior_quarter_revenue=30000,
                prior_quarter_sm=15000)
    return {"months": [base, dict(base, month="2025-02", begin_arr=144000,
                                 opening_customers=116, end_arr=168001,
                                 sm_spend=30000, cash_out=26000, cash=46000)]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", DISCLAIMER, "", f"预警阈值均为{POLICY}。金额单位为元，— 表示不适用或分母为零。"]
    for row in report["months"]:
        lines.extend(["", f"## {row['month']}", ""])
        for a in row["alerts"]:
            lines.append(f"- **{a['level']}** {a['code']}　{a['message']}")
        if not row["alerts"]:
            lines.append("无预警。")
        lines.extend(["", "|指标|复算结果|", "|---|---:|"])
        for k, v in row["metrics"].items():
            value = "—" if v is None else v + ("%" if k.endswith("_pct") else "")
            lines.append(f"|{LABELS[k]}|{value}|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    if len(token) > 19 or "e" in token.lower():
        raise ValueError("数字过长或含指数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_int=parse_number, parse_float=parse_number, parse_constant=parse_number)
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for row in report["months"] for a in row["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
