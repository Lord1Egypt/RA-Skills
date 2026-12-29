#!/usr/bin/env python3
"""静态拓扑审计。只读取指定 JSON 或内置演示。"""

import argparse
from collections import deque
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
import heapq
import json
from pathlib import Path
import re
import sys

TITLE = "网络与系统拓扑单点故障（割点/割边）、直径跳数与 N-1 连通鲁棒性静态审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作静态分析辅助工具，不构成最终审计结论或实际 SLA 保证。"
ZERO, ONE = D("0"), D("1")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", value):
        raise ValueError("标识符格式无效")
    return value


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError(f"{key} 格式无效")
    n = D(value)
    if not n.is_finite() or not ZERO <= n <= D("1000000000") or n.as_tuple().exponent < -6:
        raise ValueError(f"{key} 超出范围或精度")
    if key == "max_hops" and n != n.to_integral_value():
        raise ValueError("跳数上限须为整数")
    return n.normalize() if n else ZERO


def validate(data):
    fields(data, "nodes links", "directed critical_pairs max_hops max_ms")
    directed = data.get("directed", False)
    if type(directed) is not bool:
        raise ValueError("directed 须为布尔值")
    for key, low, high in (("nodes", 1, 100), ("links", 0, 500), ("critical_pairs", 0, 9900)):
        rows = data.get(key, [])
        if not isinstance(rows, list) or not low <= len(rows) <= high:
            raise ValueError(f"{key} 须为长度 {low} 至 {high} 的数组")
    nodes = sorted(map(identifier, data["nodes"]))
    if len(set(nodes)) != len(nodes):
        raise ValueError("节点重复")
    links, pairs = {}, set()
    for key in ("links", "critical_pairs"):
        for row in data.get(key, []):
            fields(row, "source target id latency_ms" if key == "links" else "source target")
            u, v = identifier(row["source"]), identifier(row["target"])
            if u == v or u not in nodes or v not in nodes:
                raise ValueError("端点须为两个不同的已有节点")
            if key == "links":
                eid = identifier(row["id"])
                if eid in links:
                    raise ValueError("链路 ID 重复")
                links[eid] = (u, v, number(row["latency_ms"], "latency_ms"))
            else:
                if (u, v) in pairs or (not directed and (v, u) in pairs):
                    raise ValueError("关键对重复")
                pairs.add((u, v))
    return (nodes, links, directed, sorted(pairs), number(data.get("max_hops", 6), "max_hops"),
            number(data.get("max_ms", 100), "max_ms"))


def adjacency(nodes, links, directed):
    graph = {u: [] for u in nodes}
    for eid in sorted(links):
        u, v, ms = links[eid]
        graph[u].append((v, eid, ms))
        if not directed:
            graph[v].append((u, eid, ms))
    return graph


def low_links(graph):
    discovery, low, cuts, bridges, groups = {}, {}, set(), [], []

    def visit(u, incoming=None):
        discovery[u] = low[u] = D(len(discovery))
        groups[-1].append(u)
        children = ZERO
        for v, eid, _ in graph[u]:
            if eid == incoming:  # 平行边中仅跳过 DFS 树边
                continue
            if v in discovery:
                low[u] = min(low[u], discovery[v])
                continue
            children += ONE
            visit(v, eid)
            low[u] = min(low[u], low[v])
            if incoming is not None and low[v] >= discovery[u]:
                cuts.add(u)
            if low[v] > discovery[u]:
                bridges.append(eid)
        if incoming is None and children > ONE:
            cuts.add(u)

    for u in graph:
        if u not in discovery:
            groups.append([])
            visit(u)
            groups[-1].sort()
    return groups, sorted(cuts), sorted(bridges)


