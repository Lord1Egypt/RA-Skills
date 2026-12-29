#!/usr/bin/env python3
"""项目融资本金雕刻排程。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "项目融资本金雕刻排程"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须经人工复核，不构成最终审计意见。"
ZERO = D("0")
CENT = D("0.01")


def numeric_token(token):
    if "e" in token or "E" in token or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法及非有限数")
    return token


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(text):
    return json.loads(text, parse_int=numeric_token, parse_float=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)


def fields(obj, required):
    if not isinstance(obj, dict) or set(obj) != set(required.split()):
        raise ValueError(f"对象须且仅须包含 {required}")


def number(value, key, places=12):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    # Full match also excludes whitespace, line separators and control characters.
    token = str(value) if not isinstance(value, D) else format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 格式无效，整数最多 30 位，小数最多 {places} 位")
    n = D(token)
    if n < ZERO or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 须非负且小数最多 {places} 位")
    return n if n else ZERO


def money(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP)


def plain(n):
    return format(n.normalize(), "f")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return schedule(data)


def schedule(data):
    fields(data, "opening_debt periods")
    balance = money(number(data["opening_debt"], "opening_debt", 2))
    periods = data["periods"]
    if not isinstance(periods, list) or not periods:
        raise ValueError("periods 须为非空数组")
    rows, alerts = [], []
    total_gap = money(ZERO)
    previous = ZERO
    seen = set()
    for index, item in enumerate(periods):
        fields(item, "period cfads target_dscr rate")
        period = number(item["period"], "period")
        if not period or period != period.to_integral_value():
            raise ValueError("period 须为正整数")
        if period in seen:
            raise ValueError("period 重复")
        if period < previous:
            raise ValueError("period 须严格递增")
        seen.add(period)
        previous = period
        cash = money(number(item["cfads"], "cfads", 2))
        target = number(item["target_dscr"], "target_dscr")
        if not target:
            raise ValueError(f"periods[{index}].target_dscr 须大于零")
        rate = number(item["rate"], "rate")

        capacity = money(cash / target)
        due = money(balance * rate)
        paid = min(capacity, due)
        gap = due - paid
        principal = min(balance, capacity - paid)
        closing = balance - principal
        pid = int(period)
        rows.append(dict(period=pid, opening_debt=balance, cfads=cash,
                         target_dscr=plain(target), rate=plain(rate),
                         service_capacity=capacity, interest_due=due,
                         interest_paid=paid, interest_gap=gap, principal=principal,
                         debt_service=paid + principal, closing_debt=closing))
        if gap:
            alerts.append(dict(level="CRITICAL", code="INTEREST_GAP", period=pid,
                               message=f"利息缺口 {gap} 元"))
        total_gap += gap
        balance = closing
    if balance:
        alerts.append(dict(level="WARNING", code="BALLOON", period=rows[-1]["period"],
                           message=f"期末待偿本金 {balance} 元"))
    return dict(policy=POLICY, disclaimer=NOTICE, schedule=rows,
                balloon=balance, total_interest_gap=total_gap, alerts=alerts)


def build_demo_data():
    return dict(opening_debt=1000000, periods=[
        dict(period=1, cfads=150000, target_dscr="1.25", rate="0.02"),
        dict(period=2, cfads=12500, target_dscr="1.25", rate="0.02"),
        dict(period=3, cfads=250000, target_dscr="1.25", rate="0.015"),
    ])


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"],
             f"覆盖目标及预警规则均为{report['policy']}。金额单位为元，利率为当期小数。",
             "", f"期末待偿本金 **{report['balloon']}** 元，累计利息缺口 "
             f"**{report['total_interest_gap']}** 元。", "", "## 风险提示", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']} 第 {alert['period']} 期"
                     f" {alert['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    lines.extend(["", "## 逐期排程", "",
                  "|期号|期初本金|CFADS|目标 DSCR|利率|偿债额度|应付利息|已付利息|利息缺口|还本|本息支付|期末本金|",
                  "|" + "---:|" * 12])
    lines.extend("|" + "|".join(map(str, row.values())) + "|" for row in report["schedule"])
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
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=str, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
