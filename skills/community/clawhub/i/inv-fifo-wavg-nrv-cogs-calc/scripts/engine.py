#!/usr/bin/env python3
"""逐项存货成本、库龄与跌价准备复核。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "存货计价（先进先出 FIFO / 加权平均 / LIFO）结转成本与成本与可变现净值孰低（NRV）跌价核算器"
NOTICE = ("本辅助工具不构成最终审计或纳税结论。LIFO 仅供模拟，不作为 IAS 2 / CAS 1 入账选项。"
          "应税所得差额假定仅结转成本变化，未考虑跌价扣除和其他纳税调整。")
METHODS = ("fifo", "moving", "periodic", "lifo")
ZERO = D("0")
EXTRA = {"opening": "unit_cost", "purchase": "unit_cost", "sale": "unit_price",
         "sale_return": "ref", "purchase_return": "ref"}


def money(x):
    n = x.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return abs(n) if not n else n


def fmt(x):
    return format(money(x), "f")


def number(v, whole=False):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError("要求非负十进制数")
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,2})?", str(v)):
        raise ValueError("数值最多十二位整数、两位小数")
    n = D(v)
    if n < ZERO or (whole and (not n or n != n.to_integral_value())):
        raise ValueError("金额须非负，数量和天数须为正整数")
    return abs(n.to_integral_value() if whole else n)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不匹配，必填 {required}，可选 {optional or '无'}")


def identifier(v):
    if not isinstance(v, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", v):
        raise ValueError("标识符无效")
    return v


def day(v):
    if not isinstance(v, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", v):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(v)


def ledger(rows, start, end, ids):
    if not isinstance(rows, list) or not rows:
        raise ValueError("流水须为非空数组")
    previous = date.min
    events, sources = [], {}
    balance = revenue = opening = purchases = available = ZERO
    deficit = None
    for row in rows:
        if not isinstance(row, dict) or identifier(row.get("type")) not in EXTRA:
            raise ValueError("未知流水类型")
        kind = row["type"]
        inbound = kind in ("opening", "purchase")
        fields(row, "id date type qty " + EXTRA[kind], "obsolete" if inbound else "")
        key, when, q = identifier(row["id"]), day(row["date"]), number(row["qty"], True)
        if key in ids:
            raise ValueError("流水 ID 重复")
        ids.add(key)
        if when < previous or when > end or (when < start) != (kind == "opening"):
            raise ValueError("流水逆序或期间错误")
        previous = when
        obsolete = row.get("obsolete", False)
        if type(obsolete) is not bool:
            raise ValueError("obsolete 须为布尔值")
        ref = None
        if kind.endswith("_return"):
            ref = identifier(row["ref"])
            if ref not in sources or sources[ref][0] != kind[:-7] or q > sources[ref][1]:
                raise ValueError("退回来源不符或累计超量")
            sources[ref][1] -= q
            unit = sources[ref][2]
        else:
            unit = number(row[EXTRA[kind]])
            sources[key] = [kind, q, unit]
        signed = q if inbound or kind == "sale_return" else -q
        balance += signed
        if balance < ZERO and deficit is None:
            deficit = key
        if kind.startswith("sale"):
            revenue -= signed * unit
        else:
            available += signed
            if kind == "opening":
                opening += signed * unit
            else:
                purchases += signed * unit
        events.append((key, kind, when, q, unit, ref, obsolete))
    return events, deficit, balance, opening, purchases, available, revenue


def replay(events, method, available, total, end, limit):
    # 平均法的实物库龄采用先进先出代理。原批次索引在退货后仍保留。
    lots, sales = {}, {}
    qty = pool = ZERO
    for key, kind, when, q, unit, ref, obsolete in events:
        if kind in ("opening", "purchase"):
            lots[key] = [q, unit, when, obsolete]
            qty += q
            pool += q * unit
            continue
        if kind == "sale_return":
            parts, remaining, cost = sales[ref]
            restored = money(cost * q / remaining)
            sales[ref][1] -= q
            sales[ref][2] -= restored
            pool += restored
            qty += q
            left = q
            while left:
                source, count = parts[-1]
                take = min(count, left)
                lots[source][0] += take
                left -= take
                parts[-1][1] -= take
                if not parts[-1][1]:
                    parts.pop()
            continue

        # 原采购层不足时，余量按方法顺序发出。退款与转出成本差额归入结转成本。
        parts = []
        left = q
        order = reversed(lots) if method == "lifo" else iter(lots)
        if ref:
            order = iter([ref] + [k for k in order if k != ref])
        for source in order:
            take = min(left, lots[source][0])
            if take:
                parts.append([source, take])
                lots[source][0] -= take
                left -= take
            if not left:
                break
        issued = money(pool * q / qty)
        if kind == "sale":
            sales[key] = [parts, q, issued]
        qty -= q
        pool -= issued

    layers = []
    cost = ZERO
    for key, (q, unit, when, obsolete) in lots.items():
        if not q:
            continue
        cost += q * unit
        age = D((end - when).days)
        layers.append(dict(id=key, date=when.isoformat(), qty=str(q), age_days=str(age),
                           aged=age >= limit, obsolete=obsolete, source_unit_cost=fmt(unit)))
    if method == "moving":
        cost = pool
    elif method == "periodic":
        net_sold = available - qty
        cost = total - money(total * net_sold / available) if available else ZERO
    return cost, layers


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "start end items", "method age_days materiality")
    start, end = day(data["start"]), day(data["end"])
    method = data.get("method", "fifo")
    if start > end or method not in METHODS[:-1]:
        raise ValueError("期间或入账方法无效")
    limit = number(data.get("age_days", 180), True)
    threshold = number(data.get("materiality", 0))
    if not isinstance(data["items"], list) or not data["items"]:
        raise ValueError("items 须为非空数组")
    ids, skus = set(), set()
    items, alerts = [], []
    for item in data["items"]:
        fields(item, "sku estimated_selling_price completion_costs selling_costs booked_reserve transactions")
        sku = identifier(item["sku"])
        if sku in skus:
            raise ValueError("SKU 重复")
        skus.add(sku)
        unit = (number(item["estimated_selling_price"]) - number(item["completion_costs"])
                - number(item["selling_costs"]))
        booked = number(item["booked_reserve"])
        events, deficit, qty, opening, purchases, available, revenue = ledger(
            item["transactions"], start, end, ids)
        methods = {}
        items.append(dict(sku=sku, beginning=fmt(opening), net_purchases=fmt(purchases),
                          revenue=fmt(revenue), ending_qty=str(qty), unit_nrv=fmt(unit),
                          booked_reserve=fmt(booked), methods=methods))
        if deficit:
            alerts.append(dict(sku=sku, level="CRITICAL", code="NEGATIVE_STOCK",
                               message=f"{deficit} 出现负库存，暂停该项计价"))
            continue
        total = opening + purchases
        nrv = unit * qty
        items[-1]["nrv"] = fmt(nrv)
        results = {m: replay(events, m, available, total, end, limit) for m in METHODS}
        for m, (cost, layers) in results.items():
            cogs = total - cost
            reserve = max(ZERO, cost - max(ZERO, nrv))
            gap = max(ZERO, reserve - booked)
            delta = cost - results[method][0]
            methods[m] = dict(cogs=fmt(cogs), ending_cost=fmt(cost), gross_profit=fmt(revenue - cogs),
                              gross_profit_delta=fmt(delta), taxable_income_delta=fmt(delta),
                              required_reserve=fmt(reserve), shortfall=fmt(gap),
                              material=gap > ZERO and gap >= threshold,
                              carrying_amount=fmt(cost - reserve), layers=layers)
            if m != method:
                continue
            if gap:
                alerts.append(dict(sku=sku, level="CRITICAL", code="UNDER_BOOKED",
                                   message=f"跌价准备少提 {fmt(gap)} 元"))
            elif booked > reserve:
                alerts.append(dict(sku=sku, level="WARN", code="EXCESS_RESERVE",
                                   message="已提超过测算额，请复核"))
            for layer in layers:
                for flag, label in (("aged", "库龄达到阈值"), ("obsolete", "标记陈旧")):
                    if layer[flag]:
                        alerts.append(dict(sku=sku, level="WARN", code=flag.upper(),
                                           message=f"{layer['id']} {label}"))
    return dict(start=data["start"], end=data["end"], method=method,
                policy="拟议 / PENDING_POLICY_PARAM", age_days=str(limit), materiality=fmt(threshold),
                disclaimer=NOTICE, items=items, alerts=alerts)


def build_demo_data():
    return dict(start="2026-01-01", end="2026-03-31", materiality=50, items=[
        dict(sku="A", estimated_selling_price=13, completion_costs=1, selling_costs=2,
             booked_reserve=5, transactions=[
                 dict(id="O", date="2025-04-01", type="opening", qty=20, unit_cost=10, obsolete=True),
                 dict(id="P", date="2026-01-02", type="purchase", qty=10, unit_cost=16),
                 dict(id="S", date="2026-02-01", type="sale", qty=12, unit_price=20),
                 dict(id="R", date="2026-02-02", type="sale_return", qty=2, ref="S"),
                 dict(id="B", date="2026-03-01", type="purchase", qty=5, unit_cost=14)]),
        dict(sku="B", estimated_selling_price=20, completion_costs=0, selling_costs=1,
             booked_reserve=0, transactions=[
                 dict(id="C", date="2026-02-02", type="purchase", qty=5, unit_cost=12)])])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"{r['start']} 至 {r['end']}，基准 {r['method']}，金额单位元。",
             f"库龄 {r['age_days']} 天，重要性 {r['materiality']} 元（{r['policy']}）。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['sku']} {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    for item in r["items"]:
        lines += ["", f"## {item['sku']}", "",
                  f"期初 {item['beginning']}，净采购 {item['net_purchases']}，净收入 {item['revenue']}，"
                  f"期末数量 {item['ending_qty']}，单位 NRV {item['unit_nrv']}，已提 {item['booked_reserve']}。"]
        if not item["methods"]:
            continue
        lines += ["", f"期末 NRV {item['nrv']}。平均法按先进先出跟踪实物库龄。", "",
                  "|方法|结转成本|期末成本|毛利|毛利变动|应税所得变动|应提|少提|达重要性|净额|",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for m, v in item["methods"].items():
            lines.append(f"|{m}|{v['cogs']}|{v['ending_cost']}|{v['gross_profit']}|"
                         f"{v['gross_profit_delta']}|{v['taxable_income_delta']}|{v['required_reserve']}|"
                         f"{v['shortfall']}|{'是' if v['material'] else '否'}|{v['carrying_amount']}|")
        lines += ["", "### 期末批次", ""]
        for m, v in item["methods"].items():
            for lot in v["layers"]:
                lines.append(f"- {m} {lot['id']}（{lot['date']}）数量 {lot['qty']}，原单价 "
                             f"{lot['source_unit_cost']}，库龄 {lot['age_days']} 天"
                             f"{'，达阈值' if lot['aged'] else ''}{'，陈旧' if lot['obsolete'] else ''}")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def literal(token):
    if not re.fullmatch(r"-?[0-9]{1,12}(?:\.[0-9]{1,2})?", token):
        raise ValueError("数字格式错误")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="脱敏演示")
    group.add_argument("--input", help="UTF-8 JSON（可带 BOM），仅 - 表示标准输入，./- 表示文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            # 在 Path 规范化 ./- 之前识别标准输入。
            raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
            data = json.loads(raw.removeprefix("\ufeff"), parse_int=literal, parse_float=literal,
                              parse_constant=literal, object_pairs_hook=unique)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
