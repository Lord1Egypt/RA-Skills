#!/usr/bin/env python3
"""资金池虚拟抵息分摊。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "资金池虚拟抵息分摊"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或结算指令。"
ZERO = D(0)
CENT = D("0.01")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError("无效小数")
        value = format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", str(value)):
        raise ValueError("数字限整数部分30位、小数部分12位，不接受指数或特殊值")
    return D(value) or ZERO


def parse_token(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"字段必须恰为 {names}")


def records(items):
    if not isinstance(items, list) or not items:
        raise ValueError("账户和每日记录均须为非空数组")
    return items


def validate(data):
    fields(data, "debit_rate credit_rate day_basis accounts")
    debit, credit, basis = (number(data[k]) for k in ("debit_rate", "credit_rate", "day_basis"))
    if not ZERO <= debit <= D(1) or not ZERO <= credit <= D(1):
        raise ValueError("年利率须在 0 至 1 之间")
    if basis < ZERO or basis != basis.to_integral_value():
        raise ValueError("计息基数须为非负整数")
    ids = set()
    days = {}
    for account in records(data["accounts"]):
        fields(account, "id balances")
        key = account["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", key):
            raise ValueError("账户标识无效")
        if key in ids:
            raise ValueError("账户标识重复")
        ids.add(key)
        previous = ""
        for row in records(account["balances"]):
            fields(row, "date balance")
            day = row["date"]
            if not isinstance(day, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
                raise ValueError("日期须为 YYYY-MM-DD")
            date.fromisoformat(day)
            if day <= previous:
                raise ValueError("同一账户日期须严格递增")
            previous = day
            balance = number(row["balance"])
            if balance != balance.quantize(CENT):
                raise ValueError("余额须精确到分")
            days.setdefault(day, {})[key] = balance
    return debit, credit, basis, ids, days


def money(value):
    rounded = value.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else ZERO, ".2f")


def distribute(amount, weights, total):
    """按整数分分配，精确余数相同时按账户标识排序。"""
    if not total:
        return {}
    cents = abs(amount) / CENT
    parts = {}
    remainders = []
    for key, weight in weights.items():
        whole, remainder = divmod(cents * weight, total)
        parts[key] = whole
        remainders.append((-remainder, key))
    extra = int(cents - sum(parts.values(), ZERO))
    for _, key in sorted(remainders)[:extra]:
        parts[key] += D(1)
    return {key: (count * CENT).copy_sign(amount) for key, count in parts.items()}


def price(day, balances, debit, credit, basis):
    def annual(balance):
        return balance * (credit if balance >= ZERO else debit)

    positive = {k: v for k, v in balances.items() if v > ZERO}
    negative = {k: -v for k, v in balances.items() if v < ZERO}
    funds = sum(positive.values(), ZERO)
    debt = sum(negative.values(), ZERO)
    net = funds - debt
    offset = min(funds, debt)
    standalone = sum((annual(v) for v in balances.values()), ZERO)
    pooled = annual(net)
    savings = ((pooled - standalone) / basis).quantize(CENT)
    credit_share = (savings / D(2)).quantize(CENT)
    shares = distribute(credit_share, positive, funds)
    shares.update(distribute(savings - credit_share, negative, debt))
    principals = distribute(offset, positive, funds)
    principals.update(distribute(offset, negative, debt))
    rows = [dict(id=k, balance=money(v), interest=money(annual(v) / basis),
                 offset_principal=money(principals.get(k, ZERO)),
                 allocation=money(shares.get(k, ZERO)))
            for k, v in sorted(balances.items())]
    return dict(date=day, pool_balance=money(net), offset_principal=money(offset),
                standalone_interest=money(standalone / basis), pool_interest=money(pooled / basis),
                savings=money(savings), accounts=rows)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        debit, credit, basis, ids, days = validate(data)
        alerts = []
        results = []
        if not basis:
            alerts.append(dict(level="CRITICAL", code="ZERO_BASIS", message="计息基数为零，全部暂停"))
        for day, balances in sorted(days.items()):
            missing = sorted(ids.difference(balances))
            if missing:
                alerts.append(dict(level="CRITICAL", code="UNMATCHED_DATE", date=day,
                                   missing_ids=missing, message="日期缺报，跳过当日"))
            elif basis:
                row = price(day, balances, debit, credit, basis)
                results.append(row)
                if debit < credit and D(row["offset_principal"]) > ZERO:
                    alerts.append(dict(level="WARNING", code="NEGATIVE_SAVINGS", date=day,
                                       message="借款利率低于存款利率，抵息产生损失"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    debit_rate=format(debit.normalize(), "f"), credit_rate=format(credit.normalize(), "f"),
                    day_basis=int(basis), days=results, alerts=alerts,
                    total_savings=money(sum((D(r["savings"]) for r in results), ZERO)) if results else None)


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"参数和分摊规则均为{POLICY}。金额单位为元，收息为正。",
             f"借款年率 {r['debit_rate']}，存款年率 {r['credit_rate']}，计息基数 {r['day_basis']} 天。",
             "", "## 风险提示", ""]
    for a in r["alerts"]:
        missing = "、".join(f"`{k}`" for k in a.get("missing_ids", []))
        lines.append(f"- **{a['level']}** {a['code']} {a.get('date', '')} {a['message']} {missing}".rstrip())
    if not r["alerts"]:
        lines.append("无预警。")
    total = r["total_savings"]
    lines += ["", "## 已核算日期", "", f"节省合计 {total} 元" if total is not None else "无可核算日期。"]
    for d in r["days"]:
        lines += ["", f"### {d['date']}", "",
                  f"池净余额 {d['pool_balance']}，单侧抵销本金 {d['offset_principal']}，"
                  f"单户利息合计 {d['standalone_interest']}，池利息 {d['pool_interest']}，节省 {d['savings']}。",
                  "", "|账户|余额|单户利息|抵销本金|分摊节省|", "|---|---:|---:|---:|---:|"]
        for a in d["accounts"]:
            lines.append(f"|`{a['id']}`|{a['balance']}|{a['interest']}|{a['offset_principal']}|{a['allocation']}|")
    return "\n".join(lines)


def build_demo_data():
    return dict(debit_rate="0.054", credit_rate="0.018", day_basis=360, accounts=[
        dict(id="A", balances=[dict(date="2026-01-01", balance=60000),
                               dict(date="2026-01-02", balance=30000)]),
        dict(id="B", balances=[dict(date="2026-01-01", balance=40000)]),
        dict(id="C", balances=[dict(date="2026-01-01", balance=-80000),
                               dict(date="2026-01-02", balance=-20000)])])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=parse_token,
            parse_int=parse_token, parse_constant=parse_token, object_pairs_hook=unique_object)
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
