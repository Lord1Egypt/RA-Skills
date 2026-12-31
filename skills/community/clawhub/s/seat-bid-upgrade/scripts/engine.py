#!/usr/bin/env python3
"""客舱升舱竞价连锁分配。"""

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "客舱升舱竞价连锁分配"
POLICY = "净出价须大于零（拟议 / PENDING_POLICY_PARAM）"
NOTICE = "仅供辅助测算，非最终审计结论或实际升舱指令。"
ZERO = D("0")
ONE = D("1")


def parse_number(token):
    if "e" in token or "E" in token or len(token) > 40:
        raise ValueError("禁止科学计数法或超长数字")
    value = D(token)
    if not value.is_finite():
        raise ValueError("禁止非有限数字")
    return value


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def loads(raw):
    return json.loads(raw, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def fields(row, names):
    if not isinstance(row, dict) or set(row) != set(names.split()):
        raise ValueError(f"对象字段必须恰为 {names}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", value):
        raise ValueError("匿名键和舱位代码仅限 1 至 32 位 ASCII 字母、数字、下划线或短横线")
    return value


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须是十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{field} 精度或格式无效")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{field} 最多 24 位整数和 12 位小数")
    n = D(token)
    if n < ZERO or (field == "vacancies" and n != n.to_integral_value()):
        raise ValueError(f"{field} 不得为负，空位须为整数")
    return n or ZERO


def money(value):
    rounded = value.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(rounded.copy_abs() if not rounded else rounded, "f")


def validate(data):
    fields(data, "cabins bids")
    cabins, bids = data["cabins"], data["bids"]
    if not isinstance(cabins, list) or len(cabins) < 2 or not isinstance(bids, list):
        raise ValueError("cabins 至少含两舱，bids 必须是数组")
    seats = {}
    for row in cabins:
        fields(row, "id vacancies")
        key = identifier(row["id"])
        if key in seats:
            raise ValueError("舱位代码重复")
        seats[key] = number(row["vacancies"], "vacancies")
    rank = {key: i for i, key in enumerate(seats)}
    records = []
    counts = Counter()
    for row in bids:
        fields(row, "key origin destination bid cost")
        key, src, dst = (identifier(row[k]) for k in ("key", "origin", "destination"))
        if src not in rank or dst not in rank or rank[src] >= rank[dst]:
            raise ValueError("须从已知低舱升至已知高舱")
        bid, cost = number(row["bid"], "bid"), number(row["cost"], "cost")
        records.append((key, src, dst, bid, cost))
        counts[key] += 1
    groups = defaultdict(list)
    alerts = []
    for key, src, dst, bid, cost in sorted(records):
        codes = []
        if counts[key] > 1:
            codes.append("DUPLICATE_PASSENGER")
        if rank[dst] != rank[src] + 1:
            codes.append("SKIPPED_CABIN")
        for code in codes:
            alerts.append(dict(level="CRITICAL", code=code, key=key, origin=src, destination=dst))
        if not codes:
            groups[dst].append((bid - cost, key, bid, cost))
    return seats, groups, alerts


def calculate(data):
    with localcontext() as ctx:
        # 输入最多 36 位有效数字，额外保留汇总进位空间。
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        seats, groups, alerts = validate(data)
        initial = seats.copy()
        routes = []
        gross = costs = proceeds = displayed = ZERO
        order = list(seats)
        for dst, src in zip(reversed(order), reversed(order[:-1])):
            available = seats[dst]
            decisions = []
            subtotal = ZERO
            for net, key, bid, cost in sorted(groups[dst], key=lambda x: (-x[0], x[1])):
                if net <= ZERO:
                    status = "NON_POSITIVE"
                elif not seats[dst]:
                    status = "NO_VACANCY"
                else:
                    status = "ACCEPTED"
                    seats[dst] -= ONE
                    seats[src] += ONE
                    gross += bid
                    costs += cost
                    subtotal += net
                decisions.append(dict(key=key, bid=money(bid), cost=money(cost),
                                      net=money(net), status=status))
            proceeds += subtotal
            displayed += D(money(subtotal))
            routes.append(dict(origin=src, destination=dst, available=int(available),
                               released=int(available - seats[dst]), remaining=int(seats[dst]),
                               proceeds=money(subtotal), decisions=decisions))
        if gross - costs != proceeds or sum(initial.values(), ZERO) != sum(seats.values(), ZERO):
            raise ValueError("座位或净收益核对失败")
        totals = dict(gross=money(gross), cost=money(costs), proceeds=money(proceeds),
                      rounding_delta=money(D(money(proceeds)) - D(money(gross)) + D(money(costs))),
                      route_delta=money(D(money(proceeds)) - displayed))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, alerts=alerts, routes=routes,
                    final_vacancies={k: int(v) for k, v in seats.items()}, totals=totals)


def demo():
    return dict(cabins=[dict(id=c, vacancies=v) for c, v in zip("YJF", (3, 0, 1))],
                bids=[dict(key=k, origin=s, destination=d, bid=b, cost=c)
                      for k, s, d, b, c in [
                          ("K1", "J", "F", 900, 120), ("K2", "Y", "J", 450, 50),
                          ("K3", "Y", "J", 420, 20), ("K4", "Y", "J", 80, 80),
                          ("K5", "Y", "F", 950, 100), ("K6", "J", "F", 910, 20),
                          ("K6", "Y", "J", 510, 10)]])


def markdown(report):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "", "## 已排除的出价", ""]
    reasons = {"SKIPPED_CABIN": "跨舱", "DUPLICATE_PASSENGER": "乘客重复"}
    for a in report["alerts"]:
        lines.append(f"- **CRITICAL** {reasons[a['code']]} `{a['key']}` "
                     f"`{a['origin']}` → `{a['destination']}`")
    if not report["alerts"]:
        lines.append("无。")
    labels = {"ACCEPTED": "录取", "NO_VACANCY": "空位已满", "NON_POSITIVE": "净额非正"}
    for r in report["routes"]:
        lines += ["", f"## `{r['origin']}` → `{r['destination']}`", "",
                  f"可用 {r['available']} 席，录取并释放原舱 {r['released']} 席，"
                  f"目标舱剩余 {r['remaining']} 席。增量净收益 {r['proceeds']} 元。", "",
                  "|匿名键|出价|置换成本|净额|结果|", "|---|---:|---:|---:|---|"]
        for d in r["decisions"]:
            lines.append(f"|`{d['key']}`|{d['bid']}|{d['cost']}|{d['net']}|{labels[d['status']]}|")
    t = report["totals"]
    lines += ["", "## 收益核对（元）", "",
              f"录取出价 {t['gross']} − 成本 {t['cost']} + 舍入差额 {t['rounding_delta']} "
              f"= 增量净收益 {t['proceeds']}。分段合计需加 {t['route_delta']}。",
              "", "最终空位为 " + "、".join(f"`{k}` {v} 席" for k, v in report["final_vacancies"].items())]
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
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
