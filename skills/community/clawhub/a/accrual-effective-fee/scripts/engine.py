#!/usr/bin/env python3
"""贷款发放费用实际利率摊销。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "贷款发放费用实际利率摊销"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不作为最终审计结论或入账依据。"
CENT = D("0.01")
ZERO = D("0")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return D(token)


def invalid_constant(token):
    raise ValueError("不接受非有限数")


def parse_json(raw):
    return json.loads(raw, parse_float=decimal_token, parse_int=decimal_token,
                      parse_constant=invalid_constant, object_pairs_hook=unique_object)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(required))


def money(value):
    rounded = value.quantize(CENT, rounding=ROUND_HALF_UP)
    return rounded if rounded else rounded.copy_abs()


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError(f"{key} 格式错误")
    n = D(value)
    places = 12 if key == "rate" else 2
    if (not n.is_finite() or n < ZERO or n.adjusted() >= 24
            or not -places <= n.as_tuple().exponent <= 0):
        raise ValueError(f"{key} 须非负，整数最多24位，小数最多{places}位")
    return n.copy_abs() if key == "rate" else money(n)


def calculate(data):
    with localcontext(Context(prec=80, rounding=ROUND_HALF_UP)) as ctx:
        fields(data, ("principal", "deferred_fee", "periods"), ("tolerance",))
        principal = number(data["principal"], "principal")
        fee = number(data["deferred_fee"], "deferred_fee")
        tolerance = number(data.get("tolerance", 0), "tolerance")
        initial = principal - fee
        if initial <= ZERO:
            raise ValueError("本金须大于递延净费用")
        periods = data["periods"]
        if not isinstance(periods, list) or not periods:
            raise ValueError("periods 须为非空数组")

        opening, outstanding = initial, principal
        previous = None
        schedule = []
        for row in periods:
            fields(row, ("date", "rate", "coupon", "principal_receipt"))
            stamp = row["date"]
            if not isinstance(stamp, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", stamp):
                raise ValueError("期末日期须为 YYYY-MM-DD")
            current = date.fromisoformat(stamp)
            if previous is not None and current <= previous:
                raise ValueError("期末日期重复或逆序")
            previous = current
            rate = number(row["rate"], "rate")
            coupon = number(row["coupon"], "coupon")
            receipt = number(row["principal_receipt"], "principal_receipt")
            if receipt > outstanding:
                raise ValueError(f"{stamp} 回收本金超过剩余本金")
            outstanding -= receipt
            # 为逐期复利增长保留完整乘积及加减所需的有效位。
            ctx.prec = max(ctx.prec, len(opening.as_tuple().digits) + 40)
            interest = money(opening * rate)
            amortization = interest - coupon
            closing = opening + amortization - receipt
            schedule.append(dict(date=stamp, opening=opening, rate=format(rate.normalize(), "f"),
                                 interest=interest, coupon=coupon, amortization=amortization,
                                 principal_receipt=receipt, closing=closing,
                                 principal_remaining=outstanding))
            opening = closing

        alerts = []
        if outstanding:
            alerts.append(dict(level="CRITICAL", code="PRINCIPAL_OUTSTANDING",
                               message="到期本金尚未收齐"))
        if closing:
            level = "CRITICAL" if abs(closing) > tolerance else "WARNING"
            alerts.append(dict(level=level, code="MATURITY_RESIDUE",
                               message="到期账面余额非零，请复核利率与现金流"))
        return dict(policy=POLICY, disclaimer=NOTICE, principal=principal, deferred_fee=fee,
                    tolerance=tolerance, initial_basis=initial, schedule=schedule,
                    total_amortization=closing + principal - outstanding - initial,
                    principal_remaining=outstanding, maturity_residue=closing, alerts=alerts)


def build_demo_data():
    return dict(principal=100000, deferred_fee=1000, periods=[
        dict(date="2026-06-30", rate="0.03", coupon=2500, principal_receipt=40000),
        dict(date="2026-12-31", rate="0.03", coupon=1500, principal_receipt=60000)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"金额单位为元。到期容差 {r['tolerance']}（{r['policy']}）。",
             f"本金 {r['principal']}，递延净费用 {r['deferred_fee']}，初始账面价值 {r['initial_basis']}。",
             "", "## 逐期摊销", "",
             "|期末日期|期初账面价值|期间利率（小数）|实际利息|票息|费用摊销|回收本金|期末账面价值|剩余本金|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in r["schedule"]:
        lines.append("|" + "|".join(map(str, row.values())) + "|")
    lines += ["", "## 到期核对", "",
              f"累计摊销 {r['total_amortization']}，剩余本金 {r['principal_remaining']}，"
              f"到期账面余额 {r['maturity_residue']}。", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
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
    parser.add_argument("--strict-exit", action="store_true", help="有 CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, RecursionError, DecimalException) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=str, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
