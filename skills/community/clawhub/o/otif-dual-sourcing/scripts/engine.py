#!/usr/bin/env python3
"""供应商齐套准交与双源分配。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "供应商齐套准交与双源分配"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作谈判辅助工具，须经专业复核，不构成最终审计结论。"
ZERO, ONE, HUNDRED = D(0), D(1), D(100)
MAX_MONEY = D("999999999999999999.99")


def fixed(x):
    return format(x.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def number(v, key, places=0, low=ZERO, high=D("999999999999999999")):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = str(v)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,6})?", token):
        raise ValueError(f"{key} 数字格式或长度错误")
    n = D(token)
    if not low <= n <= high or n != n.quantize(ONE.scaleb(-places), rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 超出范围或精度")
    return n.normalize() if n and places else abs(n).quantize(ONE, rounding=ROUND_HALF_UP)


def qty(v, key, low=ZERO):
    return number(v, key, low=low)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象须且仅须包含 {keys}")


def rows(items, key, minimum=1, maximum=10000):
    if not isinstance(items, list) or not minimum <= len(items) <= maximum:
        raise ValueError(f"{key} 数组长度应为 {minimum} 至 {maximum}")
    return items


def unique_id(row, seen):
    key = row["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[\w-]{1,64}", key):
        raise ValueError("ID 格式错误")
    if key in seen:
        raise ValueError(f"重复 ID {key}")
    seen.add(key)
    return key


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def history(orders, suppliers, cutoff):
    result = []
    order_ids, receipt_ids = set(), set()
    for order in rows(orders, "orders"):
        fields(order, "id supplier ordered due qty receipts")
        oid = unique_id(order, order_ids)
        sid = order["supplier"]
        if not isinstance(sid, str) or sid not in suppliers:
            raise ValueError("订单供应商未定义")
        start, due = day(order["ordered"]), day(order["due"])
        if not start <= due <= cutoff:
            raise ValueError("须满足下单日 ≤ 原交期 ≤ 统计日")
        target = qty(order["qty"], "qty", ONE)
        total = timely = ZERO
        previous = start
        for receipt in rows(order["receipts"], "receipts", 0):
            fields(receipt, "id date qty")
            unique_id(receipt, receipt_ids)
            received = day(receipt["date"])
            if not previous <= received <= cutoff:
                raise ValueError("收货日期倒序或不在统计区间")
            previous = received
            amount = qty(receipt["qty"], "qty", ONE)
            total += amount
            if total > target:
                raise ValueError(f"{oid} 收货量超过原订量")
            if received <= due:
                timely += amount
        lead = D((previous - start).days) if total == target else None
        result.append(dict(id=oid, supplier=sid, due=due.isoformat(), qty=target,
                           by_due=timely, received=total, otif=timely == target, lead_days=lead))
    return result


def metrics(records):
    count = D(len(records))
    hits = sum((ONE for r in records if r["otif"]), ZERO)
    leads = [r["lead_days"] for r in records if r["lead_days"] is not None]
    n = D(len(leads))
    total = sum(leads, ZERO)
    # Exact integer numerator avoids cancellation before taking the square root.
    variance_num = n * sum((x * x for x in leads), ZERO) - total * total
    return dict(orders=count, hits=hits, otif_pct=fixed(hits * HUNDRED / count) if count else None,
                completed=n, mean_days=fixed(total / n) if n else None,
                std_days=fixed(variance_num.sqrt() / n) if n else None)


def read_suppliers(items):
    seen, offers = set(), []
    for row in rows(items, "suppliers", 2, 2):
        fields(row, "id min max price")
        sid = unique_id(row, seen)
        minimum = qty(row["min"], "min")
        maximum = qty(row["max"], "max", minimum)
        offers.append(dict(id=sid, minimum=minimum, maximum=maximum,
                           price=number(row["price"], "price", 2, high=MAX_MONEY)))
    return offers


def read_scenarios(items, ids):
    seen, scenarios = set(), []
    for row in rows(items, "scenarios", 1, 100):
        fields(row, "id probability capacity")
        sid = unique_id(row, seen)
        prob = number(row["probability"], "probability", 6, high=ONE)
        caps = row["capacity"]
        if not isinstance(caps, dict) or set(caps) != set(ids):
            raise ValueError("情景产能须与两家供应商逐一对应")
        scenarios.append((sid, prob, *(qty(caps[k], "capacity") for k in ids)))
    return scenarios


def optimize(offers, demand, lot, charge, scenarios):
    a, b = offers
    lower = max(lot, a["minimum"], demand - b["maximum"])
    upper = min(demand - lot, a["maximum"], demand - b["minimum"])
    x = ((lower + lot - ONE) // lot) * lot
    if demand % lot or upper < x:
        return ZERO, None
    count = (upper - x) // lot + ONE
    if count * D(len(scenarios)) > D("1000000"):
        raise ValueError("可行方案数乘情景数超过 1000000")
    best = best_cost = None
    while x <= upper:
        y = demand - x
        purchase = x * a["price"] + y * b["price"]
        shortages = {}
        expected = ZERO
        for sid, probability, cap_a, cap_b in scenarios:
            gap = demand - min(x, cap_a) - min(y, cap_b)
            shortages[sid] = gap
            expected += probability * gap * charge
        cost = purchase + expected
        if best_cost is None or cost < best_cost:
            best_cost = cost
            best = dict(split={a["id"]: x, b["id"]: y}, shortages=shortages,
                        purchase=fixed(purchase), expected_charge=fixed(expected), total=fixed(cost))
        x += lot
    return count, best


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        fields(data, "as_of target_pct demand lot shortage_cost suppliers orders scenarios")
        cutoff = day(data["as_of"])
        threshold = number(data["target_pct"], "target_pct", 6, high=HUNDRED)
        demand = qty(data["demand"], "demand", ONE)
        lot = qty(data["lot"], "lot", ONE)
        charge = number(data["shortage_cost"], "shortage_cost", 2, high=MAX_MONEY)
        offers = read_suppliers(data["suppliers"])
        ids = [s["id"] for s in offers]
        scenarios = read_scenarios(data["scenarios"], ids)
        records = history(data["orders"], ids, cutoff)
        alerts, stats = [], {}

        def alert(level, code, message):
            alerts.append(dict(level=level, code=code, message=message))

        for sid in ids:
            m = metrics([r for r in records if r["supplier"] == sid])
            stats[sid] = m
            if not m["orders"]:
                alert("WARNING", "NO_HISTORY", f"{sid} 无到期订单")
            elif m["hits"] * HUNDRED < threshold * m["orders"]:
                alert("CRITICAL", "LOW_OTIF", f"{sid} 齐套准交率低于目标")
            if m["orders"] > m["completed"]:
                alert("WARNING", "OPEN_ORDER", f"{sid} 存在尚未齐套订单")
        count, best = None, None
        if sum((s[1] for s in scenarios), ZERO) != ONE:
            alert("CRITICAL", "PROBABILITY_CONFLICT", "情景概率合计不等于 1，暂停分配")
        else:
            count, best = optimize(offers, demand, lot, charge, scenarios)
            if best is None:
                alert("CRITICAL", "NO_SPLIT", "无满足批量与上下限的双源方案")
            elif any(p and best["shortages"][k] for k, p, *_ in scenarios):
                alert("WARNING", "SHORTAGE", "最优方案在正概率情景下仍有缺货")
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, as_of=cutoff.isoformat(),
                    target_pct=format(threshold, "f"), orders=records, overall=metrics(records),
                    suppliers=stats, feasible_count=count, best=best, alerts=alerts)


def escape_underscores(text):
    return text.replace("_", r"\_")


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"全部规则、阈值与情景参数均为{POLICY}。{NOTICE}",
             "", f"统计日 {r['as_of']}，供应商齐套准交率目标 {r['target_pct']}%。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{escape_underscores(a['message'])}"
                 for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 履约统计", "", "|范围|订单|准交齐套|OTIF %|已齐套|平均天数|总体标准差（天）|",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for key, m in [("全部订单", r["overall"]), *r["suppliers"].items()]:
        cells = [str(v) if v is not None else "—" for v in m.values()]
        lines.append("|" + "|".join([escape_underscores(key), *cells]) + "|")
    lines += ["", "## 分批收货核对", "", "|订单|供应商|原交期|原订量|到期累计|统计日累计|准交齐套|齐套天数|",
              "|---|---|---|---:|---:|---:|---|---:|"]
    for o in r["orders"]:
        lead = o["lead_days"] if o["lead_days"] is not None else "—"
        lines.append(f"|{escape_underscores(o['id'])}|{escape_underscores(o['supplier'])}|"
                     f"{o['due']}|{o['qty']}|{o['by_due']}|"
                     f"{o['received']}|{'是' if o['otif'] else '否'}|{lead}|")
    lines += ["", "## 双源分配", ""]
    if r["feasible_count"] is not None:
        lines.append(f"可行方案数 {r['feasible_count']}。")
    best = r["best"]
    if best:
        lines.extend(f"- 供应商 {escape_underscores(k)} 分配 {v}" for k, v in best["split"].items())
        lines.extend(f"- 情景 {escape_underscores(k)} 缺货 {v}" for k, v in best["shortages"].items())
        lines += ["", f"采购 {best['purchase']} 元，期望缺货费 {best['expected_charge']} 元，"
                      f"合计 **{best['total']} 元**。"]
    else:
        lines.append("未生成分配建议。")
    return "\n".join(lines)


def raw_number(token):
    if "e" in token or "E" in token or len(token) > 26:
        raise ValueError("禁止科学计数法或超长数字")
    # Keep the source spelling until schema validation, including fractional zeros.
    if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,6})?", token):
        raise ValueError("数字超出精度限制")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def decode(source):
    return json.loads(source, parse_float=raw_number, parse_int=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def build_demo_data():
    return decode("""{
  "as_of":"2026-04-10","target_pct":95,"demand":100,"lot":10,"shortage_cost":8,
  "suppliers":[{"id":"A","min":20,"max":80,"price":5},
               {"id":"B","min":20,"max":80,"price":6}],
  "orders":[
    {"id":"O1","supplier":"A","ordered":"2026-04-01","due":"2026-04-05","qty":50,
     "receipts":[{"id":"R1","date":"2026-04-03","qty":20},
                 {"id":"R2","date":"2026-04-05","qty":30}]},
    {"id":"O2","supplier":"B","ordered":"2026-04-01","due":"2026-04-05","qty":40,
     "receipts":[{"id":"R3","date":"2026-04-07","qty":40}]}
  ],
  "scenarios":[{"id":"S1","probability":0.75,"capacity":{"A":100,"B":100}},
               {"id":"S2","probability":0.25,"capacity":{"A":40,"B":50}}]
}""")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        elif args.input == Path("-"):
            data = decode(sys.stdin.read())
        else:
            data = decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        output = (json.dumps(report, default=str, ensure_ascii=False, indent=2)
                  if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(output)
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stdin.reconfigure(encoding="utf-8-sig")
    raise SystemExit(main())

