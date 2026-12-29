#!/usr/bin/env python3
"""订阅变更、预付摊销和月末经常性收入复核。"""
import argparse
import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "SaaS 订阅计费按日折算（Proration）、升降配账单、递延收入摊销与 MRR 留存复算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助复算工具，不构成最终审计意见或收入确认结论。"
ZERO = D("0.00")
CENT = D("0.01")
MOVES = ("New", "Expansion", "Contraction", "Reactivation", "Churn")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    check(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
          f"字段不符，必填 {required}，可选 {optional or '无'}")


def identifier(value):
    check(isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", value),
          "标识符无效")
    return value


def numeric(v, key, places=2, signed=False, limit=D("1000000000000000")):
    check(not isinstance(v, bool) and isinstance(v, (str, int, D))
          and re.fullmatch(r"-?[0-9]{1,22}(?:\.[0-9]{1,6})?", str(v)), f"{key} 数字格式错误")
    n = D(v)
    check(n.as_tuple().exponent >= -places and abs(n) <= limit and (signed or n >= ZERO),
          f"{key} 范围或精度错误")
    return n if n else D(0)


def cents(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP) or ZERO


def stamp(value, unit="day"):
    pattern = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
    if unit == "second":
        pattern += r"T[0-9]{2}:[0-9]{2}:[0-9]{2}Z"
    check(isinstance(value, str) and re.fullmatch(pattern, value), "日期或时间格式错误")
    return datetime.fromisoformat(value.rstrip("Z"))


def month(t):
    return t.isoformat()[:7]


def months(first, last):
    current = first.replace(day=1, hour=0, minute=0, second=0)
    while month(current) <= month(last):
        yield current
        if month(current) == month(last):
            break
        current = (current + timedelta(days=31)).replace(day=1)


def duration(start, end, unit):
    delta = end - start
    days = D(delta.days)
    return days if unit == "day" else days * D(86400) + D(delta.seconds)


def portion(plan, at, unit):
    fields(plan, "start end price seats", "discount_pct")
    start, end = (stamp(plan[k], unit) for k in ("start", "end"))
    check(start <= at < end, "变更时点必须在计费周期内")
    seats = numeric(plan["seats"], "seats", 0, limit=D("1000000"))
    price = numeric(plan["price"], "price")
    discount = numeric(plan.get("discount_pct", 0), "discount_pct", 6, limit=D(100))
    remaining, total = duration(at, end, unit), duration(start, end, unit)
    amount = cents(price * seats * (D(100) - discount) * remaining / (D(100) * total))
    return dict(remaining=remaining, total=total, amount=amount)


def proration(changes, alerts):
    rows = []
    for item in changes:
        fields(item, "id unit at old new billed")
        unit = item["unit"]
        check(unit in ("day", "second"), "unit 无效")
        at = stamp(item["at"], unit)
        credit, charge = (portion(item[k], at, unit) for k in ("old", "new"))
        expected = charge["amount"] - credit["amount"]
        billed = cents(numeric(item["billed"], "billed", signed=True, limit=D("1000000000000000000000")))
        variance = billed - expected
        rows.append(dict(id=item["id"], unit=unit, at=item["at"], credit=credit, charge=charge,
                         expected=expected, billed=billed, variance=variance))
        if abs(variance) > CENT:
            alerts.append(dict(level="CRITICAL", code="INVOICE_VARIANCE", ref=item["id"]))
    return rows


def waterfall(invoices, convention, reported, alerts):
    check(isinstance(reported, dict), "reported_closing 应为对象")
    bills, revenue = defaultdict(lambda: ZERO), defaultdict(lambda: ZERO)
    schedules = []
    split_count = 0
    first = last = None
    for item in invoices:
        fields(item, "id billed_on start end amount")
        billed, start, end = (stamp(item[k]) for k in ("billed_on", "start", "end"))
        check(billed <= start < end, "预付开票日或服务区间错误")
        amount = cents(numeric(item["amount"], "amount"))
        check(amount > ZERO, "预付金额必须为正")
        bills[month(billed)] += amount
        final = end - timedelta(days=1)
        first = billed if first is None else min(first, billed)
        last = final if last is None else max(last, final)
        periods = list(months(start, final))
        split_count += len(periods)
        check(split_count <= 200000, "逐票摊销超过 200000 行")
        total = D(len(periods)) if convention == "equal_monthly" else D((end - start).days)
        allocated = elapsed = ZERO
        splits = {}
        for i, period in enumerate(periods):
            stop = periods[i+1] if i+1 < len(periods) else end
            elapsed += D(1) if convention == "equal_monthly" else D((stop - max(start, period)).days)
            # Round cumulative entitlement so even tiny invoices conserve every cent.
            target = cents(amount * elapsed / total)
            splits[month(period)] = target - allocated
            revenue[month(period)] += target - allocated
            allocated = target
        schedules.append(dict(id=item["id"], recognized=splits))

    rows = []
    balance = ZERO
    for period in months(first, last) if invoices else ():
        key = month(period)
        closing = balance + bills[key] - revenue[key]
        actual = cents(numeric(reported[key], "reported_closing")) if key in reported else None
        if actual is not None and actual != closing:
            alerts.append(dict(level="CRITICAL", code="CLOSING_CONFLICT", ref=key))
        rows.append(dict(month=key, opening=balance, billings=bills[key],
                         recognized=revenue[key], closing=closing, reported_closing=actual))
        balance = closing
    check(reported.keys() <= {r["month"] for r in rows}, "核对月份超出摊销范围")
    return schedules, rows


