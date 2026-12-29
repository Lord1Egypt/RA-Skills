#!/usr/bin/env python3
"""双区逐小时经济调度与联络线拥塞成本测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "双区电力调度与联络线拥塞测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成实际调度指令或最终审计结论。"
ZERO = D("0")
ONE = D("1")


def parse_number(token):
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,40})?", token):
        raise ValueError("仅接受普通十进制数，整数和小数部分各最多 40 位")
    return D(token)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为数值")
    n = parse_number(str(value)) if not isinstance(value, D) else value
    if not n.is_finite() or n < ZERO or n.adjusted() >= 40 or n.as_tuple().exponent < -40:
        raise ValueError(f"{key} 须为有效非负十进制数")
    if not n:
        return ZERO
    if key == "marginal_cost":
        return n
    if n != n.to_integral_value():
        raise ValueError(f"{key} 须为整数")
    return n.quantize(ONE, rounding=ROUND_HALF_UP)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段须恰为 {names}")


def validate(data):
    fields(data, "tie_limit_mw generators hours")
    limit = number(data["tie_limit_mw"], "tie_limit_mw")
    for key in ("generators", "hours"):
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f"{key} 须为非空数组")
    ids = set()
    blocks = []
    for row in data["generators"]:
        fields(row, "id zone capacity_mw marginal_cost")
        name = row["id"]
        if (not isinstance(name, str) or not name or name.strip() != name
                or not name.isprintable() or name in ids):
            raise ValueError("机组 ID 须为唯一可打印字符串，非空且无首尾空白")
        ids.add(name)
        if row["zone"] not in ("A", "B"):
            raise ValueError("zone 仅限 A 或 B")
        blocks.append((number(row["marginal_cost"], "marginal_cost"), name,
                       number(row["capacity_mw"], "capacity_mw"), row["zone"]))
    hours = []
    for row in data["hours"]:
        fields(row, "hour load_a_mw load_b_mw")
        hour = number(row["hour"], "hour")
        if hours and hour <= hours[-1][0]:
            raise ValueError("hour 须严格递增")
        hours.append((hour, number(row["load_a_mw"], "load_a_mw"),
                      number(row["load_b_mw"], "load_b_mw")))
    return limit, sorted(blocks), hours


def dispatch(blocks, demand):
    cost = ZERO
    output = {}
    for price, name, capacity, _ in blocks:
        if not demand:
            break
        mw = min(demand, capacity)
        if mw:
            output[name] = str(mw)
            cost += price * mw
            demand -= mw
    if demand:
        raise ValueError("可行区间与机组容量不一致")
    return cost, output


def money(value):
    return str(value.quantize(D("0.01"), rounding=ROUND_HALF_UP))


def solve(hour, a, b, limit, blocks, zones, capacities):
    row = dict(hour=str(hour), load_a_mw=str(a), load_b_mw=str(b),
               status="CRITICAL", reason="TOTAL_SHORTAGE", flow_mw=None,
               dispatch_mw=None, minimum_cost=None, unconstrained_cost=None,
               congestion_cost=None)
    ca, cb = capacities
    if a + b > ca + cb:
        return row
    baseline, _ = dispatch(blocks, a + b)
    row["unconstrained_cost"] = money(baseline)
    # 由 0 ≤ A+f ≤ ca 和 0 ≤ B-f ≤ cb 直接剔除不可行的两端。
    flow = max(-limit, -a, b - cb)
    upper = min(limit, b, ca - a)
    if flow > upper:
        row["reason"] = "TIE_SHORTAGE"
        return row
    best = None
    while flow <= upper:
        cost_a, out_a = dispatch(zones["A"], a + flow)
        cost_b, out_b = dispatch(zones["B"], b - flow)
        total = cost_a + cost_b
        if best is None or total < best:
            best = total
            row.update(flow_mw=str(flow or ZERO), dispatch_mw=out_a | out_b)
        flow += ONE
    extra = best - baseline
    row.update(status="WARNING" if extra else "OK",
               reason="CONGESTION" if extra else "NONE",
               minimum_cost=money(best), congestion_cost=money(extra))
    return row


def calculate(data):
    with localcontext() as ctx:
        # 40 位功率 × (40+40) 位单价，另留合计和进位空间。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        limit, blocks, hours = validate(data)
        zones = {z: [g for g in blocks if g[3] == z] for z in ("A", "B")}
        capacities = tuple(sum((g[2] for g in zones[z]), ZERO) for z in ("A", "B"))
        rows = [solve(h, a, b, limit, blocks, zones, capacities) for h, a, b in hours]
        return dict(policy=POLICY, disclaimer=NOTICE, tie_limit_mw=str(limit), hours=rows)


def build_demo_data():
    return dict(tie_limit_mw=20, generators=[
        dict(id="A1", zone="A", capacity_mw=80, marginal_cost="220.50"),
        dict(id="B1", zone="B", capacity_mw=50, marginal_cost=310)],
        hours=[dict(hour=8, load_a_mw=60, load_b_mw=15),
               dict(hour=9, load_a_mw=40, load_b_mw=60),
               dict(hour=10, load_a_mw=40, load_b_mw=75),
               dict(hour=11, load_a_mw=70, load_b_mw=65)])


def render_markdown(report):
    labels = dict(NONE="无增支", CONGESTION="拥塞增支", TIE_SHORTAGE="联络线受限，不可行",
                  TOTAL_SHORTAGE="总容量不足，不可行")
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"联络线限额 {report['tie_limit_mw']} MW（{report['policy']}），正向为 A 至 B。金额单位为元。",
             "", "## 逐小时结果", "",
             "|时序|A 负荷 MW|B 负荷 MW|潮流 MW|最低成本|无约束成本|拥塞成本|状态|原因|",
             "|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    for row in report["hours"]:
        cells = [row[k] or "—" for k in ("hour", "load_a_mw", "load_b_mw", "flow_mw",
                                        "minimum_cost", "unconstrained_cost", "congestion_cost", "status")]
        lines.append("|" + "|".join(cells + [labels[row["reason"]]]) + "|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="不可行时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=parse_number,
            parse_float=parse_number, parse_constant=parse_number, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(r["status"] == "CRITICAL" for r in report["hours"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
