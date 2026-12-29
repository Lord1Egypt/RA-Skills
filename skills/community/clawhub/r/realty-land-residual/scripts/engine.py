#!/usr/bin/env python3
"""开发地块剩余地价反推。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "开发地块剩余地价反推"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须人工复核，不构成正式估价或最终审计结论。"
ZERO = Decimal("0")
ONE = Decimal("1")
CENT = Decimal("0.01")


def decimal_token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("仅接受普通十进制数，整数最多 24 位，小数最多 12 位")
    value = Decimal(raw)
    return value if value else ZERO


def number(value, key, *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, Decimal):
        # JSON 数字已按原始词法检查。极小的普通小数转为 str 时可能出现指数。
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 24:
            raise ValueError(f"{key} 数值越界")
        value = format(value, "f")
    result = decimal_token(str(value))
    if result < ZERO or (positive and not result):
        raise ValueError(f"{key} 须为正数" if positive else f"{key} 不得为负")
    return result


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=decimal_token,
                      parse_float=decimal_token, parse_constant=decimal_token,
                      object_pairs_hook=unique_object)


def fields(obj, required):
    if not isinstance(obj, dict) or set(obj) != set(required.split()):
        raise ValueError(f"对象必须且只能包含 {required}")


def plain(value):
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def money(value):
    rounded = value.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded, "f") if rounded else "0.00"


def calculate(data):
    fields(data, "items sales_fees build_costs profit_rate land_fee_rate")
    items = data["items"]
    if not isinstance(items, list) or not 1 <= len(items) <= 10000:
        raise ValueError("items 须为含 1 至 10000 项的数组")

    with localcontext() as ctx:
        # 面积乘单价汇总至多 52 位整数、24 位小数，费率乘积至多 24 位小数。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        fees = number(data["sales_fees"], "sales_fees")
        costs = number(data["build_costs"], "build_costs")
        profit = number(data["profit_rate"], "profit_rate")
        fee_rate = number(data["land_fee_rate"], "land_fee_rate")
        gross = ZERO
        seen = set()
        rows = []
        for item in items:
            fields(item, "id area price")
            key = item["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
                raise ValueError("id 限 1 至 64 个英文字母、数字、下划线或短横线")
            if key in seen:
                raise ValueError("items 中 id 重复")
            seen.add(key)
            area = number(item["area"], "area", positive=True)
            price = number(item["price"], "price")
            sales = area * price
            gross += sales
            rows.append(dict(id=key, area=plain(area), price=plain(price), sales=money(sales)))

        net = gross - fees
        factor = ONE + profit
        # 通分后再除，避免循环小数在相减或半分边界处带来误差。
        numerator = net - costs * factor
        budget = numerator / factor
        residual = numerator / (factor * (ONE + fee_rate))
        alerts = []
        if numerator < ZERO:
            alerts.append(dict(level="CRITICAL", code="NEGATIVE_RESIDUAL",
                               message="未舍入剩余地价为负，请复核售价、成本及费率。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, items=rows,
                    gross_sales=money(gross), sales_fees=plain(fees), net_sales=money(net),
                    profit_rate=plain(profit), cost_limit=money(net / factor),
                    build_costs=plain(costs), land_budget=money(budget),
                    land_fee_rate=plain(fee_rate), residual_land_price=money(residual),
                    alerts=alerts)


def render_markdown(report):
    r = report
    lines = [f"# {r['title']}", "", r["disclaimer"], "",
             f"测算参数与预警口径为{r['policy']}。费率用小数表示。", "",
             f"**剩余地价（元）**　{r['residual_land_price']}", ""]
    for alert in r["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']}　{alert['message']}")
    if not r["alerts"]:
        lines.append("未触发负地价预警。")
    lines += ["", "## 销售明细", "", "|编号|面积（平方米）|单价（元/平方米）|销售额（元）|",
              "|---|---:|---:|---:|"]
    lines.extend(f"|{x['id']}|{x['area']}|{x['price']}|{x['sales']}|" for x in r["items"])
    lines += ["", "## 反推过程（元）", "",
              f"1. 销售总额 {r['gross_sales']} 扣除销售费用 {r['sales_fees']}，净销售额 {r['net_sales']}。",
              f"2. 按成本利润率 {r['profit_rate']} 反推成本上限 {r['cost_limit']}，"
              f"扣除建造成本 {r['build_costs']}，含费土地预算 {r['land_budget']}。",
              f"3. 含费土地预算除以（1 + 土地费率 {r['land_fee_rate']}），得剩余地价 {r['residual_land_price']}。",
              "", "计算结果展示到分，汇总与预警均使用未舍入值。"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = dict(items=[dict(id="A", area=8000, price=6200),
                               dict(id="B", area=1200, price=7500)],
                        sales_fees=1600000, build_costs=49000000,
                        profit_rate="0.20", land_fee_rate="0.05")
        else:
            data = load_input(args.input)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
