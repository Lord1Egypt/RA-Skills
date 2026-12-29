#!/usr/bin/env python3
"""零售清仓折扣与库存回报，单品离线测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "零售清仓折扣与库存回报"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为离线辅助工具，结果须经专业复核，不构成最终审计结论。"
ZERO, HUNDRED = D("0"), D("100")
LIMIT = D("1000000000000000")


def token(raw):
    if "e" in raw.lower() or len(raw) > 64 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw):
        raise ValueError("仅接受普通十进制数，限 64 字符")
    return D(raw)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decode(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def number(value, key, places=0, upper=LIMIT, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -64 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 格式无效")
        n = value
    else:
        n = token(str(value))
    if not ZERO <= n <= upper or (positive and not n):
        raise ValueError(f"{key} 超出范围")
    if n != rounded(n, places):
        raise ValueError(f"{key} 最多允许 {places} 位有效小数")
    return rounded(n, places) if n else ZERO


def rounded(n, places=2):
    return n.quantize(D(1).scaleb(-places), rounding=ROUND_HALF_UP)


def show(n, places=2):
    value = rounded(n, places)
    return format(value if value else abs(value), "f")


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象字段必须恰为 {names}")


def rows(value, key):
    if not isinstance(value, list) or not value:
        raise ValueError(f"{key} 必须是非空数组")
    return value


def demand_table(periods):
    table = []
    for index, period in enumerate(rows(periods, "periods"), 1):
        fields(period, "period offers")
        if number(period["period"], "period") != D(index):
            raise ValueError("期次须从 1 开始连续递增")
        offers = {}
        for row in rows(period["offers"], "offers"):
            fields(row, "markdown_pct demand")
            rate = number(row["markdown_pct"], "markdown_pct", 4, HUNDRED)
            if rate in offers:
                raise ValueError("同一期降价率重复")
            offers[rate] = number(row["demand"], "demand")
        table.append(offers)
    return table


def replay(path, table, stock, price, cost, net, target):
    rates = rows(path["markdowns_pct"], "markdowns_pct")
    if len(rates) != len(table):
        raise ValueError("路径须覆盖全部期次")
    left, gross, previous = stock, ZERO, ZERO
    steps = []
    for index, (raw, offers) in enumerate(zip(rates, table), 1):
        rate = number(raw, "markdowns_pct", 4, HUNDRED)
        if rate < previous or rate not in offers:
            raise ValueError("降价率不得回退且须在当期需求表中")
        previous = rate
        unit = rounded(price * (HUNDRED - rate) / HUNDRED)
        sold = min(left, offers[rate])
        left -= sold
        profit = sold * (unit - cost)
        gross += profit
        steps.append(dict(period=str(index), markdown_pct=show(rate, 4), price=show(unit),
                          demand=show(offers[rate], 0), sold=show(sold, 0),
                          remaining=show(left, 0), gross_profit=show(profit)))
    moved = stock - left
    liquidation = left * (net - cost)
    total = gross + liquidation
    eligible = moved * HUNDRED >= target * stock
    return dict(id=path["id"], steps=steps, sold=show(moved, 0), remaining=show(left, 0),
                clearance_pct=show(moved * HUNDRED / stock, 4), eligible=eligible,
                gross_profit=show(gross), liquidation_contribution=show(liquidation),
                total_contribution=show(total))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "opening_units sold_units sales_revenue unit_cost list_price "
           "liquidation_price liquidation_fee target_pct periods paths")
    opening = number(data["opening_units"], "opening_units", positive=True)
    sold = number(data["sold_units"], "sold_units")
    revenue = number(data["sales_revenue"], "sales_revenue", 2)
    cost = number(data["unit_cost"], "unit_cost", 2, positive=True)
    price = number(data["list_price"], "list_price", 2, positive=True)
    salvage = number(data["liquidation_price"], "liquidation_price", 2)
    fee = number(data["liquidation_fee"], "liquidation_fee", 2)
    target = number(data["target_pct"], "target_pct", 4, HUNDRED)
    stock = opening - sold
    if stock <= ZERO or (not sold and revenue):
        raise ValueError("清仓须有剩余库存，历史销量为零时收入须为零")
    average = (opening + stock) * cost / D(2)
    profit = revenue - sold * cost
    history = dict(sell_through_pct=show(sold * HUNDRED / opening, 4),
                   remaining=show(stock, 0), gross_profit=show(profit),
                   average_inventory_cost=show(average, 3), gmroi=show(profit / average, 4))
    table = demand_table(data["periods"])
    paths, alerts, seen = [], [], set()
    for path in rows(data["paths"], "paths"):
        fields(path, "id markdowns_pct")
        name = path["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", name):
            raise ValueError("路径 ID 格式无效")
        if name in seen:
            raise ValueError("路径 ID 重复")
        seen.add(name)
        result = replay(path, table, stock, price, cost, salvage - fee, target)
        paths.append(result)
        if not result["eligible"]:
            alerts.append(dict(id=name, level="CRITICAL", code="TARGET_MISSED"))
        if D(result["total_contribution"]) < ZERO:
            alerts.append(dict(id=name, level="WARNING", code="NEGATIVE_TOTAL"))
    ranked = sorted((p for p in paths if p["eligible"]),
                    key=lambda p: (-D(p["total_contribution"]), p["id"]))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, target_pct=show(target, 4),
                history=history, paths=paths, ranking=[p["id"] for p in ranked], alerts=alerts)


def render_markdown(report):
    h = report["history"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"规则与清仓目标 {report['target_pct']}% 均为{POLICY}。金额单位为元。",
             "", "## 历史表现", "",
             f"售罄率 {h['sell_through_pct']}%，剩余 {h['remaining']} 件，毛利 {h['gross_profit']}，"
             f"平均库存成本 {h['average_inventory_cost']}，GMROI {h['gmroi']} 倍。",
             "", "## 达标路径排名", "",
             " → ".join(f"`{name}`" for name in report["ranking"]) or "无达标路径",
             "", "## 风险提示", ""]
    for alert in report["alerts"]:
        reason = "清仓未达标" if alert["code"] == "TARGET_MISSED" else "总贡献为负"
        lines.append(f"- **{alert['level']}** `{alert['id']}` {alert['code']} {reason}")
    if not report["alerts"]:
        lines.append("无预警。")
    for p in report["paths"]:
        status = "达标" if p["eligible"] else "未达标"
        lines += ["", f"## 路径 `{p['id']}`（{status}）", "",
                  f"售出 {p['sold']} 件，剩余 {p['remaining']} 件，清仓率 {p['clearance_pct']}%，"
                  f"毛利 {p['gross_profit']}，尾货净贡献 {p['liquidation_contribution']}，"
                  f"总贡献 {p['total_contribution']}。", "",
                  "|期次|降价率 %|单价|需求|销量|剩余|毛利|", "|---:|---:|---:|---:|---:|---:|---:|"]
        lines.extend("|" + "|".join(step.values()) + "|" for step in p["steps"])
    return "\n".join(lines)


def demo():
    return dict(opening_units=200, sold_units=100, sales_revenue=9800, unit_cost=60,
                list_price=100, liquidation_price=35, liquidation_fee=5, target_pct=80,
                periods=[dict(period=1, offers=[dict(markdown_pct=10, demand=30),
                                                dict(markdown_pct=20, demand=50)]),
                         dict(period=2, offers=[dict(markdown_pct=20, demand=40),
                                                dict(markdown_pct=50, demand=90)])],
                paths=[dict(id="缓降", markdowns_pct=[10, 20]),
                       dict(id="稳销", markdowns_pct=[20, 20]),
                       dict(id="深折", markdowns_pct=[20, 50])])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
