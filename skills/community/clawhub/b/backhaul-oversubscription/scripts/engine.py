#!/usr/bin/env python3
"""基站回传汇聚与超售测算。"""
import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "基站回传汇聚与超售测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作离线辅助测算，须由专业人员复核，不作为最终审计结论。"
ZERO = D(0)


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"字段须恰为 {keys}")


def number(value, key, places=6, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,6})?", raw):
        raise ValueError(f"{key} 数字格式或精度无效")
    n = D(raw)
    if n < ZERO or (positive and not n) or -n.as_tuple().exponent > places:
        raise ValueError(f"{key} 数值或小数位无效")
    return n or ZERO


def fmt(n):
    raw = format(n, "f")
    return raw.rstrip("0").rstrip(".") if "." in raw else raw


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", value):
        raise ValueError("标识符格式无效")
    return value


def rows(items, keys, empty=False):
    if not isinstance(items, list) or (not empty and not items):
        raise ValueError(f"记录数组无效，字段 {keys}")
    seen = set()
    for row in items:
        fields(row, keys)
        key = identifier(row["id"])
        if key in seen:
            raise ValueError(f"重复标识符 {key}")
        seen.add(key)
        yield key, row


def route(path, circuits):
    if not isinstance(path, list) or not path:
        raise ValueError("路径须为非空数组")
    seen = set()
    for link in path:
        if identifier(link) not in circuits or link in seen:
            raise ValueError("路径含未知或重复电路")
        seen.add(link)
    return tuple(path)


def timestamp(raw):
    if not isinstance(raw, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}Z", raw):
        raise ValueError("时间须为 UTC 分钟格式")
    return datetime.strptime(raw, "%Y-%m-%dT%H:%MZ")


def minutes(start, end):
    delta = timestamp(end) - timestamp(start)
    return D(delta.days) * D(1440) + D(delta.seconds) / D(60)


def align(cells, circuits):
    primary, changes = {}, {}
    window = None
    for cell, row in rows(cells, "id primary samples"):
        primary[cell] = route(row["primary"], circuits)
        samples = row["samples"]
        if not isinstance(samples, list) or not samples:
            raise ValueError("samples 须为非空数组")
        previous = None
        for sample in samples:
            fields(sample, "start end mbps")
            start, end = sample["start"], sample["end"]
            if minutes(start, end) <= ZERO or (previous is not None and start != previous):
                raise ValueError("采样必须正长、连续且按时间升序")
            changes.setdefault(start, {})[cell] = number(sample["mbps"], "mbps")
            previous = end
        span = (samples[0]["start"], previous)
        if window and window != span:
            raise ValueError("各小区观测窗口必须相同")
        window = span
    points = sorted(changes) + [window[1]]
    intervals = [dict(start=a, end=b, minutes=minutes(a, b))
                 for a, b in zip(points, points[1:])]
    return primary, changes, intervals


def scenarios(primary, failovers, circuits):
    yield "PRIMARY", primary
    for name, row in rows(failovers, "id overrides", empty=True):
        if name == "PRIMARY":
            raise ValueError("PRIMARY 为保留场景")
        paths = primary.copy()
        for cell, change in rows(row["overrides"], "id path"):
            path = route(change["path"], circuits)
            if cell not in primary or path == primary[cell]:
                raise ValueError("倒换须引用已有小区并改变路径")
            paths[cell] = path
        yield name, paths


def aggregate(paths, circuits, changes, intervals):
    # 每个边界只更新发生采样变化的小区，同一时刻全部更新后才记录负载。
    loads = dict.fromkeys(circuits, ZERO)
    series = {link: [] for link in circuits}
    last = {}
    for slot in intervals:
        for cell, rate in changes[slot["start"]].items():
            delta = rate - last.get(cell, ZERO)
            last[cell] = rate
            for link in paths[cell]:
                loads[link] += delta
        for link, load in loads.items():
            series[link].append(load)
    return series


def overload(values, capacity, intervals):
    return sum((slot["minutes"] for slot, load in zip(intervals, values)
                if load > capacity), ZERO)


