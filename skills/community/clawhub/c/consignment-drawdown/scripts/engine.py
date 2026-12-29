#!/usr/bin/env python3
"""寄售转售结算与货权核销。"""
import argparse
from bisect import bisect_right
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re
import sys

TITLE = "寄售转售结算与货权核销"
ZERO = D("0")
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助工具，不构成最终审计或付款依据。冲突事件整笔未入账。"
EXTRA = {"receipt": "owner lot location", "transfer": "lot source target",
         "sale": "lot location", "return": "sale_id"}
REASONS = {"OVERSALE": "销售超过本库库存", "OVERTRANSFER": "调拨超过本库库存",
           "EXCESS_RETURN": "退货超过原单可退量", "NO_PRICE": "无已生效货主价",
           "REJECTED_SALE": "原销售未入账"}


def fields(row, names):
    if not isinstance(row, dict) or set(row) != set(names.split()):
        raise ValueError(f"对象字段应为 {names}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[\w-]{1,64}", value):
        raise ValueError("标识符限 1 至 64 个字母、文字、数字、下划线或短横线")
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def numeric_token(token):
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,8})?", token):
        raise ValueError("限普通十进制，整数最多 24 位，小数最多 8 位")
    return D(token)


def number(value, quantity=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数量和单价必须为十进制数")
    # Parsed Decimal may use exponent notation when displayed for tiny prices.
    if isinstance(value, D):
        if not value.is_finite() or not -8 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 24:
            raise ValueError("十进制数超出范围")
        n = value
    else:
        n = numeric_token(str(value))
    if n < ZERO or (quantity and (not n or n != n.to_integral_value())):
        raise ValueError("数量须为正整数，单价须非负")
    return n if n else ZERO


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_float=numeric_token, parse_int=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique)


def units(n):
    return format(n.to_integral_value(), "f")