def movement(events):
    balances, origin = {}, {}
    base = defaultdict(lambda: ZERO)
    live = defaultdict(lambda: ZERO)
    by_month = defaultdict(list)
    previous = None
    latest = {}
    for row in events:
        fields(row, "id subscription at mrr")
        sub = identifier(row["subscription"])
        at = stamp(row["at"], "second")
        check(previous is None or previous <= at, "事件时间倒序")
        check(latest.get(sub) != at, "同一订阅事件时间重复")
        latest[sub] = previous = at
        by_month[month(at)].append(row)

    details, bridge, cohorts = [], [], []
    total = ZERO
    if not events:
        return details, bridge, cohorts
    for date in months(stamp(events[0]["at"], "second"), previous):
        key = month(date)
        opening = total
        sums = dict.fromkeys(MOVES, ZERO)
        for row in by_month[key]:
            sub = row["subscription"]
            before = balances.get(sub, ZERO)
            after = cents(numeric(row["mrr"], "mrr"))
            check(before != after, "MRR 事件没有变动")
            if sub not in origin:
                kind = "New"
                origin[sub] = key
                base[key] += after
            elif not before:
                kind = "Reactivation"
            elif not after:
                kind = "Churn"
            else:
                kind = "Expansion" if after > before else "Contraction"
            change = after - before
            balances[sub] = after
            live[origin[sub]] += change
            total += change
            sums[kind] += abs(change)
            details.append(dict(id=row["id"], subscription=sub, at=row["at"], kind=kind,
                                before=before, after=after, delta=change))
        bridge.append(dict(month=key, opening=opening, **sums, closing=total))
        check(len(cohorts) + len(base) <= 200000, "同期群矩阵超过 200000 行")
        for cohort, initial in base.items():
            cohorts.append(dict(cohort=cohort, month=key, initial=initial,
                                ending=live[cohort], retention_pct=cents(live[cohort] * D(100) / initial)))
    return details, bridge, cohorts


def calculate(data):
    fields(data, "", "changes invoices events convention reported_closing")
    convention = data.get("convention", "daily")
    check(convention in ("daily", "equal_monthly"), "摊销口径无效")
    seen = set()
    for name in ("changes", "invoices", "events"):
        rows = data.get(name, [])
        check(isinstance(rows, list), f"{name} 须为数组")
        for row in rows:
            check(isinstance(row, dict) and "id" in row, "记录缺少 id")
            uid = identifier(row["id"])
            check(uid not in seen, "记录 id 重复")
            seen.add(uid)
    check(seen, "至少提供一条记录")
    alerts = []
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        changes = proration(data.get("changes", []), alerts)
        schedules, deferred = waterfall(data.get("invoices", []), convention,
                                        data.get("reported_closing", {}), alerts)
        details, bridge, cohorts = movement(data.get("events", []))
    return dict(policy=POLICY, disclaimer=NOTICE, tolerance=CENT, convention=convention,
                changes=changes, schedules=schedules, deferred=deferred,
                events=details, mrr=bridge, cohorts=cohorts, alerts=alerts)


def demo():
    old = dict(start="2024-01-01", end="2025-01-01", price=1200, seats=1)
    new = dict(start="2024-07-01", end="2024-08-01", price=100, seats=2, discount_pct=10)
    switch = dict(id="C1", unit="day", at=new["start"], old=old, new=new, billed="-423.28")
    return dict(changes=[switch, dict(switch, id="C2", billed="-422.00")],
                invoices=[dict(id="I1", billed_on="2024-01-01", start="2024-01-01",
                               end="2024-04-01", amount=910)],
                events=[dict(id=f"E{i}", subscription="S1", at=f"2024-0{i}-01T00:00:00Z", mrr=v)
                        for i, v in enumerate((100, 180, 90, 0, 100), 1)])


def display(v):
    return format(v, "f") if isinstance(v, D) else str(v) if v is not None else "—"


def markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"{POLICY}，摊销 {r['convention']}，账单绝对差额超过 {CENT} 元告警。", "",
             "## 核对结果", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['ref']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("未发现核对差异超限。")

    def table(title, labels, rows):
        lines.extend(["", "## " + title, "", "|" + labels + "|",
                      "|" + "---|" * (labels.count("|") + 1)])
        lines.extend("|" + "|".join(display(x) for x in row) + "|" for row in rows)

    table("账单折算（元）", "编号|单位|时点|旧剩余/总量|抵扣|新剩余/总量|新增|应计|实计|差额",
          ([c["id"], c["unit"], c["at"],
            f"{c['credit']['remaining']}/{c['credit']['total']}", c["credit"]["amount"],
            f"{c['charge']['remaining']}/{c['charge']['total']}", c["charge"]["amount"],
            c["expected"], c["billed"], c["variance"]] for c in r["changes"]))
    table("逐票摊销", "发票|月份|确认收入",
          ([s["id"], m, v] for s in r["schedules"] for m, v in s["recognized"].items()))
    for key, title, labels in (
        ("deferred", "递延收入", "月份|期初|开票|确认|期末|账载期末"),
        ("events", "MRR 事件", "编号|订阅|时点|分类|变更前|变更后|变动"),
        ("mrr", "MRR 月度变动", "月份|期初|新增|扩张|收缩|恢复|流失|期末"),
        ("cohorts", "同期群留存", "首购月|观察月|首购额|月末额|留存率（%）")):
        table(title, labels, (row.values() for row in r[key]))
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "JSON 键重复")
    return obj


def decimal_token(token):
    check("e" not in token.lower() and token not in ("NaN", "Infinity", "-Infinity"),
          "仅接受普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_float=decimal_token, parse_constant=decimal_token)
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, default=display, allow_nan=False, indent=2)
              if args.format == "json" else markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
