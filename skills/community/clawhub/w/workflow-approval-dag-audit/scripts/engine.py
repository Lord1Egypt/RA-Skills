#!/usr/bin/env python3
"""审批图结构、职责分离与关键路径静态核验。"""

import argparse
import json
import re
import sys
from collections import deque
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "政企动态审批流 DAG 死循环检测、孤立节点、越权自审与限时督办 SLA 路径核验器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作静态辅助核验，不构成最终审计结论。"
ZERO = Decimal("0")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1,2})?", str(value)):
        raise ValueError(f"{key} 须为普通十进制，整数最多15位，小数最多2位")
    n = Decimal(value)
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return abs(n).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def fixed(n):
    return format(n, "f").rstrip("0").rstrip(".") if n else "0"


def token(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[A-Za-z一-鿿][A-Za-z一-鿿0-9_-]{0,63}", value):
        raise ValueError("节点或角色标识无效")
    return value


def validate(data):
    fields(data, "amount high_amount sla_hours nodes edges")
    amount, threshold, cap = (number(data[k], k) for k in ("amount", "high_amount", "sla_hours"))
    if not threshold or not cap:
        raise ValueError("金额门槛和总时限必须为正")
    for key, limit in (("nodes", 5000), ("edges", 20000)):
        rows = data[key]
        if not isinstance(rows, list) or len(rows) > limit or (key == "nodes" and not rows):
            raise ValueError(f"{key} 数组长度无效")

    nodes, hours = {}, {}
    for row in data["nodes"]:
        if not isinstance(row, dict) or row.get("type") not in ("start", "approval", "gateway", "end"):
            raise ValueError("节点类型无效")
        kind = row["type"]
        fields(row, "id type" + (" role" if kind in ("start", "approval") else "")
               + (" hours" if kind == "approval" else ""))
        key = token(row["id"])
        if key in nodes:
            raise ValueError("节点 ID 重复")
        if "role" in row:
            token(row["role"])
        nodes[key] = row
        hours[key] = number(row.get("hours", 0), "hours")

    graph = {k: [] for k in nodes}
    active = {k: [] for k in nodes}
    seen = set()
    for edge in data["edges"]:
        fields(edge, "from to", "min_amount max_amount")
        u, v = token(edge["from"]), token(edge["to"])
        if u not in nodes or v not in nodes or (u, v) in seen:
            raise ValueError("边引用未知节点或有重复有向边")
        seen.add((u, v))
        low = number(edge.get("min_amount", 0), "min_amount")
        high = number(edge["max_amount"], "max_amount") if "max_amount" in edge else None
        if high is not None and high <= low:
            raise ValueError("金额区间须左闭右开且非空")
        graph[u].append(v)
        if low <= amount and (high is None or amount < high):
            active[u].append(v)
    return nodes, hours, graph, active, amount, threshold, cap


def traverse(graph, roots, blocked=()):
    parent = dict.fromkeys(roots)
    queue = deque(parent)
    while queue:
        u = queue.popleft()
        for v in graph[u]:
            if v not in parent and v not in blocked:
                parent[v] = u
                queue.append(v)
    return parent


def path(parent, v):
    result = []
    while v is not None:
        result.append(v)
        v = parent[v]
    return result[::-1]


def back_edges(graph):
    """Iterative DFS across all components, including isolated self-loops."""
    visited, open_nodes = set(), set()
    for root in graph:
        if root in visited:
            continue
        stack = [(root, iter(graph[root]))]
        visited.add(root)
        open_nodes.add(root)
        while stack:
            u, children = stack[-1]
            v = next(children, None)
            if v is None:
                stack.pop()
                open_nodes.remove(u)
            elif v in open_nodes:
                yield u, v
            elif v not in visited:
                visited.add(v)
                open_nodes.add(v)
                stack.append((v, iter(graph[v])))


def sla(graph, hours, start, ends, reached, cap, alert):
    reverse = {u: [] for u in graph}
    for u in graph:
        for v in graph[u]:
            reverse[v].append(u)
    corridor = reached.keys() & traverse(reverse, ends).keys()
    if not corridor:
        return None, []
    incoming = {v: sum(u in corridor for u in reverse[v]) for v in graph if v in corridor}
    queue = deque(v for v in incoming if not incoming[v])
    order = []
    while queue:
        u = queue.popleft()
        order.append(u)
        for v in graph[u]:
            if v in incoming:
                incoming[v] -= 1
                if not incoming[v]:
                    queue.append(v)
    if len(order) != len(corridor):
        alert("SLA_CYCLE", "有效起终路径含环，无法确定有限时限")
        return None, []

    # Longest prefix and suffix include their respective endpoint once.
    prefix, parent = {start: ZERO}, {start: None}
    for u in order:
        for v in graph[u]:
            if v in corridor:
                candidate = prefix[u] + hours[v]
                if v not in prefix or candidate > prefix[v]:
                    prefix[v], parent[v] = candidate, u
    suffix = {}
    for u in reversed(order):
        suffix[u] = hours[u] + max((suffix[v] for v in graph[u] if v in corridor), default=ZERO)
    for u in order:
        for v in graph[u]:
            if v in corridor and prefix[u] + suffix[v] > cap:
                duration = fixed(prefix[u] + suffix[v])
                alert("SLA_EXCEEDED", f"经过此边的完整路径最长 {duration} 小时，超过总时限", [u, v])
    end = max((v for v in ends if v in corridor), key=prefix.get)
    return fixed(prefix[end]), path(parent, end)


def audit(data):
    with localcontext() as ctx:
        ctx.prec = 40
        ctx.rounding = ROUND_HALF_UP
        return _audit(data)


def _audit(data):
    nodes, hours, graph, active, amount, threshold, cap = validate(data)
    alerts = []

    def alert(code, message, ids=None, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message, nodes=ids or []))

    starts = [k for k in nodes if nodes[k]["type"] == "start"]
    ends = [k for k in nodes if nodes[k]["type"] == "end"]
    if not starts:
        alert("MISSING_START", "缺少发起节点")
    if len(starts) > 1:
        alert("MULTIPLE_START", "发起节点不唯一，无法确定发起角色", starts)
    if not ends:
        alert("MISSING_END", "缺少终态")
    for u, v in back_edges(graph):
        alert("CYCLE", "全图存在循环，所列为回边", [u, v])
    connected = traverse(graph, starts)
    for u, children in graph.items():
        if u not in connected:
            alert("ORPHAN", "从任何发起节点均不可达", [u], "WARNING")
        if nodes[u]["type"] == "end":
            if children:
                alert("END_OUTGOING", "终态存在出边", [u])
            active[u] = []
        elif not children:
            alert("DEAD_END", "非终态无后继", [u])
        for v in children:
            if nodes[v]["type"] == "start":
                alert("START_INCOMING", "发起节点存在入边", [u, v])

    worst, critical = None, []
    if len(starts) == 1:
        start = starts[0]
        reached = traverse(active, starts)
        for u in reached:
            row = nodes[u]
            if graph[u] and not active[u] and row["type"] != "end":
                alert("ROUTE_GAP", "当前金额无适用后继", [u])
            if row["type"] == "approval" and row["role"] == nodes[start]["role"]:
                alert("SELF_APPROVAL", "审批角色与发起角色相同", [u])
        if not any(v in reached for v in ends):
            alert("NO_COMPLETION", "当前金额无法到达终态")
        if amount >= threshold:
            # Removing a review role exposes every end reachable without it.
            for role, label in (("finance", "财务"), ("risk", "风控")):
                blocked = {k for k, row in nodes.items()
                           if row["type"] == "approval" and row["role"] == role}
                bypass = traverse(active, starts, blocked)
                end = next((v for v in ends if v in bypass), None)
                if end is not None:
                    alert("BYPASS_" + role.upper(), f"高金额路径绕过{label}审批", path(bypass, end))
        worst, critical = sla(active, hours, start, ends, reached, cap, alert)
    return dict(policy=POLICY, disclaimer=NOTICE, amount=fixed(amount), high_amount=fixed(threshold),
                sla_hours=fixed(cap), worst_hours=worst, critical_path=critical, alerts=alerts)


