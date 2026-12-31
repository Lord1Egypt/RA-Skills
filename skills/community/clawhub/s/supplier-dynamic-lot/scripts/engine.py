#!/usr/bin/env python3
"""动态批量采购跨期最优订货。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "动态批量采购跨期最优订货"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作采购测算辅助工具，不构成最终审计意见或下单授权。"
ZERO = D("0")
SERIES = ("demand", "setup_fees", "unit_costs", "holding_rates")


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 需要非负十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 30:
            raise ValueError(f"{field} 数值超出范围")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{field} 仅支持普通十进制，整数最多30位，小数最多12位")
    amount = D(token)
    if amount < ZERO:
        raise ValueError(f"{field} 不得为负数")
    return amount or ZERO


def parse_token(token):
    if "e" in token.lower():
        raise ValueError("禁止科学计数法")
    return number(token, "JSON 数值")


def reject_constant(token):
    raise ValueError("禁止非有限数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_input(path):
    raw = sys.stdin.buffer.read().decode("utf-8-sig") if path == Path("-") else path.read_text(encoding="utf-8-sig")
    return json.loads(raw, parse_float=parse_token,
                      parse_int=parse_token, parse_constant=reject_constant,
                      object_pairs_hook=unique_object)


def validate(data):
    required = set(SERIES)
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"period_ids", "budget"}:
        raise ValueError("字段缺失或多余，必填 " + ", ".join(SERIES))
    if any(not isinstance(data[k], list) for k in SERIES):
        raise ValueError("需求和费用序列必须为数组")
    n = len(data["demand"])
    if not 1 <= n <= 1000 or any(len(data[k]) != n for k in SERIES):
        raise ValueError("四个数组须等长，期数为 1 至 1000")
    ids = data.get("period_ids", [f"P{i+1}" for i in range(n)])
    if not isinstance(ids, list) or len(ids) != n:
        raise ValueError("period_ids 必须与需求等长")
    for label in ids:
        if not isinstance(label, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,40}", label):
            raise ValueError("期标识仅允许中英文、数字、下划线和短横线，长度1至40")
    if len(set(ids)) != n:
        raise ValueError("期标识重复")
    series = [[number(v, f"{key}[{i}]") for i, v in enumerate(data[key])] for key in SERIES]
    budget = number(data["budget"], "budget") if "budget" in data else None
    return ids, series, budget


def plain(x):
    if not x:
        return "0"
    s = format(x, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(x):
    return format(x.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def optimize(demand, fees, prices, rates):
    n = len(demand)
    best = [ZERO]
    starts = []
    for end in range(n):
        minimum = None
        quantity = holding = ZERO
        for start in range(end, -1, -1):
            # Moving the order one period earlier carries all later demand.
            holding += rates[start] * quantity
            quantity += demand[start]
            cost = best[start] + holding
            if quantity:
                cost += fees[start] + prices[start] * quantity
            if minimum is None or cost <= minimum:
                minimum, first = cost, start
        best.append(minimum)
        starts.append(first)

    purchases = [ZERO] * n
    end = n
    while end:
        start = starts[end - 1]
        purchases[start] = sum(demand[start:end], ZERO)
        end = start
    return best, purchases


def calculate(data):
    with localcontext() as ctx:
        # Two 42-digit factors and at most three sums over 1000 periods.
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        ids, series, budget = validate(data)
        demand, fees, prices, rates = series
        best, purchases = optimize(*series)
        stock = setup = goods = holding = ZERO
        rows = []
        for i, qty in enumerate(purchases):
            stock += qty - demand[i]
            if stock < ZERO:
                raise ValueError("库存复核失败，出现缺货")
            fee = fees[i] if qty else ZERO
            buy = prices[i] * qty
            carry = rates[i] * stock
            setup += fee
            goods += buy
            holding += carry
            rows.append(dict(period_id=ids[i], demand=plain(demand[i]), order_qty=plain(qty),
                             end_stock=plain(stock), setup_cost=money(fee), purchase_cost=money(buy),
                             holding_cost=money(carry), prefix_min_cost=money(best[i+1])))
        total = setup + goods + holding
        if stock or total != best[-1]:
            raise ValueError("末期库存或成本复核失败")
        alerts = []
        if budget is not None and total >= budget:
            if total > budget:
                alerts.append(dict(level="CRITICAL", code="OVER_BUDGET", message="最优成本超过拟议预算"))
            else:
                alerts.append(dict(level="WARNING", code="AT_BUDGET", message="最优成本恰好达到拟议预算"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    budget=None if budget is None else plain(budget), alerts=alerts,
                    order_count=sum(1 for q in purchases if q), stock_verified=True,
                    setup_cost=money(setup), purchase_cost=money(goods), holding_cost=money(holding),
                    total_cost=money(total), exact_total=plain(total), periods=rows)


def build_demo_data():
    return dict(demand=[40, 30, 0, 50], setup_fees=[80, 80, 80, 80],
                unit_costs=[10, 10, 11, 9], holding_rates=["0.5"] * 4, budget=1300)


def render_markdown(r):
    budget = r["budget"] if r["budget"] is not None else "未设置"
    lines = [f"# {TITLE}", "", NOTICE, "", f"预算（元） {budget}（{POLICY}）",
             "", "## 成本与库存复核", "",
             f"最优成本 {r['total_cost']} 元（未舍入 {r['exact_total']} 元），共订货 {r['order_count']} 次。",
             f"订货固定费 {r['setup_cost']} 元，货款 {r['purchase_cost']} 元，持有费 {r['holding_cost']} 元。",
             "库存复核通过，全程无缺货，期末结清。", "", "## 逐期计划", "",
             "|期标识|需求|订货量|期末库存|固定费|货款|持有费|前缀最优成本|",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for row in r["periods"]:
        lines.append("|" + "|".join(row.values()) + "|")
    lines += ["", "前缀最优成本按各期独立截断计算。各金额独立舍入，单位为元。", "", "## 风险提示", ""]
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
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        r = calculate(build_demo_data() if args.demo else load_input(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(r, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(r))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in r["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
