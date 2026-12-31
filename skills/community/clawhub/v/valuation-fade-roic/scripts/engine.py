#!/usr/bin/env python3
"""超额资本回报衰减估值。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "超额资本回报衰减估值"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或投资建议。"
CENT = D("0.01")
RATE = D("0.000000000001")
ZERO = D(0)
REQUIRED = {"opening_capital", "r", "k", "n", "investments"}


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,32}(?:\.[0-9]{1,32})?", token):
        raise ValueError(f"{key} 需普通十进制，整数和小数各最多 32 位（{POLICY}）")
    result = D(token)
    return result if result else ZERO


def decimal_token(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    # 保留原文，避免极小的合法小数被 Decimal 转为指数表示。
    return token


def reject_constant(_):
    raise ValueError("禁止非有限数")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_float=decimal_token, parse_int=decimal_token,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)


def rounded(value, unit=CENT):
    result = value.quantize(unit, rounding=ROUND_HALF_UP)
    return format(result.copy_abs() if not result else result, "f")


def calculate(data):
    if (not isinstance(data, dict) or not REQUIRED <= data.keys()
            or data.keys() - REQUIRED - {"declared_value"}):
        raise ValueError("输入对象字段缺失或多余")
    opening, r, k, n = (number(data[key], key) for key in ("opening_capital", "r", "k", "n"))
    if opening < ZERO or k <= -1:
        raise ValueError("初始资本须非负，k 须大于 -1")
    if n <= ZERO or n != n.to_integral_value() or n > D(1000):
        raise ValueError(f"n 须为正整数，最多 1000 年（{POLICY}）")
    rows = data["investments"]
    if not isinstance(rows, list) or len(rows) != n:
        raise ValueError("investments 须为恰好 n 条年度记录")

    # 每乘一次 1+k 最多增加 65 位。保留完整分子、分母及除法舍入保护位。
    growth_digits = len(k.as_tuple().digits) + max(0, -k.as_tuple().exponent) + 2
    with localcontext(Context(prec=256 + int(n) * growth_digits, rounding=ROUND_HALF_UP)):
        capital = opening
        growth = D(1) + k
        discount = D(1)
        numerator = ZERO
        years, alerts = [], []
        for year, row in enumerate(rows, 1):
            if not isinstance(row, dict) or row.keys() != {"year", "amount"}:
                raise ValueError("年度记录须仅包含 year 和 amount")
            t = D(year)
            if number(row["year"], "year") != t:
                raise ValueError("年度编号必须从 1 连续递增且不重复")
            investment = number(row["amount"], "amount")
            closing = capital + investment
            if closing < ZERO:
                raise ValueError(f"第 {year} 年末资本为负")
            spread_num = (r - k) * (n - t + D(1))
            profit_num = capital * spread_num
            discount *= growth
            # 统一分母为 n*(1+k)^t，避免累计已舍入的逐年现值。
            numerator = numerator * growth + profit_num
            years.append(dict(year=year, opening_capital=rounded(capital),
                              return_rate=rounded((k * n + spread_num) / n, RATE),
                              excess_profit=rounded(profit_num / n),
                              discounted_profit=rounded(profit_num / (n * discount)),
                              investment=rounded(investment), closing_capital=rounded(closing)))
            capital = closing

        denominator = n * discount
        value = rounded((opening * denominator + numerator) / denominator)
        declared = rounded(number(data["declared_value"], "declared_value")) if "declared_value" in data else None
        if numerator < ZERO:
            alerts.append(dict(level="WARNING", code="NEGATIVE_EXCESS",
                               message="超额利润现值合计为负。"))
        if declared is not None and declared != value:
            alerts.append(dict(level="CRITICAL", code="VALUE_CONFLICT",
                               message="申报估值与模型估值按分核对不一致。"))
        return dict(policy=POLICY, disclaimer=NOTICE, opening_capital=rounded(opening),
                    r=format(r, "f"), k=format(k, "f"), n=int(n), years=years,
                    total_discounted_profit=rounded(numerator / denominator),
                    value=value, declared_value=declared, alerts=alerts)


def build_demo_data():
    return dict(opening_capital=800000, r="0.06", k="0.10", n=3,
                investments=[dict(year=1, amount=50000), dict(year=2, amount=-20000),
                             dict(year=3, amount=0)], declared_value=800000)


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], f"参数与限制为{POLICY}。金额单位为元。",
             "", "初始资本 {opening_capital}，初始回报率 {r}，资本成本 {k}，衰减期 {n} 年。".format(**report),
             "期后超额利润为零。利率以小数表示。", "",
             "|年|期初资本|回报率|超额利润|折现利润|净投资|期末资本|",
             "|---:|---:|---:|---:|---:|---:|---:|"]
    lines.extend("|{year}|{opening_capital}|{return_rate}|{excess_profit}|{discounted_profit}|"
                 "{investment}|{closing_capital}|".format(**row) for row in report["years"])
    lines += ["", "超额利润现值合计 {total_discounted_profit}，模型估值 **{value}**。".format(**report),
              f"申报估值 {report['declared_value'] or '未提供'}。", "", "## 风险提示", ""]
    lines.extend("- **{level}** {code}　{message}".format(**a) for a in report["alerts"])
    if not report["alerts"]:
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
    parser.add_argument("--strict-exit", action="store_true", help="估值冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
