#!/usr/bin/env python3
"""机组航段衔接最少配对。"""
import argparse
import heapq
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "机组航段衔接最少配对"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作排班辅助，不构成最终审计或放行依据。"
ZERO = D(0)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def token(value, pattern, label):
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise ValueError(f"{label} 格式错误")
    return value


def raw_number(s):
    token(s, r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,12})?", "十进制数")
    return D(s)


def number(value, label, integral=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{label} 必须是数字")
    n = raw_number(str(value)) if not isinstance(value, D) else value
    if (not n.is_finite() or n < ZERO or n.adjusted() >= 30
            or not -12 <= n.as_tuple().exponent <= 0):
        raise ValueError(f"{label} 必须为非负普通十进制数")
    if integral and n != n.to_integral_value():
        raise ValueError(f"{label} 必须为整数")
    return n if n else ZERO


def timestamp(value):
    token(value, r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2})?Z", "UTC")
    return datetime.fromisoformat(value[:-1])


def identifier(value):
    return token(value, r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", "航段 ID")


def station(value):
    return token(value, r"[A-Z]{3,4}", "站码")


def validate(data):
    fields(data, "legs stations", "handoff_costs max_crew_starts")
    if not isinstance(data["stations"], dict):
        raise ValueError("stations 必须为对象")
    stations = {}
    for code, row in data["stations"].items():
        fields(row, "turn_minutes handoff_cost")
        stations[station(code)] = (number(row["turn_minutes"], "turn_minutes", True),
                                   number(row["handoff_cost"], "handoff_cost"))
    legs = {}
    if not isinstance(data["legs"], list) or not data["legs"]:
        raise ValueError("legs 必须为非空数组")
    for row in data["legs"]:
        fields(row, "id origin destination departure_utc arrival_utc")
        key = identifier(row["id"])
        if key in legs:
            raise ValueError(f"重复航段 {key}")
        start, end = station(row["origin"]), station(row["destination"])
        if start not in stations or end not in stations:
            raise ValueError(f"{key} 缺少站点周转配置")
        dep, arr = timestamp(row["departure_utc"]), timestamp(row["arrival_utc"])
        if arr <= dep:
            raise ValueError(f"{key} 飞行时间必须为正")
        legs[key] = (start, end, dep, arr)
    limit = (number(data["max_crew_starts"], "max_crew_starts", True)
             if "max_crew_starts" in data else None)
    return legs, stations, limit


def candidates(legs, stations, overrides):
    if not isinstance(overrides, list):
        raise ValueError("handoff_costs 必须为数组")
    edges = {}
    for a in sorted(legs):
        _, end, _, arr = legs[a]
        turn, cost = stations[end]
        for b in sorted(legs):
            start, _, dep, _ = legs[b]
            if end != start or dep <= arr:
                continue
            delta = dep - arr
            gap = D(delta.days) * D(86400) + D(delta.seconds)
            if gap >= turn * D(60):
                edges[a, b] = (end, gap, turn, cost)
    seen = set()
    for row in overrides:
        fields(row, "from_id to_id cost")
        pair = identifier(row["from_id"]), identifier(row["to_id"])
        if pair in seen or pair not in edges:
            raise ValueError("重复或不可行的交接报价")
        seen.add(pair)
        edges[pair] = (*edges[pair][:3], number(row["cost"], "cost"))
    return edges


def matching(ids, edges):
    """单位容量残量图。势函数使反向边也可用 Dijkstra 松弛。"""
    source, sink = (0, ""), (3, "")
    graph = {source: {}, sink: {}}
    for key in ids:
        graph[source][1, key] = ZERO
        graph[1, key] = {}
        graph[2, key] = {sink: ZERO}
    for (a, b), (_, _, _, cost) in edges.items():
        graph[1, a][2, b] = cost

    potential = dict.fromkeys(graph, ZERO)
    while True:
        dist, parent = {source: ZERO}, {}
        queue = [(ZERO, source)]
        while queue:
            d, u = heapq.heappop(queue)
            if d != dist[u]:
                continue
            for v, cost in graph[u].items():
                alt = d + cost + potential[u] - potential[v]
                if v not in dist or alt < dist[v]:
                    dist[v], parent[v] = alt, u
                    heapq.heappush(queue, (alt, v))
        if sink not in dist:
            break
        for u, d in dist.items():
            potential[u] += d
        v = sink
        while v != source:
            u = parent[v]
            graph[v][u] = -graph[u].pop(v)
            v = u
    return {a: b for b in ids for side, a in graph[2, b] if side == 1}


def money(value):
    return format(value.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        legs, stations, limit = validate(data)
        ids = sorted(legs)
        edges = candidates(legs, stations, data.get("handoff_costs", []))
        links = matching(ids, edges)
        rotations = []
        for first in sorted(set(ids) - set(links.values())):
            chain = [first]
            while chain[-1] in links:
                chain.append(links[chain[-1]])
            rotations.append(chain)
        matches, total = [], ZERO
        for a, b in sorted(links.items()):
            code, gap, turn, cost = edges[a, b]
            total += cost
            matches.append(dict(from_id=a, to_id=b, station=code, gap_seconds=int(gap),
                                turn_minutes=int(turn), cost=money(cost)))
        starts = D(len(ids)) - D(len(matches))
        alerts = []
        if limit is not None and starts > limit:
            alerts.append(dict(level="CRITICAL", code="CREW_START_LIMIT",
                               message=f"最少机组起班数 {starts} 超过拟议上限 {int(limit)}"))
        return dict(policy=POLICY, disclaimer=NOTICE, leg_count=len(ids),
                    match_count=len(matches), crew_starts=int(starts),
                    max_crew_starts=None if limit is None else int(limit),
                    total_handoff_cost=money(total), matches=matches,
                    rotations=rotations, alerts=alerts)


def build_demo_data():
    return {
        "stations": {s: {"turn_minutes": 30, "handoff_cost": "12.50"}
                     for s in ("XAA", "XBB", "XCC")},
        "legs": [
            dict(id="A", origin="XAA", destination="XBB",
                 departure_utc="2030-01-01T08:00Z", arrival_utc="2030-01-01T09:00Z"),
            dict(id="B", origin="XBB", destination="XCC",
                 departure_utc="2030-01-01T09:30Z", arrival_utc="2030-01-01T11:00Z"),
            dict(id="C", origin="XBB", destination="XAA",
                 departure_utc="2030-01-01T09:29Z", arrival_utc="2030-01-01T10:30Z")],
        "max_crew_starts": 1,
    }


def render_markdown(r):
    limit = r["max_crew_starts"]
    lines = [f"# {TITLE}", "", r["disclaimer"], f"周转时间及起班上限均为{r['policy']}。",
             "", f"航段 {r['leg_count']}，匹配 {r['match_count']}，最少机组起班数 {r['crew_starts']}，"
             f"上限 {limit if limit is not None else '未设置'}，交接总成本 {r['total_handoff_cost']}。",
             "", "## 预警", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 航段轮转", ""]
    lines.extend("- " + " → ".join(f"\x60{x}\x60" for x in chain) for chain in r["rotations"])
    lines += ["", "## 衔接明细", "", "|前段|后段|站码|间隔秒|最少周转分钟|成本|",
              "|---|---|---|---:|---:|---:|"]
    for m in r["matches"]:
        lines.append(f"|{m['from_id']}|{m['to_id']}|{m['station']}|{m['gap_seconds']}|"
                     f"{m['turn_minutes']}|{m['cost']}|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(text):
    return json.loads(text, parse_float=raw_number, parse_int=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
