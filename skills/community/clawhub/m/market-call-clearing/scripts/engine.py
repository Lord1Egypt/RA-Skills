#!/usr/bin/env python3
"""双边集合竞价清算与成交分配。"""

import argparse
import json
import re
import sys
from dataclasses import dataclass
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "双边集合竞价清算与成交分配"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或实际成交凭证。"
ZERO = D("0")


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅接受普通十进制数")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(source):
    return json.loads(source, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 数值类型错误")
    n = decimal_token(value) if isinstance(value, str) else D(value)
    if not n.is_finite() or n < ZERO:
        raise ValueError(f"{key} 需要非负有限数")
    if key != "limit_price" and n != n.to_integral_value(rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 必须为整数")
    if key == "lots" and not n:
        raise ValueError("lots 必须为正")
    return n if n else ZERO


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


@dataclass(frozen=True)
class Order:
    side: str
    price: D
    lots: D
    sequence: D
    order_id: str | None


def read_orders(data):
    if not isinstance(data, dict) or set(data) != {"orders"}:
        raise ValueError("顶层仅允许 orders")
    if not isinstance(data["orders"], list) or not data["orders"]:
        raise ValueError("orders 必须为非空数组")
    required = {"side", "limit_price", "lots", "sequence"}
    orders = []
    sequences, ids = set(), set()
    for i, row in enumerate(data["orders"]):
        if not isinstance(row, dict) or not required <= row.keys() <= required | {"order_id"}:
            raise ValueError(f"orders[{i}] 字段缺失或多余")
        if row["side"] not in ("buy", "sell"):
            raise ValueError("side 仅允许 buy 或 sell")
        oid = row.get("order_id")
        if "order_id" in row:
            if not isinstance(oid, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", oid):
                raise ValueError("order_id 格式错误")
            if oid in ids:
                raise ValueError("order_id 重复")
            ids.add(oid)
        seq = number(row["sequence"], "sequence")
        if seq in sequences:
            raise ValueError("sequence 重复")
        sequences.add(seq)
        orders.append(Order(row["side"], number(row["limit_price"], "limit_price"),
                            number(row["lots"], "lots"), seq, oid))
    return orders


def scan(orders):
    buys, sells = {}, {}
    for order in orders:
        levels = buys if order.side == "buy" else sells
        levels[order.price] = levels.get(order.price, ZERO) + order.lots
    demand, supply = sum(buys.values(), ZERO), ZERO
    rows = []
    best = None
    for price in sorted(buys.keys() | sells.keys()):
        # 同价卖单先加入，同价买单在本档计算后才移除。
        supply += sells.get(price, ZERO)
        volume = min(demand, supply)
        gap = abs(demand - supply)
        rank = (-volume, gap, price)
        if best is None or rank < best:
            best = rank
        rows.append(dict(price=plain(price), buy_lots=plain(demand), sell_lots=plain(supply),
                         matched_lots=plain(volume), imbalance=plain(gap)))
        demand -= buys.get(price, ZERO)
    return rows, -best[0], best[2]


def allocate(orders, volume, price):
    fills = []
    for side in ("buy", "sell"):
        remaining = volume
        queue = (o for o in orders if o.side == side)
        for order in sorted(queue, key=lambda o: (
                o.price.copy_negate() if side == "buy" else o.price, o.sequence)):
            eligible = order.price >= price if side == "buy" else order.price <= price
            filled = min(remaining, order.lots) if eligible else ZERO
            remaining -= filled
            fills.append(dict(order_id=order.order_id, side=side, sequence=plain(order.sequence),
                              limit_price=plain(order.price), lots=plain(order.lots),
                              filled_lots=plain(filled), remaining_lots=plain(order.lots - filled),
                              fill_price=plain(price) if filled else None))
    return fills


def calculate(data):
    orders = read_orders(data)
    with localcontext() as ctx:
        # 整手总量最多增加订单条数的位数。d 位整数的最高调整指数为 d - 1。
        ctx.prec = max(34, max(o.lots.adjusted() for o in orders) + 1 + len(str(len(orders))))
        ctx.Emax = max(ctx.Emax, ctx.prec - 1)
        ctx.rounding = ROUND_HALF_UP
        rows, volume, price = scan(orders)
        alerts = []
        if not volume:
            alerts.append(dict(level="CRITICAL", code="NO_CROSS",
                               message="无可交叉买卖报价，无法形成清算价。"))
        return dict(clearing_price=plain(price) if volume else None,
                    matched_lots=plain(volume), candidates=rows,
                    allocations=allocate(orders, volume, price), alerts=alerts)


def demo():
    return [
        {"orders": [
            dict(order_id="B1", side="buy", limit_price="10.50", lots=2, sequence=3),
            dict(order_id="B2", side="buy", limit_price=10, lots=4, sequence=1),
            dict(order_id="S1", side="sell", limit_price=10, lots=5, sequence=2),
        ]},
        {"orders": [
            dict(side="buy", limit_price=9, lots=3, sequence=1),
            dict(side="sell", limit_price=11, lots=2, sequence=2),
        ]},
    ]


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "", f"规则与阈值为{report['policy']}。"]
    for i, book in enumerate(report["reports"], 1):
        price = book["clearing_price"]
        lines += ["", f"## 订单簿 {i}", "",
                  f"清算价 {price if price is not None else '无'}，成交 {book['matched_lots']} 手。", ""]
        for alert in book["alerts"]:
            lines.append(f"- **{alert['level']}** {alert['code']}　{alert['message']}")
        lines += ["", "### 逐价试算", "", "|报价|可买手数|可卖手数|可成交手数|绝对差额|",
                  "|---:|---:|---:|---:|---:|"]
        for c in book["candidates"]:
            lines.append("|{price}|{buy_lots}|{sell_lots}|{matched_lots}|{imbalance}|".format(**c))
        lines += ["", "### 成交分配", "", "|订单|方向|序号|限价|申报手数|成交手数|剩余手数|成交价|",
                  "|---|---|---:|---:|---:|---:|---:|---:|"]
        for a in book["allocations"]:
            oid = f"\x60{a['order_id']}\x60" if a["order_id"] else "—"
            side = "买" if a["side"] == "buy" else "卖"
            lines.append(f"|{oid}|{side}|{a['sequence']}|{a['limit_price']}|{a['lots']}|"
                         f"{a['filled_lots']}|{a['remaining_lots']}|{a['fill_price'] or '—'}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    source.add_argument("--demo", action="store_true", help="运行两组脱敏示例")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警时返回 2")
    args = parser.parse_args(argv)
    try:
        books = demo() if args.demo else [loads(args.input.read_text(encoding="utf-8-sig"))]
        reports = [calculate(book) for book in books]
    except (ValueError, DecimalException, RecursionError, OSError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    result = dict(policy=POLICY, disclaimer=NOTICE, reports=reports)
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(result))
    critical = any(a["level"] == "CRITICAL" for r in reports for a in r["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
