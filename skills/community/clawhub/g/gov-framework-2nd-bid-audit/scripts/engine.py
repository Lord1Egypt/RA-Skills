#!/usr/bin/env python3
"""单包、单品、封闭式框架协议辅助预审。"""

import argparse
import json
import re
import sys
from bisect import bisect_right
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "政府采购框架协议二阶段竞价、入围淘汰率、最高限制单价与量价联动合规审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供封闭式框架协议辅助预审，不构成最终审计或法律意见。请核对征集文件和适用规则。"
MODES = {"direct": "直接选定", "bid": "二次竞价", "rotation": "顺序轮候"}
ZERO, HUNDRED = D("0"), D("100")
DECIMAL_PATTERN = re.compile(r"-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,6})?")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def rows(obj, key):
    items = obj[key]
    if not isinstance(items, list) or len(items) > 10000:
        raise ValueError(f"{key} 须为不超过 10000 项的数组")
    return items


def number(value, key, places=2, minimum=ZERO, maximum=D("999999999999")):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, str) and not DECIMAL_PATTERN.fullmatch(value):
        raise ValueError(f"{key} 格式错误")
    n = D(value)
    if not n.is_finite() or not minimum <= n <= maximum or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 超出范围或精度")
    return n if n else ZERO


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Z][A-Z0-9_-]{0,31}", value):
        raise ValueError("标识须为大写字母开头的脱敏代号")
    return value


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期应为 YYYY-MM-DD")
    return date.fromisoformat(value)


def fixed(n):
    return format(n, "f") if n else "0"


def rounded(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def audit(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return _audit(data)


def _audit(data):
    fields(data, "start end eligible ceiling budget threshold suppliers orders",
           "min_elimination_pct min_shortlisted concentration_pct tiers")
    start, end = day(data["start"]), day(data["end"])
    if start > end:
        raise ValueError("协议日期倒置")
    eligible = number(data["eligible"], "eligible", 0, D(1))
    ceiling, budget, threshold = (
        number(data[k], k, 2, D("0.01")) for k in ("ceiling", "budget", "threshold"))
    floor = number(data.get("min_elimination_pct", 20), "min_elimination_pct", 6, D(20), HUNDRED)
    minimum = number(data.get("min_shortlisted", 2), "min_shortlisted", 0, D(2), D(10000))
    limit = number(data.get("concentration_pct", 70), "concentration_pct", 6, ZERO, HUNDRED)
    tiers = []
    for row in rows({"tiers": data.get("tiers", [])}, "tiers"):
        fields(row, "qty discount_pct")
        qty = number(row["qty"], "qty", 0, D(1))
        discount = number(row["discount_pct"], "discount_pct", 6, D("0.000001"), HUNDRED)
        if tiers and (qty <= tiers[-1][0] or discount <= tiers[-1][1]):
            raise ValueError("阶梯起量和折扣减让率须分别严格递增")
        tiers.append((qty, discount))

    alerts = []

    def flag(code, ref, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, ref=ref, message=message))

    prices = {}
    for row in rows(data, "suppliers"):
        fields(row, "id price")
        sid = identifier(row["id"])
        if sid in prices:
            raise ValueError("入围供应商重复")
        prices[sid] = number(row["price"], "price")
        if prices[sid] > ceiling:
            flag("CEILING", sid, "协议单价超过最高限制单价")
    count = D(len(prices))
    if count > eligible:
        raise ValueError("入围数超过有效响应数")
    eliminated = eligible - count
    if eliminated * HUNDRED < eligible * floor:
        flag("ELIMINATION", "STAGE1", "淘汰率低于下限")
    if count < minimum:
        flag("SHORTLIST", "STAGE1", "入围数量低于拟议下限")
    if eligible < D(2):
        flag("ELIGIBLE", "STAGE1", "有效响应不足两家")

    totals = dict.fromkeys(prices, ZERO)
    groups = {}
    orders = []
    seen = set()
    previous = start
    spent = ZERO
    for row in rows(data, "orders"):
        fields(row, "id date supplier mode demand qty price")
        oid, sid, demand = map(identifier, (row["id"], row["supplier"], row["demand"]))
        if oid in seen or sid not in prices:
            raise ValueError("订单重复或供应商未入围")
        seen.add(oid)
        current = day(row["date"])
        if not previous <= current <= end:
            raise ValueError("订单日期逆序或超出协议期")
        previous = current
        mode = row["mode"]
        if not isinstance(mode, str) or mode not in MODES:
            raise ValueError("成交方式无效")
        qty = number(row["qty"], "qty", 0, D(1))
        price = number(row["price"], "price")
        index = bisect_right(tiers, qty, key=lambda tier: tier[0])
        discount = tiers[index - 1][1] if index else ZERO
        cap = rounded(prices[sid] * (HUNDRED - discount) / HUNDRED)
        if price > prices[sid]:
            flag("AGREEMENT", oid, "成交单价超过协议价")
        if discount and price > cap:
            flag("TIER", oid, "成交单价超过量价联动上限")
        amount = price * qty
        if spent <= budget < spent + amount:
            flag("BUDGET", oid, "累计成交额首次超过授权预算")
        spent += amount
        totals[sid] += amount
        if mode != "bid" and amount > ZERO:
            if amount >= threshold:
                flag("BID_REQUIRED", oid,
                     f"单笔金额 {fixed(amount)} 元达到拟议竞价门槛 {fixed(threshold)} 元，未采用二次竞价")
            else:
                groups.setdefault(demand, []).append((oid, amount))
        orders.append(dict(id=oid, date=row["date"], supplier=sid, mode=mode, demand=demand,
                           qty=qty, price=price,
                           discount_pct=discount, cap=cap, amount=amount, cumulative=spent))

    for demand, parts in groups.items():
        subtotal = sum((amount for _, amount in parts), ZERO)
        if len(parts) >= 2 and subtotal >= threshold:
            ids = "、".join(oid for oid, _ in parts)
            flag("SPLIT", demand, f"同需求非竞价小单 {ids} 合计 {fixed(subtotal)} 元，复核拆单", "WARNING")
    suppliers = []
    for sid, amount in totals.items():
        share = rounded(amount * HUNDRED / spent) if spent else None
        if amount * HUNDRED > spent * limit:
            flag("CONCENTRATION", sid, "成交金额占比超过集中度指引", "WARNING")
        suppliers.append(dict(id=sid, price=prices[sid], amount=amount, share_pct=share))
    params = dict(ceiling=ceiling, budget=budget, threshold=threshold, min_elimination_pct=floor,
                  min_shortlisted=minimum, concentration_pct=limit,
                  tiers=[dict(qty=q, discount_pct=p) for q, p in tiers])
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, parameters=params,
                start=data["start"], end=data["end"], eligible=eligible, shortlisted=count,
                eliminated=eliminated, elimination_pct=rounded(eliminated * HUNDRED / eligible),
                spent=spent, remaining=budget-spent, suppliers=suppliers, orders=orders, alerts=alerts)


