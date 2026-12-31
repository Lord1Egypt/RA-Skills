#!/usr/bin/env python3
"""广告留出组增量收益测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "广告留出组增量收益测算"
POLICY = "拟议 / PENDING_POLICY_PARAM（单层增量转化 < 0 预警，总净收益 < 0 严重）"
NOTICE = "仅供辅助测算，不构成最终审计结论。金额单位为元，预警按未舍入值判断。"
ZERO = D("0")
CENT = D("0.01")
UNIT = D("0.000001")
COUNTS = ("treated_count", "treated_conversions", "holdout_count", "holdout_conversions")
FIELDS = {*COUNTS, "id", "contribution_per_conversion", "spend"}


def plain_decimal(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,6})?", token):
        raise ValueError("要求普通十进制数，整数部分最多24位，小数部分最多6位")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(text):
    return json.loads(text, parse_int=plain_decimal, parse_float=plain_decimal,
                      parse_constant=plain_decimal, object_pairs_hook=unique_object)


def number(row, key):
    value = row[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    n = plain_decimal(str(value))
    if n < ZERO or (key in COUNTS and n != n.to_integral_value()):
        raise ValueError(f"{key} 不得为负，人数和转化数须为整数")
    if key in COUNTS:
        return n.to_integral_value() or ZERO
    return n or ZERO


def validate(row, seen):
    if not isinstance(row, dict) or row.keys() != FIELDS:
        raise ValueError("分层字段缺失或多余")
    label = row["id"]
    if not isinstance(label, str) or not re.fullmatch(r"[\w.-]{1,64}", label):
        raise ValueError("id 仅限1至64个字母、数字、下划线、点或连字符")
    if label in seen:
        raise ValueError("分层 id 重复")
    seen.add(label)
    t, a, h, b = (number(row, key) for key in COUNTS)
    if not t or not h:
        raise ValueError("投放组与留出组人数均须大于零")
    if a > t or b > h:
        raise ValueError("各组转化数不得超过组内人数")
    return t, a, h, b, number(row, "contribution_per_conversion"), number(row, "spend")


def display(value, unit=CENT):
    rounded = value.quantize(unit, rounding=ROUND_HALF_UP)
    if not rounded:
        rounded = rounded.copy_abs()
    text = format(rounded, "f")
    return text.rstrip("0").rstrip(".") if unit == UNIT else text


def calculate(data):
    if not isinstance(data, dict) or data.keys() != {"strata"}:
        raise ValueError("顶层必须且只能包含 strata")
    strata = data["strata"]
    if not isinstance(strata, list) or not strata:
        raise ValueError("strata 必须是非空数组")
    rows, alerts, seen = [], [], set()
    with localcontext() as ctx:
        ctx.rounding = ROUND_HALF_UP
        base_precision = 100 + len(str(len(strata)))
        ctx.prec = base_precision
        numerator, denominator, spend = ZERO, D("1"), ZERO
        for row in strata:
            ctx.prec = base_precision
            t, a, h, b, price, cost = validate(row, seen)
            scaled = b * t
            lift = a * h - scaled
            contribution = lift * price
            rows.append(dict(id=row["id"], treated_count=str(t),
                             treated_conversions=str(a), holdout_count=str(h),
                             holdout_conversions=str(b),
                             contribution_per_conversion=display(price, UNIT),
                             spend=display(cost), counterfactual_conversions=display(scaled / h, UNIT),
                             incremental_conversions=display(lift / h, UNIT),
                             incremental_contribution=display(contribution / h),
                             net_gain=display((contribution - cost * h) / h)))
            if lift < ZERO:
                alerts.append(dict(level="WARNING", code="NEGATIVE_LIFT", id=row["id"]))
            # 用最小公倍数通分，避免重复扩大分母或循环小数相消后产生虚假亏损。
            ctx.prec = base_precision + denominator.adjusted() + h.adjusted()
            common, remainder = h, denominator % h
            while remainder:
                common, remainder = remainder, common % remainder
            factor = h // common
            numerator = numerator * factor + contribution * (denominator // common)
            denominator *= factor
            spend += cost
        net = numerator - spend * denominator
        if net < ZERO:
            alerts.append(dict(level="CRITICAL", code="NET_LOSS", id=None))
        gross = display(numerator / denominator)
        totals = dict(incremental_contribution=gross, spend=display(spend),
                      net_gain=display(net / denominator), break_even_spend=gross,
                      break_even_feasible=numerator >= ZERO)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, strata=rows,
                    totals=totals, alerts=alerts)


def demo():
    return {"strata": [
        dict(id="A", treated_count=800, treated_conversions=60, holdout_count=200,
             holdout_conversions=10, contribution_per_conversion="30", spend="400"),
        dict(id="B", treated_count=600, treated_conversions=24, holdout_count=100,
             holdout_conversions=5, contribution_per_conversion="40", spend="100"),
    ]}


def render_markdown(report):
    s = report["totals"]
    lines = [f"# {TITLE}", "", NOTICE, "", POLICY, "", "## 汇总", "",
             f"增量贡献 {s['incremental_contribution']}，支出 {s['spend']}，净收益 {s['net_gain']}。",
             f"理论保本支出 {s['break_even_spend']} 元。" +
             ("" if s["break_even_feasible"] else "非负支出下无法保本。"),
             "", "## 分层明细", "",
             "|分层|投放人数|投放转化|留出人数|留出转化|单次贡献|支出|反事实转化|增量转化|增量贡献|净收益|",
             "|---|" + "---:|" * 10]
    for row in report["strata"]:
        lines.append("|" + "|".join(row.values()) + "|")
    lines += ["", "## 风险提示", ""]
    for alert in report["alerts"]:
        reason = "总净收益为负" if alert["id"] is None else f"分层 {alert['id']} 增量转化为负"
        lines.append(f"- **{alert['level']}** {alert['code']}　{reason}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