def money(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        return settle(data)


def settle(data):
    fields(data, "prices events")
    if not isinstance(data["prices"], list) or not isinstance(data["events"], list) or not data["events"]:
        raise ValueError("prices 和 events 须为数组，events 不可为空")
    schedules = {}
    for row in data["prices"]:
        fields(row, "owner effective price")
        dates, rates = schedules.setdefault(identifier(row["owner"]), ([], []))
        start = day(row["effective"])
        if dates and start <= dates[-1]:
            raise ValueError("同货主价格生效日须严格递增")
        dates.append(start)
        rates.append(number(row["price"]))

    lots, sales, totals = {}, {}, {}
    seen, alerts, entries = set(), [], []
    previous = date.min
    for row in data["events"]:
        kind = row.get("type") if isinstance(row, dict) else None
        if not isinstance(kind, str) or kind not in EXTRA:
            raise ValueError("事件类型无效")
        fields(row, "id type date qty " + EXTRA[kind])
        eid = identifier(row["id"])
        if eid in seen:
            raise ValueError("事件 id 重复")
        seen.add(eid)
        when = day(row["date"])
        if when < previous:
            raise ValueError("事件日期倒序")
        previous = when
        qty = number(row["qty"], quantity=True)
        for key in EXTRA[kind].split():
            identifier(row[key])

        def reject(code, available=None):
            alerts.append(dict(level="CRITICAL", id=eid, code=code, message=REASONS[code],
                               requested=units(qty), available=None if available is None else units(available)))

        if kind == "receipt":
            lot, owner = row["lot"], row["owner"]
            if lot in lots:
                raise ValueError("收货批次重复")
            lots[lot] = (owner, qty, {row["location"]: qty})
            totals.setdefault(owner, ZERO)
            continue

        if kind == "return":
            link = row["sale_id"]
            if link not in sales:
                raise ValueError("退货须引用在先销售")
            sale = sales[link]
            if sale is None:
                reject("REJECTED_SALE")
                continue
            lot, loc, rate, remaining = sale
            if qty > remaining:
                reject("EXCESS_RETURN", remaining)
                continue
            owner, _, stock = lots[lot]
            stock[loc] += qty
            # Difference of rounded outstanding balances absorbs fractional cents.
            delta = money((remaining - qty) * rate) - money(remaining * rate)
            sales[link] = (lot, loc, rate, remaining - qty)
        else:
            lot = row["lot"]
            if lot not in lots:
                raise ValueError("批次尚未收货")
            owner, _, stock = lots[lot]
            if kind == "transfer":
                src, dst = row["source"], row["target"]
                if src == dst:
                    raise ValueError("调出调入库位相同")
                available = stock.get(src, ZERO)
                if qty > available:
                    reject("OVERTRANSFER", available)
                    continue
                stock[src] -= qty
                stock[dst] = stock.get(dst, ZERO) + qty
                continue

            loc = row["location"]
            sales[eid] = None
            available = stock.get(loc, ZERO)
            dates, rates = schedules.get(owner, ([], []))
            index = bisect_right(dates, when) - 1
            if qty > available:
                reject("OVERSALE", available)
            if index < 0:
                reject("NO_PRICE")
            if qty > available or index < 0:
                continue
            rate = rates[index]
            link = eid
            sales[eid] = (lot, loc, rate, qty)
            stock[loc] -= qty
            delta = money(qty * rate)

        totals[owner] += delta
        entries.append(dict(id=eid, type=kind, date=row["date"], sale_id=link, owner=owner,
                            lot=lot, location=loc, qty=units(qty), price=format(rate.normalize(), "f"),
                            change=format(delta, "f")))

    net = dict.fromkeys(lots, ZERO)
    for sale in sales.values():
        if sale is not None:
            net[sale[0]] += sale[3]
    inventory = []
    for lot, (owner, received, stock) in lots.items():
        unsold = sum(stock.values(), ZERO)
        inventory.append(dict(owner=owner, lot=lot, received=units(received), net_sold=units(net[lot]),
                              unsold=units(unsold), difference=units(received - net[lot] - unsold),
                              locations={k: units(v) for k, v in stock.items()}))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, alerts=alerts, entries=entries,
                inventory=inventory, payable={k: format(money(v), "f") for k, v in totals.items()},
                total_payable=format(money(sum(totals.values(), ZERO)), "f"))


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["policy"], "", NOTICE, "", "## 风险提示", ""]
    for a in r["alerts"]:
        limit = "" if a["available"] is None else f"，可用 {a['available']}"
        lines.append(f"- **CRITICAL** {a['id']} {a['code']} {a['message']}，申请 {a['requested']}{limit}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 货主应付（元）", "", f"合计 {r['total_payable']} 元", ""]
    lines.extend(f"- {k}　{v}" for k, v in r["payable"].items())
    lines += ["", "## 转售与冲销", "", "|日期|事件|类型|原销售|货主|批次|库位|数量|原价|应付变动|",
              "|---|---|---|---|---|---|---|---:|---:|---:|"]
    for e in r["entries"]:
        label = "转售" if e["type"] == "sale" else "退货"
        lines.append(f"|{e['date']}|{e['id']}|{label}|{e['sale_id']}|{e['owner']}|{e['lot']}|"
                     f"{e['location']}|{e['qty']}|{e['price']}|{e['change']}|")
    lines += ["", "## 货权核销", "", "|货主|批次|收货|净售|未售|差异|库位余量|",
              "|---|---|---:|---:|---:|---:|---|"]
    for b in r["inventory"]:
        balances = "、".join(f"{k} {v}" for k, v in b["locations"].items())
        lines.append(f"|{b['owner']}|{b['lot']}|{b['received']}|{b['net_sold']}|"
                     f"{b['unsold']}|{b['difference']}|{balances}|")
    return "\n".join(lines)


def build_demo_data():
    return dict(prices=[dict(owner="O", effective="2026-01-01", price="8.125"),
                        dict(owner="O", effective="2026-02-01", price="9")],
                events=[
                    dict(id="R", type="receipt", date="2026-01-01", owner="O", lot="L", location="A", qty=10),
                    dict(id="T", type="transfer", date="2026-01-02", lot="L", source="A", target="B", qty=6),
                    dict(id="S", type="sale", date="2026-01-03", lot="L", location="B", qty=4),
                    dict(id="U", type="return", date="2026-02-01", sale_id="S", qty=1),
                    dict(id="X", type="sale", date="2026-02-02", lot="L", location="B", qty=4),
                    dict(id="Y", type="return", date="2026-02-03", sale_id="S", qty=4)])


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
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