def shortest(graph, source):
    # BFS 按层处理，同跳数取累计时延最小者。
    hops = {source: ZERO}
    along = {source: ZERO}
    queue = deque([source])
    while queue:
        u = queue.popleft()
        for v, _, ms in graph[u]:
            if v not in hops:
                hops[v] = hops[u] + ONE
                along[v] = along[u] + ms
                queue.append(v)
            elif hops[v] == hops[u] + ONE:
                along[v] = min(along[v], along[u] + ms)

    times = {source: ZERO}
    heap = [(ZERO, source)]
    while heap:
        cost, u = heapq.heappop(heap)
        if cost != times[u]:
            continue
        for v, _, ms in graph[u]:
            candidate = cost + ms
            if v not in times or candidate < times[v]:
                times[v] = candidate
                heapq.heappush(heap, (candidate, v))
    return hops, along, times


def reachable(graph, removed_node, removed_link):
    result = {}
    for source in graph:
        if source == removed_node:
            continue
        seen = {source}
        stack = [source]
        while stack:
            for v, eid, _ in graph[stack.pop()]:
                if v != removed_node and eid != removed_link and v not in seen:
                    seen.add(v)
                    stack.append(v)
        result[source] = seen
    return result


def components(reach):
    # 互相可达是等价关系，含自身。
    seen, groups = set(), []
    for u in reach:
        if u not in seen:
            group = sorted(v for v in reach[u] if u in reach[v])
            groups.append(group)
            seen.update(group)
    return groups


def ratio(total, count):
    return (total / count).quantize(D("0.000001"), rounding=ROUND_HALF_UP) if count else None


def simulate(graph, weak, links, base, groups, count):
    robust = {u: peers - {u} for u, peers in base.items()}
    trials = []
    strong_nodes, strong_links = [], []
    for kind, ids in (("node", graph), ("link", sorted(links))):
        for item in ids:
            node = item if kind == "node" else None
            edge = item if kind == "link" else None
            if node and len({v for v, _, _ in weak[node]}) < 2:
                continue
            after = reachable(graph, node, edge)
            if len(components(after)) > len(groups):
                (strong_nodes if node else strong_links).append(item)
            lost = blast = ZERO
            witness = None
            for u, peers in after.items():
                missing = D(len(base[u] - peers - {node}))
                lost += missing
                if missing > blast:
                    blast, witness = missing, u
                if edge:
                    robust[u].intersection_update(peers)
            trials.append(dict(kind=kind, id=item, lost_pairs=lost, blast=blast, source=witness))
    # 每个单边删除后仍可达，等价于至少两条边不相交路径。
    protected = sum((D(len(peers)) for peers in robust.values()), ZERO)
    return dict(trials=trials, worst_blast=max((t["blast"] for t in trials), default=ZERO),
                protected_pairs=protected, redundancy_score=ratio(protected, count),
                strong_cut_nodes=strong_nodes, strong_bridges=strong_links)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(*validate(data))


def audit(nodes, links, directed, pairs, max_hops, max_ms):
    weak = adjacency(nodes, links, False)
    graph = adjacency(nodes, links, True) if directed else weak
    groups, cuts, bridges = low_links(weak)
    isolated = [u for u in nodes if not weak[u]]
    paths = {u: shortest(graph, u) for u in nodes}
    base = {u: set(row[0]) for u, row in paths.items()}
    strong = components(base)
    count = sum((D(len(peers)) - ONE for peers in base.values()), ZERO)
    n1 = simulate(graph, weak, links, base, strong, count)
    alerts = []

    def alert(level, code, target):
        alerts.append(dict(level=level, code=code, target=target))

    if len(strong) > 1:
        alert("CRITICAL", "DISCONNECTED", "graph")
    for u in isolated:
        alert("CRITICAL", "ISOLATED", u)
    for u in sorted(set(cuts + n1["strong_cut_nodes"])):
        alert("CRITICAL", "CUT_NODE", u)
    for eid in sorted(set(bridges + n1["strong_bridges"])):
        alert("CRITICAL", "BRIDGE", eid)

    def metric(index, cap, code):
        distances = [row[index][v] for u, row in paths.items() for v in row[index] if u != v]
        diameter = max(distances, default=None)
        if diameter is not None and diameter > cap:
            alert("WARN", code, "graph")
        return dict(diameter=diameter, average=ratio(sum(distances, ZERO), count))

    hops = metric(0, max_hops, "HOP_DIAMETER")
    latency = metric(2, max_ms, "MS_DIAMETER")
    details = []
    for u, v in pairs:
        h, along, times = paths[u]
        details.append(dict(source=u, target=v, hops=h.get(v), hop_path_ms=along.get(v),
                            min_ms=times.get(v)))
        label = f"{u}→{v}"
        if v not in h:
            alert("CRITICAL", "UNREACHABLE", label)
            continue
        if h[v] > max_hops:
            alert("CRITICAL", "PAIR_HOPS", label)
        if along[v] > max_ms:
            alert("CRITICAL", "PAIR_MS", label)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, directed=directed,
                max_hops=max_hops, max_ms=max_ms, weak_components=groups, strong_components=strong,
                isolated=isolated, cut_nodes=cuts, bridges=bridges, reachable_pairs=count,
                hops=hops, latency_ms=latency, critical_pairs=details, n1=n1, alerts=alerts)


