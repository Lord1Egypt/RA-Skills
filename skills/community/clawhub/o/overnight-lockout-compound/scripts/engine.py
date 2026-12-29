#!/usr/bin/env python3
"""隔夜利率锁定期复利计息。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import MAX_EMAX, MIN_EMIN, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "隔夜利率锁定期复利计息"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作计息与对账辅助工具，不构成最终审计或结算依据。"
CENT = D("0.01")
DISPLAY = D("0.000000000000000001")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 应为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError(f"{key} 格式错误")
    x = D(value)
    if not x.is_finite() or x.adjusted() >= 40 or x.as_tuple().exponent < -24:
        raise ValueError(f"{key} 最多 40 位整数和 24 位小数")
    return x if x else D(0)


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("不接受科学记数法")
    return number(raw, "JSON 数值")


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(required))


def integer(value, key):
    x = number(value, key)
    if x != x.to_integral_value() or x < 0:
        raise ValueError(f"{key} 应为非负整数")
    return int(x)


def plain(x):
    if not x:
        return "0"
    s = format(x, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(x):
    rounded = x.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else D("0.00"), "f")


def validate(data):
    fields(data, ("principal", "basis", "lockout", "observations"), ("expected_interest",))
    principal = number(data["principal"], "principal")
    basis = number(data["basis"], "basis")
    lockout = integer(data["lockout"], "lockout")
    rows = data["observations"]
    if principal <= 0 or basis <= 0:
        raise ValueError("本金与计息基数必须为正")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError("应提供 1 至 10000 条观测")
    if lockout >= len(rows):
        raise ValueError("至少保留一条未锁定观测")
    observations = []
    previous = None
    for row in rows:
        fields(row, ("date", "rate", "days"))
        stamp = row["date"]
        if not isinstance(stamp, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", stamp):
            raise ValueError("日期格式应为 YYYY-MM-DD")
        current = date.fromisoformat(stamp)
        if previous is not None and current <= previous:
            raise ValueError("日期重复或未按时间递增")
        days = integer(row["days"], "days")
        if not days:
            raise ValueError("天数必须为正")
        observations.append((stamp, number(row["rate"], "rate"), D(days)))
        previous = current
    expected = None
    if "expected_interest" in data:
        expected = number(data["expected_interest"], "expected_interest")
        if expected != expected.quantize(CENT, rounding=ROUND_HALF_UP):
            raise ValueError("申报利息须精确到分")
    return principal, basis, lockout, observations, expected


def multiply_terms(terms):
    # Balance the products so a long schedule avoids thousands of large multiplications.
    if len(terms) == 1:
        return terms[0]
    mid = len(terms) // 2
    return multiply_terms(terms[:mid]) * multiply_terms(terms[mid:])


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        # 10,000 valid factors can exceed 10**1_000_000 even with exact products.
        ctx.Emax = MAX_EMAX
        ctx.Emin = MIN_EMIN
        principal, basis, lockout, rows, expected = validate(data)
        anchor = len(rows) - lockout - 1
        details = []
        terms = []
        basis_digits = len(basis.as_tuple().digits)
        # Separate products keep recurring daily quotients out of the accumulation.
        for i, (stamp, rate, days) in enumerate(rows):
            source, applied, _ = rows[min(i, anchor)]
            term = basis + applied * days
            if term <= 0:
                raise ValueError("实际计息因子必须为正")
            with localcontext() as display:
                display.prec = 200
                factor = (term / basis).quantize(DISPLAY, rounding=ROUND_HALF_UP)
            details.append(dict(date=stamp, rate=plain(rate), days=int(days),
                                locked=i > anchor, source_date=source,
                                applied_rate=plain(applied), factor=plain(factor)))
            ctx.prec += max(len(term.as_tuple().digits), basis_digits)
            terms.append(term)

        # Allow for exponent alignment, integer growth and rounding near half a cent.
        numerator = multiply_terms(terms)
        denominator = basis ** len(rows)
        ctx.prec += abs(numerator.adjusted() - denominator.adjusted()) + 160
        amount = principal * (numerator - denominator)
        ctx.prec += len(denominator.as_tuple().digits)
        interest = money(amount / denominator)
        product = (numerator / denominator).quantize(DISPLAY, rounding=ROUND_HALF_UP)
        alerts = []
        if expected is not None and expected != D(interest):
            alerts.append(dict(level="CRITICAL", code="INTEREST_CONFLICT",
                               message="申报利息与计算利息不一致，请复核。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, principal=plain(principal),
                    basis=plain(basis), lockout=lockout, n=len(rows), observations=details,
                    product=plain(product), interest=interest,
                    expected_interest=None if expected is None else money(expected), alerts=alerts)


def build_demo_data():
    return dict(principal="1000000", basis=360, lockout=2, expected_interest="500.00",
                observations=[
                    dict(date="2026-03-04", rate="0.036", days=1),
                    dict(date="2026-03-05", rate="0.027", days=1),
                    dict(date="2026-03-06", rate="0.031", days=3),
                    dict(date="2026-03-09", rate="0.032", days=1)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"计息参数与对账规则均为{POLICY}。",
             "", f"本金 {r['principal']}，基数 {r['basis']}，共 {r['n']} 条，末 {r['lockout']} 条锁定。",
             "", "|日期|原年利率|天数|锁定|取息日|适用年利率|因子|",
             "|---|---:|---:|---|---|---:|---:|"]
    for row in r["observations"]:
        flag = "是" if row["locked"] else "否"
        lines.append(f"|{row['date']}|{row['rate']}|{row['days']}|{flag}|"
                     f"{row['source_date']}|{row['applied_rate']}|{row['factor']}|")
    lines += ["", f"因子乘积 {r['product']}，**利息 {r['interest']}**。",
              "", "申报利息 " + (r["expected_interest"] or "未提供") + "。"]
    for a in r["alerts"]:
        lines.append(f"\n- **{a['level']}** {a['code']} {a['message']}")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏对账冲突示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="对账冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=token, parse_int=token,
            parse_constant=token, object_pairs_hook=unique)
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