def build_demo_data():
    return dict(amount=12000, high_amount=10000, sla_hours=8, nodes=[
        dict(id="S", type="start", role="requester"),
        dict(id="F", type="approval", role="finance", hours=3),
        dict(id="R", type="approval", role="risk", hours=4),
        dict(id="A", type="approval", role="requester", hours="8.25"),
        dict(id="E", type="end"), dict(id="Unused", type="gateway")],
        edges=[{"from": u, "to": v} for u, v in
               [("S", "F"), ("F", "R"), ("R", "E"), ("S", "A"), ("A", "E"), ("Unused", "E")]])


def render_markdown(r):
    duration = "无法计算" if r["worst_hours"] is None else r["worst_hours"] + " 小时"
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"## 核验参数（{r['policy']}）", "",
             f"本次金额 {r['amount']} 元，高金额门槛 {r['high_amount']} 元，总时限 {r['sla_hours']} 小时。",
             "", "## 有效起终路径", "", f"最长耗时 {duration}，关键路径 "
             + (" → ".join(r["critical_path"]) or "无") + "。", "", "## 风险提示", ""]
    for a in r["alerts"]:
        evidence = " → ".join(a["nodes"])
        lines.append(f"- **{a['level']}** {a['code']}　{a['message']} " + (f"（{evidence}）" if evidence else ""))
    if not r["alerts"]:
        lines.append("未发现预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def numeric_literal(raw):
    if "e" in raw.lower() or not raw[-1].isdigit():
        raise ValueError("不接受指数或非有限数")
    return Decimal(raw)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_int=numeric_literal, parse_float=numeric_literal, parse_constant=numeric_literal)
        report = audit(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
