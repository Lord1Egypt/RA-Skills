#!/usr/bin/env python3
"""调整现值融资效应分解。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "调整现值融资效应分解"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作估值辅助工具，不能替代最终审计或投资决策。"
CURVES = (
    ("unlevered_flow", "operating_rate", "operating_pv"),
    ("usable_shield", "shield_rate", "shield_pv"),
    ("distress_cost", "distress_rate", "distress_pv"),
)
YEAR_KEYS = {"year"} | {k for flow, rate, _ in CURVES for k in (flow, rate)}


def decimal_token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(
            r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("须用普通十进制数，整数最多30位，小数最多12位")
    return D(raw)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = decimal_token(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or not -12 <= n.as_tuple().exponent <= 0 or n.adjusted() >= 30:
        raise ValueError(f"{key} 数值越界")
    if key.endswith("_rate") and n <= -1:
        raise ValueError(f"{key} 必须大于 -1")
    if key in ("issue_fees", "usable_shield", "distress_cost") and n < 0:
        raise ValueError(f"{key} 不得为负")
    return n if n else D(0)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_input(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def fields(obj, expected):
    if not isinstance(obj, dict) or obj.keys() != expected:
        raise ValueError("对象必须且只能包含 " + ", ".join(sorted(expected)))


def money(numerator, denominator=D(1)):
    # Exact quotient and remainder preserve half-cent ties even for repeating PVs.
    cents, remainder = divmod(abs(numerator) * 100, denominator)
    if remainder * 2 >= denominator:
        cents += 1
    if numerator < 0 and cents:
        cents = -cents
    return format((cents / 100).quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    fields(data, {"years", "issue_fees"})
    years = data["years"]
    if not isinstance(years, list) or not 1 <= len(years) <= 100:
        raise ValueError("years 须为 1 至 100 个年度的数组")
    fees = number(data["issue_fees"], "issue_fees")
    with localcontext() as ctx:
        # Each factor has at most 31 integer and 12 fractional digits.
        # Allow all three products plus fees and summation carry digits.
        ctx.prec = 100 + 3 * 43 * len(years)
        ctx.rounding = ROUND_HALF_UP
        denominators = [D(1)] * 3
        numerators = [D(0)] * 3
        annual = []
        for year, row in enumerate(years, 1):
            fields(row, YEAR_KEYS)
            if number(row["year"], "year") != year:
                raise ValueError("年度编号须从 1 连续递增，不能重复或跳年")
            detail = {"year": year}
            for i, (flow_key, rate_key, pv_key) in enumerate(CURVES):
                flow = number(row[flow_key], flow_key)
                factor = 1 + number(row[rate_key], rate_key)
                denominators[i] *= factor
                # Bring the previous sum to the current cumulative denominator.
                numerators[i] = numerators[i] * factor + flow
                detail[pv_key] = money(flow, denominators[i])
            annual.append(detail)

        op, shield, cost = numerators
        a, b, c = denominators
        net = shield * c - cost * b - fees * b * c
        apv = op * b * c + net * a
        alerts = []
        if apv < 0:
            alerts.append(dict(level="CRITICAL", code="NEGATIVE_APV", message="调整现值小于零"))
        elif net < 0:
            alerts.append(dict(level="WARNING", code="NEGATIVE_FINANCING", message="融资净效应小于零"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, years=annual,
                    operating_pv=money(op, a), shield_pv=money(shield, b),
                    distress_pv=money(cost, c), issue_fees=money(fees),
                    financing_effect=money(net, b * c), apv=money(apv, a * b * c),
                    alerts=alerts)


def build_demo_data():
    return dict(issue_fees=8000, years=[
        dict(year=1, unlevered_flow=-110000, usable_shield=5250, distress_cost=0,
             operating_rate="0.10", shield_rate="0.05", distress_rate="0.08"),
        dict(year=2, unlevered_flow=122100, usable_shield=5565, distress_cost=11772,
             operating_rate="0.11", shield_rate="0.06", distress_rate="0.09"),
    ])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"提示阈值为{r['policy']}，按未舍入值判断。",
             "", f"**调整现值（元） {r['apv']}**", "",
             "|年度|经营现值（元）|税盾现值（元）|困境成本现值（元）|", "|---:|---:|---:|---:|"]
    for row in r["years"]:
        lines.append("|{year}|{operating_pv}|{shield_pv}|{distress_pv}|".format(**row))
    lines.extend(["|合计|{operating_pv}|{shield_pv}|{distress_pv}|".format(**r), "",
                  "期初发行费 {issue_fees} 元，融资净效应 {financing_effect} 元。".format(**r),
                  "", "## 风险提示", ""])
    lines.extend("- **{level}** {code} {message}".format(**item) for item in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重提示时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_input(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(item["level"] == "CRITICAL" for item in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
