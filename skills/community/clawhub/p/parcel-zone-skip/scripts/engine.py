#!/usr/bin/env python3
"""包裹越区注入盈亏平衡。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "包裹越区注入盈亏平衡"
ZERO = D(0)
ONE = D(1)
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或调度指令。"


def number(value, field, integral=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须为十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{field} 仅接受普通十进制，整数最多30位，小数最多12位")
    n = D(token)
    if n < ZERO or (integral and n != n.to_integral_value()):
        raise ValueError(f"{field} 须为非负" + ("整数" if integral else "数"))
    return ZERO if not n else n.to_integral_value() if integral else n


def raw_number(token):
    if "e" in token or "E" in token or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法和非有限数")
    # Preserve numeric tokens separately from JSON strings, especially for zone IDs.
    if len(token) > 44 or len(token.lstrip("-").split(".")[0]) > 30:
        raise ValueError("数字过长")
    if len(token.partition(".")[2]) > 12:
        raise ValueError("小数过长")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def fields(obj, expected):
    if not isinstance(obj, dict) or obj.keys() != set(expected.split()):
        raise ValueError(f"字段须恰为 {expected}")


def read_zones(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("zones 须为非空数组")
    seen = set()
    zones = []
    for row in rows:
        fields(row, "zone_id count direct_rate injection_rate")
        key = row["zone_id"]
        if (not isinstance(key, str) or not key or key != key.strip()
                or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f
                       or c in "\u2028\u2029" or 0xd800 <= ord(c) <= 0xdfff for c in key)):
            raise ValueError("zone_id 不能为空、首尾带空白或含非法字符")
        if key in seen:
            raise ValueError("zone_id 重复")
        seen.add(key)
        count = number(row["count"], "count", True)
        unit = number(row["direct_rate"], "direct_rate") - number(
            row["injection_rate"], "injection_rate")
        zones.append((key, count, unit))
    return sorted(zones, key=lambda z: (-z[2], z[0]))


def money(n):
    rounded = n.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(rounded if rounded else abs(rounded), "f")


def plan(load, gross, capacity, fee):
    full, remainder = divmod(load, capacity)
    trucks = full + ONE if remainder else full
    cost = trucks * fee
    return dict(load=load, trucks=trucks, avoided_postage=gross,
                dispatch_cost=cost, net_savings=gross - cost)


def display(p):
    return {k: format(v, "f") if k in ("load", "trucks") else money(v)
            for k, v in p.items()}


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 110
        ctx.rounding = ROUND_HALF_UP
        fields(data, "truck_capacity dispatch_fee zones")
        capacity = number(data["truck_capacity"], "truck_capacity", True)
        if not capacity:
            raise ValueError("truck_capacity 必须大于零")
        fee = number(data["dispatch_fee"], "dispatch_fee")
        zones = read_zones(data["zones"])
        idle = plan(ZERO, ZERO, capacity, fee)
        best = None
        load = gross = ZERO
        candidates = []
        for key, count, unit in zones:
            if not count or unit <= ZERO:
                continue
            end = load + count
            first = (load // capacity + ONE) * capacity
            last = (end // capacity) * capacity
            points = {end}
            # Each successive full truck adds capacity * unit - fee in this zone.
            if first <= last:
                points.update((first, last))
            for point in sorted(points):
                p = plan(point, gross + (point - load) * unit, capacity, fee)
                candidates.append(display(p))
                if best is None or (p["net_savings"], -p["trucks"]) > (
                        best["net_savings"], -best["trucks"]):
                    best = p
            gross += count * unit
            load = end

        alerts = []
        if best is None:
            alerts.append(dict(level="WARNING", code="NO_POSITIVE_LOAD",
                               message="无正节省件量，维持直发。"))
        elif best["net_savings"] < ZERO:
            alerts.append(dict(level="CRITICAL", code="DISPATCH_LOSS",
                               message="最优非空注入方案仍亏损，建议直发。"))
        elif best["net_savings"] == ZERO:
            alerts.append(dict(level="WARNING", code="BREAK_EVEN",
                               message="最优非空注入方案恰好保本，少用车优先。"))
        chosen = best if best and best["net_savings"] > ZERO else idle
        remaining = chosen["load"]
        details = []
        for key, count, unit in zones:
            take = min(count, remaining) if unit > ZERO else ZERO
            remaining -= take
            details.append(dict(zone_id=key, count=format(count, "f"),
                                unit_savings=money(unit), potential_postage=money(unit * count),
                                selected_count=format(take, "f"), avoided_postage=money(unit * take)))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    truck_capacity=format(capacity, "f"), dispatch_fee=money(fee),
                    zones=details, candidates=candidates, recommended=display(chosen), alerts=alerts)


def build_demo_data():
    return dict(truck_capacity=1000, dispatch_fee=900, zones=[
        dict(zone_id="A", count=400, direct_rate="5.20", injection_rate="4.00"),
        dict(zone_id="B", count=800, direct_rate="4.50", injection_rate="4.00"),
        dict(zone_id="C", count=100, direct_rate="3.90", injection_rate="4.00")])


def cell(key):
    return "".join(f"&#{ord(c)};" if c.isascii() and not c.isalnum() else c for c in key)


def render_markdown(r):
    p = r["recommended"]
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             f"每车 {r['truck_capacity']} 件，每车固定费用 {r['dispatch_fee']} 元。金额按元展示，按原值比较。",
             "", "## 建议方案", "",
             f"注入 {p['load']} 件，发车 {p['trucks']} 辆，节省邮资 {p['avoided_postage']} 元，"
             f"车费 {p['dispatch_cost']} 元，净节省 {p['net_savings']} 元。", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    lines += ["", "## 分区测算", "", "|区号|件量|单件差额|全区差额|选用件量|节省邮资|",
              "|---|---:|---:|---:|---:|---:|"]
    for z in r["zones"]:
        lines.append(f"|{cell(z['zone_id'])}|{z['count']}|{z['unit_savings']}|"
                     f"{z['potential_postage']}|{z['selected_count']}|{z['avoided_postage']}|")
    lines += ["", "## 候选方案（各区首末满车点及区末）", "",
              "|累计件量|车数|节省邮资|车费|净节省|", "|---:|---:|---:|---:|---:|"]
    lines.extend("|" + "|".join(p.values()) + "|" for p in r["candidates"])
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
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=raw_number,
            parse_float=raw_number, parse_constant=raw_number, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