def display(value):
    if isinstance(value, D):
        return fixed(value)
    if isinstance(value, list):
        return [display(item) for item in value]
    if isinstance(value, dict):
        return {key: display(item) for key, item in value.items()}
    return value


def md_text(value):
    return value.replace("_", r"\_")


def markdown(r):
    p = r["parameters"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"参数均为{POLICY}，金额单位为元。",
             f"协议期 {r['start']} 至 {r['end']}，最高限制单价 {p['ceiling']}，"
             f"竞价门槛 {p['threshold']}，集中度上限 {p['concentration_pct']}%。",
             "", "## 审计提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} · {md_text(a['ref'])}　{md_text(a['message'])}"
                 for a in r["alerts"])
    if not r["alerts"]:
        lines.append("未触发预警。")
    lines += ["", "## 第一阶段与分配情况", "",
              f"有效 {r['eligible']} 家，入围 {r['shortlisted']} 家（下限 {p['min_shortlisted']}），"
              f"淘汰 {r['eliminated']} 家，淘汰率 {r['elimination_pct']}%（下限 {p['min_elimination_pct']}%）。",
              "", "|供应商|协议价|成交额|占比|", "|---|---:|---:|---:|"]
    for s in r["suppliers"]:
        share = "无成交额" if s["share_pct"] is None else s["share_pct"] + "%"
        lines.append(f"|{md_text(s['id'])}|{s['price']}|{s['amount']}|{share}|")
    lines += ["", "## 量价联动阶梯", ""]
    if p["tiers"]:
        lines += ["|起量|减让率|", "|---:|---:|"]
        for tier in p["tiers"]:
            lines.append(f"|{tier['qty']}|{tier['discount_pct']}%|")
    else:
        lines.append("未配置阶梯。")
    lines += ["", "## 第二阶段", "",
              f"预算 {p['budget']}，累计 {r['spent']}，余额 {r['remaining']}。", "",
              "|订单|日期|需求|供应商|方式|数量|减让%|限价|成交价|金额|累计|",
              "|---|---|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for o in r["orders"]:
        lines.append(f"|{md_text(o['id'])}|{o['date']}|{md_text(o['demand'])}|"
                     f"{md_text(o['supplier'])}|{MODES[o['mode']]}|"
                     f"{o['qty']}|{o['discount_pct']}|{o['cap']}|{o['price']}|{o['amount']}|{o['cumulative']}|")
    return "\n".join(lines)


def demo():
    return dict(start="2026-01-01", end="2026-12-31", eligible=5, ceiling=100,
                budget=1500, threshold=800, tiers=[dict(qty=10, discount_pct=5)],
                suppliers=[dict(id="A", price=100), dict(id="B", price=95)],
                orders=[dict(id="O1", date="2026-02-01", supplier="A", mode="direct",
                             demand="X", qty=5, price=100),
                        dict(id="O2", date="2026-02-02", supplier="B", mode="rotation",
                             demand="X", qty=4, price=95),
                        dict(id="O3", date="2026-03-01", supplier="A", mode="bid",
                             demand="Y", qty=10, price=101)])


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def literal(token):
    if not DECIMAL_PATTERN.fullmatch(token):
        raise ValueError("仅接受有限普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path)
    source.add_argument("--demo", action="store_true")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=literal, parse_float=literal,
            parse_constant=literal, object_pairs_hook=unique)
        report = display(audit(data))
        print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
