#!/usr/bin/env python3
"""客户关系超额收益估值，单一存量客户群。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "客户关系超额收益估值"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或正式估值意见。"
ZERO = D("0")
ONE = D("1")
FACTORS = ("attrition", "margin", "asset_charge", "tax_rate", "discount_factor")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    raw = str(value) if not isinstance(value, D) else format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", raw):
        raise ValueError(f"{key} 仅接受普通十进制，整数最多30位，小数最多12位")
    n = D(raw)
    return n if n else ZERO


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("不接受科学计数法")
    return number(raw, "JSON 数字")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_float=token, parse_int=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def fixed(n, scale="0.01"):
    rounded = n.quantize(D(scale), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else rounded.copy_abs(), "f")


def validate(data):
    if not isinstance(data, dict) or set(data) != {"opening_revenue", "periods"}:
        raise ValueError("根对象须且仅含 opening_revenue 和 periods")
    opening = number(data["opening_revenue"], "opening_revenue")
    if opening < ZERO:
        raise ValueError("期初收入不能为负")
    rows = data["periods"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 600:
        raise ValueError("periods 须为 1 至 600 项数组")
    periods = []
    alerts = []
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or "period" not in row or set(row).difference(FACTORS, {"period"}):
            raise ValueError(f"第{i}项缺少 period 或含未知字段")
        if number(row["period"], "period") != D(i):
            raise ValueError("period 必须从 1 开始连续递增，不得重复")
        factors = {}
        for key in FACTORS:
            if row.get(key) is None:
                alerts.append(dict(level="CRITICAL", code="MISSING_FACTOR", period=i,
                                   field=key, message="缺少计算因子"))
                continue
            n = number(row[key], key)
            if key == "attrition" and not ZERO <= n <= ONE:
                alerts.append(dict(level="CRITICAL", code="ATTRITION_RANGE", period=i,
                                   field=key, message="流失率超出 [0,1]"))
            elif key == "asset_charge" and n < ZERO:
                raise ValueError(f"第{i}期资产贡献费用不能为负")
            elif key in ("margin", "tax_rate") and not ZERO <= n <= ONE:
                raise ValueError(f"第{i}期 {key} 必须在 [0,1]")
            elif key == "discount_factor" and not ZERO < n <= ONE:
                raise ValueError(f"第{i}期折现因子必须在 (0,1]")
            factors[key] = n
        periods.append(factors)
    return opening, periods, alerts


def calculate(data):
    opening, periods, alerts = validate(data)
    with localcontext() as ctx:
        # 期初金额、逐期存续率积、利润率、税率和折现因子，另留求和进位。
        ctx.prec = 96 + 12 * len(periods)
        ctx.rounding = ROUND_HALF_UP
        survival = ONE
        total = ZERO
        results = []
        for i, p in enumerate(periods, 1):
            if alerts and i == alerts[0]["period"]:
                break
            survival *= ONE - p["attrition"]
            revenue = opening * survival
            earnings = revenue * p["margin"]
            residual = earnings - p["asset_charge"]
            after_tax = residual * (ONE - p["tax_rate"])
            pv = after_tax * p["discount_factor"]
            total += pv
            results.append(dict(period=i, survival=fixed(survival, "0.000000000001"),
                                retained_revenue=fixed(revenue), operating_earnings=fixed(earnings),
                                asset_charge=fixed(p["asset_charge"]), residual=fixed(residual),
                                after_tax=fixed(after_tax), present_value=fixed(pv)))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, opening_revenue=fixed(opening),
                    periods=results, customer_value=None if alerts else fixed(total), alerts=alerts)


def render_markdown(report):
    value = report["customer_value"] or "暂停测算（仅列冲突前有效期次）"
    lines = [f"# {TITLE}", "", f"参数口径为{POLICY}。{NOTICE}", "",
             f"期初收入 {report['opening_revenue']} 元。客户关系价值 **{value}**"
             + (" 元" if not report["alerts"] else ""), "", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} 第{a['period']}期 {a['field']} {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    lines.extend(["", "## 存量客户逐期测算（金额单位为元）", "",
                  "|期次|累计存续率|留存收入|经营收益|资产贡献费用|税前超额收益|税后超额收益|现值|",
                  "|---:|---:|---:|---:|---:|---:|---:|---:|"])
    lines.extend("|" + "|".join(map(str, row.values())) + "|" for row in report["periods"])
    return "\n".join(lines)


def build_demo_data():
    return dict(opening_revenue=800000, periods=[
        dict(period=1, attrition="0.10", margin="0.25", asset_charge=30000,
             tax_rate="0.25", discount_factor="0.92"),
        dict(period=2, attrition="0.15", margin="0.24", asset_charge=25000,
             tax_rate="0.25", discount_factor="0.85"),
        dict(period=3, attrition="1.02", margin="0.23", asset_charge=20000, tax_rate="0.25")])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="遇 CRITICAL 返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
