#!/usr/bin/env python3
"""循环取货路径与时间窗优化。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "循环取货路径与时间窗优化"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作调度辅助工具，不构成最终审计结论或发车指令。"
DEPOT = "DEPOT"
ZERO = Decimal("0")
DEMO = {
    "depot_start": 480, "capacity": 12,
    "pickups": [
        {"id": "A", "open": 490, "close": 500, "load": 5, "service": 8},
        {"id": "B", "open": 485, "close": 500, "load": 7, "service": 8},
    ],
    "travel_minutes": {
        "DEPOT": {"A": 8, "B": 10},
        "A": {"DEPOT": 8, "B": 12},
        "B": {"DEPOT": 10, "A": 12},
    },
}


def number(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{field} 必须为十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:[.][0-9]{1,30})?", raw):
        raise ValueError(f"{field} 要求普通十进制，整数和小数部分各最多 30 位")
    n = Decimal(raw)
    if n < ZERO:
        raise ValueError(f"{field} 不能为负")
    return n if n else ZERO


class NumericToken(str):
    """Keep numeric spelling distinct from JSON string IDs."""


def numeric_token(raw):
    if "e" in raw or "E" in raw or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("不支持指数或非有限数")
    number(raw, "JSON 数值")
    return NumericToken(raw)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON 对象含重复键")
        result[key] = value
    return result


def read_input(path):
    return json.loads(Path(path).read_text(encoding="utf-8"),
                      parse_int=numeric_token, parse_float=numeric_token, parse_constant=numeric_token,
                      object_pairs_hook=unique_object)


def fields(obj, expected, label):
    if not isinstance(obj, dict) or obj.keys() != set(expected):
        raise ValueError(f"{label} 字段缺失或多余")


def validate(data):
    fields(data, ("depot_start", "capacity", "pickups", "travel_minutes"), "输入")
    start = number(data["depot_start"], "depot_start")
    capacity = number(data["capacity"], "capacity")
    if not capacity:
        raise ValueError("capacity 必须为正")
    rows = data["pickups"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 9:
        raise ValueError("pickups 须为含 1 至 9 个取货点的数组")
    stops = {}
    for row in rows:
        fields(row, ("id", "open", "close", "load", "service"), "取货点")
        key = row["id"]
        if (type(key) is not str or not key or key.strip() != key
                or re.search(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff]", key)):
            raise ValueError("id 要求非空字符串，禁止首尾空白、控制符和无效字符")
        if key == DEPOT or key in stops:
            raise ValueError("id 重复或占用 DEPOT")
        opening, closing, load, service = (
            number(row[k], k) for k in ("open", "close", "load", "service"))
        if opening > closing:
            raise ValueError("open 不得晚于 close")
        stops[key] = (opening, closing, load, service)
    matrix = data["travel_minutes"]
    nodes = set(stops) | {DEPOT}
    fields(matrix, nodes, "travel_minutes 起点")
    travel = {}
    for source in sorted(nodes):
        row = matrix[source]
        fields(row, nodes - {source}, "travel_minutes 终点")
        travel[source] = {k: number(v, "travel_minutes") for k, v in row.items()}
    return start, capacity, stops, travel


def plain(value):
    raw = format(value, "f")
    return raw.rstrip("0").rstrip(".") if "." in raw else raw


def calculate(data):
    with localcontext() as ctx:
        # At most 20 terms, each with at most 30 integer and 30 fractional digits.
        ctx.prec = 70
        ctx.rounding = ROUND_HALF_UP
        start, capacity, stops, travel = validate(data)
        total = sum((s[2] for s in stops.values()), ZERO)
        result = dict(policy=POLICY, disclaimer=NOTICE, depot_start=plain(start),
                      capacity=plain(capacity), total_load=plain(total),
                      status="infeasible", level="CRITICAL", reason="CAPACITY",
                      route=[], return_time=None, schedule=[])
        # No unloading en route. All prefixes fit iff the final load fits.
        if total > capacity:
            return result

        best = None
        path = []

        def visit(source, now, remaining):
            nonlocal best
            if not remaining:
                candidate = (now + travel[source][DEPOT], tuple(path))
                if best is None or candidate < best:
                    best = candidate
                return
            for key in remaining:
                opening, closing, _, service = stops[key]
                begin = max(now + travel[source][key], opening)
                if begin > closing:
                    continue
                path.append(key)
                visit(key, begin + service, tuple(k for k in remaining if k != key))
                path.pop()

        visit(DEPOT, start, tuple(sorted(stops)))
        if best is None:
            result["reason"] = "TIME_WINDOW"
            return result

        finish, route = best
        result.update(status="optimal", level="OK", reason=None,
                      route=list(route), return_time=plain(finish))
        source, now, carried = DEPOT, start, ZERO
        for key in route:
            opening, closing, load, service = stops[key]
            arrival = now + travel[source][key]
            begin = max(arrival, opening)
            now = begin + service
            carried += load
            result["schedule"].append(dict(
                id=key, arrival=plain(arrival), open=plain(opening), close=plain(closing),
                wait=plain(begin - arrival), start=plain(begin), departure=plain(now),
                cumulative_load=plain(carried)))
            source = key
        return result


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"容量、时间窗及调度参数均为{r['policy']}。时间单位为分钟。", "",
             f"出发时刻 {r['depot_start']}，总取货量 {r['total_load']}，容量 {r['capacity']}。", ""]
    if r["level"] == "CRITICAL":
        reason = ("总取货量超过容量" if r["reason"] == "CAPACITY"
                  else "所有访问顺序均有站点无法按时开始服务")
        lines.append(f"## CRITICAL 无可行路径（{r['reason']}）\n\n{reason}。")
    else:
        lines += [f"## 最早回仓时刻 {r['return_time']}", "",
                  "|取货顺序（ID）|到达|开窗|关窗|等待|开始|离开|累计载荷|",
                  "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for row in r["schedule"]:
            label = "".join(c if c.isalnum() or c in " -." else f"&#{ord(c)};" for c in row["id"])
            cells = [row[k] for k in ("arrival", "open", "close", "wait", "start",
                                      "departure", "cumulative_load")]
            lines.append("|" + "|".join([label, *cells]) + "|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "参数错误，请用 --help 查看用法。\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", metavar="PATH")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = calculate(DEMO if args.demo else read_input(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print("输入错误：", exc, file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