def assess(link, capacity, options, traffic, intervals, limit):
    results = []
    for name, series in traffic.items():
        values = series[link]
        peak = max(values)
        duration = overload(values, capacity, intervals)
        level = "CRITICAL" if duration > limit else "WARNING" if duration else "OK"
        results.append(dict(scenario=name, demand_mbps=values, peak_mbps=peak,
                            peak_start=intervals[values.index(peak)]["start"],
                            peak_ratio=(peak / capacity).quantize(D("0.000001"), rounding=ROUND_HALF_UP),
                            overload_minutes=duration, level=level))
    ranked, rejected = [], []
    for key, row in rows(options, "id capacity_mbps monthly_cost", empty=True):
        new = number(row["capacity_mbps"], "capacity_mbps", positive=True)
        if new <= capacity:
            raise ValueError("升级容量须高于现网")
        cost = number(row["monthly_cost"], "monthly_cost", places=2)
        worst = max(overload(s[link], new, intervals) for s in traffic.values())
        item = dict(id=key, capacity_mbps=new, monthly_cost=cost, worst_overload_minutes=worst)
        (ranked if worst <= limit else rejected).append(item)
    ranked.sort(key=lambda item: (item["monthly_cost"], item["id"]))
    return dict(id=link, capacity_mbps=capacity, scenarios=results,
                ranked=ranked, rejected=rejected)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        fields(data, "max_overload_minutes circuits cells failovers")
        limit = number(data["max_overload_minutes"], "max_overload_minutes")
        if limit != limit.to_integral_value():
            raise ValueError("分钟上限必须是整数")
        circuits = {key: (number(row["capacity_mbps"], "capacity_mbps", positive=True),
                          row["upgrades"])
                    for key, row in rows(data["circuits"], "id capacity_mbps upgrades")}
        primary, changes, intervals = align(data["cells"], circuits)
        traffic = {name: aggregate(paths, circuits, changes, intervals)
                   for name, paths in scenarios(primary, data["failovers"], circuits)}
        results = [assess(link, cap, options, traffic, intervals, limit)
                   for link, (cap, options) in circuits.items()]
        levels = {s["level"] for link in results for s in link["scenarios"]}
        status = next(level for level in ("CRITICAL", "WARNING", "OK") if level in levels)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, status=status,
                    max_overload_minutes=limit, intervals=intervals, circuits=results)


def build_demo_data():
    a, b, c = ("2026-01-01T08:" + m + "Z" for m in ("00", "05", "10"))
    return dict(max_overload_minutes=5, circuits=[
        dict(id="A", capacity_mbps=100, upgrades=[]),
        dict(id="B", capacity_mbps=80, upgrades=[
            dict(id="U1", capacity_mbps=90, monthly_cost=50),
            dict(id="U2", capacity_mbps=160, monthly_cost=120),
            dict(id="U3", capacity_mbps=110, monthly_cost=80)])],
        cells=[dict(id="X", primary=["A"], samples=[
            dict(start=a, end=b, mbps=110), dict(start=b, end=c, mbps=60)]),
            dict(id="Y", primary=["B"], samples=[dict(start=a, end=c, mbps=40)])],
        failovers=[dict(id="F", overrides=[dict(id="X", path=["B"])])])


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"规则及上限均为{POLICY}。每场景每电路允许超载 {fmt(report['max_overload_minutes'])} 分钟。",
             f"现网状态 **{report['status']}**", "", "## 同期区间（UTC）", ""]
    for slot in report["intervals"]:
        lines.append(f"- {slot['start']} 至 {slot['end']}（{fmt(slot['minutes'])} 分钟）")
    for link in report["circuits"]:
        lines += ["", f"## 电路 `{link['id']}`（{fmt(link['capacity_mbps'])} Mbps）", "",
                  "|场景|同期需求 Mbps（按区间）|峰值 Mbps|首次峰值起点|峰值倍数|超载分钟|状态|",
                  "|---|---|---:|---|---:|---:|---|"]
        for s in link["scenarios"]:
            values = "、".join(map(fmt, s["demand_mbps"]))
            lines.append(f"|`{s['scenario']}`|{values}|{fmt(s['peak_mbps'])}|{s['peak_start']}|"
                         f"{fmt(s['peak_ratio'])}|{fmt(s['overload_minutes'])}|{s['level']}|")
        for key, label in (("ranked", "可行升级（月费升序）"), ("rejected", "超限淘汰")):
            lines += ["", f"### {label}", ""]
            if not link[key]:
                lines.append("无。")
            for item in link[key]:
                lines.append(f"- `{item['id']}`，{fmt(item['capacity_mbps'])} Mbps，"
                             f"月增费 {fmt(item['monthly_cost'])} 元，"
                             f"最坏超载 {fmt(item['worst_overload_minutes'])} 分钟")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_token(raw):
    if "e" in raw or "E" in raw or raw in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止指数或非有限数字")
    # 保留零值的小数位，等字段级校验完成后再归零。
    number(raw, "JSON")
    return D(raw)


def load_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
                      parse_int=parse_token, parse_float=parse_token, parse_constant=parse_token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="现网严重超限时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_input(args.input))
        print(json.dumps(report, ensure_ascii=False, default=fmt, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
