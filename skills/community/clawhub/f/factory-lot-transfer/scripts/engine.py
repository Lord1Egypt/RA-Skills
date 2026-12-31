#!/usr/bin/env python3
"""工序转运批量重叠排程。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "工序转运批量重叠排程"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供排程辅助测算，不作为最终审核结论或生产指令。"
ZERO = D(0)
MAX_ROWS = D("50000")


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def number(value, field, *, units=False, allow_zero=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须是十进制数")
    token = format(value, "f") if isinstance(value, D) and value.is_finite() else str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", token):
        raise ValueError(f"{field} 须用普通十进制，整数最多30位，小数最多18位")
    n = D(token)
    if n < ZERO or (not allow_zero and not n):
        raise ValueError(f"{field} 须为非负数" if allow_zero else f"{field} 须为正数")
    if units and n != n.to_integral_value(rounding=ROUND_HALF_UP):
        raise ValueError(f"{field} 必须为整数件")
    return n.quantize(ZERO, rounding=ROUND_HALF_UP) if units else n or ZERO


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(required))


def route_from(rows):
    route = []
    seen = set()
    for row in rows:
        fields(row, ("id", "setup_hours", "unit_hours"))
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]{1,64}", key):
            raise ValueError("工位 id 须为 1 至 64 位汉字、英文字母、数字、下划线或短横线")
        if key in seen:
            raise ValueError("工位 id 重复")
        seen.add(key)
        route.append((key, number(row["setup_hours"], "setup_hours", allow_zero=True),
                      number(row["unit_hours"], "unit_hours")))
    return route


def schedule(total, size, route, budget):
    full, tail = divmod(total, size)
    count = full + D(1) if tail else full
    if count * D(len(route)) > budget:
        raise ValueError("全部方案的批次工序明细超过 50000 行")
    batches = [size] * int(full)
    if tail:
        batches.append(tail)
    available = [ZERO] * len(route)
    operations = []
    for batch, qty in enumerate(batches, 1):
        upstream = ZERO
        for index, (key, setup, unit) in enumerate(route):
            ready = max(upstream, available[index])
            gap = ready - available[index]
            charge = setup if batch == 1 else ZERO
            start = ready + charge
            run = qty * unit
            finish = start + run
            operations.append(dict(batch=batch, station_id=key, units=qty,
                                   upstream_finish=upstream, available=available[index],
                                   idle_hours=gap, setup_hours=charge, run_start=start,
                                   run_hours=run, finish=finish))
            upstream = available[index] = finish
    end = available[-1]
    return dict(transfer_size=size, full_transfers=full, remainder=tail,
                transfer_count=count, batches=batches, makespan_hours=end,
                makespan_2dp=format(end.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f"),
                operations=operations)


def calculate(data):
    with localcontext() as ctx:
        # 30 位数量 × 30 位工时整数部分，另留 18 位小数和明细累加空间。
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        fields(data, ("order_units", "transfer_sizes", "stations"), ("max_hours",))
        for field in ("transfer_sizes", "stations"):
            if not isinstance(data[field], list) or not data[field] or len(data[field]) > MAX_ROWS:
                raise ValueError(f"{field} 须为非空数组，最多 50000 项")
        total = number(data["order_units"], "order_units", units=True)
        limit = number(data["max_hours"], "max_hours") if "max_hours" in data else None
        route = route_from(data["stations"])
        plans = []
        seen = set()
        budget = MAX_ROWS
        for raw in data["transfer_sizes"]:
            size = number(raw, "transfer_sizes", units=True)
            if size in seen:
                raise ValueError("候选转运批量重复")
            seen.add(size)
            plan = schedule(total, size, route, budget)
            budget -= D(len(plan["operations"]))
            plans.append(plan)
        plans.sort(key=lambda p: (p["makespan_hours"], p["transfer_count"], p["transfer_size"]))
        alerts = []
        for rank, plan in enumerate(plans, 1):
            plan["rank"] = rank
            if limit is not None and plan["makespan_hours"] > limit:
                alerts.append(dict(level="CRITICAL", code="MAKESPAN_EXCEEDED",
                                   transfer_size=plan["transfer_size"],
                                   excess_hours=plan["makespan_hours"] - limit))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, order_units=total,
                    max_hours=limit, plans=plans, alerts=alerts)


def render_markdown(report):
    limit = report["max_hours"]
    cap = "未设置" if limit is None else plain(limit)
    lines = [f"# {TITLE}", "", NOTICE, "", f"订单 {plain(report['order_units'])} 件，"
             f"工期上限（小时）为 {cap}（{POLICY}）。", "", "## 方案排名", "",
             "|名次|批量|整批数|尾批件数|总批数|精确工期（小时）|工期（两位小数）|",
             "|---:|---:|---:|---:|---:|---:|---:|"]
    for p in report["plans"]:
        lines.append(f"|{p['rank']}|{plain(p['transfer_size'])}|{plain(p['full_transfers'])}|"
                     f"{plain(p['remainder'])}|{plain(p['transfer_count'])}|"
                     f"{plain(p['makespan_hours'])}|{p['makespan_2dp']}|")
    lines += ["", "## 工期提示", ""]
    for alert in report["alerts"]:
        lines.append(f"- **CRITICAL** 批量 {plain(alert['transfer_size'])} 超出拟议上限 "
                     f"{plain(alert['excess_hours'])} 小时。")
    if not report["alerts"]:
        lines.append("无超限提示。")
    for p in report["plans"]:
        lines += ["", f"## 批量 {plain(p['transfer_size'])} 的排程（小时）", "",
                  "|批次|工位|件数|上游完成|工位可用|空闲|准备|加工开始|加工耗时|完成|",
                  "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for row in p["operations"]:
            lines.append("|" + "|".join(plain(v) if isinstance(v, D) else str(v)
                                        for v in row.values()) + "|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def decimal_token(token):
    if "e" in token or "E" in token or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法和非有限数")
    return number(token, "JSON 数值", allow_zero=True)


def loads(text):
    return json.loads(text, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def demo():
    return dict(order_units=10, transfer_sizes=[4, 10], max_hours="7",
                stations=[dict(id="加工", setup_hours="0.5", unit_hours="0.5"),
                          dict(id="装配", setup_hours="0.25", unit_hours="0.25")])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="任一方案超限返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as error:
        print(f"[ERROR] 输入无效，{error}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=plain, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