def demo():
    return dict(nodes=["GW", "APP", "CACHE", "DB"], max_hops=1, max_ms=5,
                links=[dict(id=e, source=u, target=v, latency_ms=ms) for e, u, v, ms in (
                    ("L1", "GW", "APP", "2.5"), ("L2", "GW", "CACHE", 1),
                    ("L3", "CACHE", "APP", 1), ("L4", "APP", "DB", 4))],
                critical_pairs=[dict(source="GW", target=v) for v in ("CACHE", "DB")])


def fixed(n):
    return "0" if not n else format(n.normalize(), "f")


def markdown(r):
    def show(value):
        return "无" if value is None else fixed(value)

    def names(values):
        return "、".join(values) or "无"

    n = r["n1"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"{'有向' if r['directed'] else '无向'}图，阈值为{POLICY}，"
             f"上限 {fixed(r['max_hops'])} 跳、{fixed(r['max_ms'])} ms。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} · {a['target']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 连通性与单点故障", "",
              "- 弱连通分量 " + " / ".join(map(names, r["weak_components"])),
              "- 强连通分量 " + " / ".join(map(names, r["strong_components"])),
              f"- 孤点 {names(r['isolated'])}",
              f"- 弱割点 {names(r['cut_nodes'])}，弱割边 {names(r['bridges'])}",
              f"- 强割点 {names(n['strong_cut_nodes'])}，强割边 {names(n['strong_bridges'])}",
              "", f"## 路径统计（{fixed(r['reachable_pairs'])} 个可达有序对）", ""]
    for label, key in (("跳数", "hops"), ("最低时延（ms）", "latency_ms")):
        m = r[key]
        lines.append(f"- {label}直径 {show(m['diameter'])}，平均 {show(m['average'])}")
    lines += ["", "关键对按最少跳路径核验，同跳取最低时延。", "",
              "|起点|终点|跳数|该路径 ms|最低 ms|", "|---|---|---:|---:|---:|"]
    for p in r["critical_pairs"]:
        lines.append(f"|{p['source']}|{p['target']}|{show(p['hops'])}|"
                     f"{show(p['hop_path_ms'])}|{show(p['min_ms'])}|")
    lines += ["", "## N-1 故障模拟", "",
              f"单个存活源最多新增失联 {fixed(n['worst_blast'])} 个节点。"
              f"边不相交双路径覆盖 {fixed(n['protected_pairs'])} 对，"
              f"冗余评分 {show(n['redundancy_score'])}。", "",
              "|移除类型|标识|新增失联有序对|最大失联节点数|对应源|", "|---|---|---:|---:|---|"]
    for t in n["trials"]:
        lines.append(f"|{'节点' if t['kind']=='node' else '链路'}|{t['id']}|"
                     f"{fixed(t['lost_pairs'])}|{fixed(t['blast'])}|{t['source'] or '无'}|")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 键重复")
    return obj


def invalid_constant(_):
    raise ValueError("禁止非有限数")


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
            args.input.read_text(encoding="utf-8-sig"), parse_int=D, parse_float=D,
            parse_constant=invalid_constant, object_pairs_hook=unique)
        result = calculate(data)
        print(markdown(result) if args.format == "md" else
              json.dumps(result, ensure_ascii=False, default=fixed, allow_nan=False, indent=2))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in result["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
