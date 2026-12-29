#!/usr/bin/env python3
"""单批次数据流水线新鲜度及延迟传播审计。"""

import argparse
import json
import re
import sys
from collections import deque
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "数据流水线 DAG 端到端新鲜度 SLA 关键路径与上游延迟爆炸半径（Blast Radius）审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助测算工具，不构成最终审计结论或实际履约证明。"
ZERO = D("0")
HOUR = D("60")
DAY = D("1440")
DELAYS = (D("30"), D("60"), D("120"))
MESSAGES = {
    "MISSING_UPSTREAM": "缺少上游节点",
    "CYCLE": "节点位于依赖环内",
    "UNUSED_SINK": "末端无下游且未声明交付截止时间",
    "SLA_MISS": "P95 完成时间超过新鲜度截止时间",
    "RETRY_OVERRUN": "P95 重试预算超过调度间隔",
    "FANOUT_HUB": "直接下游达到单点故障关注阈值",
}


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key, *, integer=False, minimum=ZERO, maximum=D("1000000")):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,7}(?:\.[0-9]{1,3})?", str(value)):
        raise ValueError(f"{key} 数字格式无效")
    n = D(value)
    if not minimum <= n <= maximum or (integer and n != n.to_integral_value()):
        raise ValueError(f"{key} 超出范围或非要求的整数")
    return n if n else ZERO


def fixed(n):
    return format(n.normalize(), "f") if n else "0"


def clock(value):
    if not isinstance(value, str):
        raise ValueError("时间必须为字符串")
    m = re.fullmatch(r"(?:\+([1-9][0-9]?) )?([01][0-9]|2[0-3]):([0-5][0-9])", value)
    if not m:
        raise ValueError("时间格式须为 HH:MM 或 +天数 HH:MM")
    return D(m[1] or "0") * DAY + D(m[2]) * HOUR + D(m[3])


def stamp(minutes):
    days, remainder = divmod(minutes, DAY)
    hours, remainder = divmod(remainder, HOUR)
    seconds = (remainder * HOUR).quantize(D("0.001"), rounding=ROUND_HALF_UP)
    prefix = f"+{days} " if days else ""
    return f"{prefix}{hours:02f}:{seconds // HOUR:02f}:{seconds % HOUR:06.3f}"


def identifier(value):
    if (not isinstance(value, str) or value.lower() in ("nan", "infinity", "inf")
            or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,47}", value)):
        raise ValueError("节点标识无效")
    return value


def validate(data):
    fields(data, "nodes", "hub_threshold")
    threshold = number(data.get("hub_threshold", 3), "hub_threshold", integer=True,
                       minimum=D("2"), maximum=D("500"))
    if not isinstance(data["nodes"], list) or not 1 <= len(data["nodes"]) <= 500:
        raise ValueError("nodes 须包含 1 至 500 个节点")
    nodes = {}
    for row in data["nodes"]:
        fields(row, "id upstream schedule p50 p95 interval retries backoff", "deadline tier1")
        key = identifier(row["id"])
        if key in nodes:
            raise ValueError("节点 id 重复")
        refs = row["upstream"]
        if not isinstance(refs, list) or len(refs) > 500:
            raise ValueError("upstream 须为至多 500 项的数组")
        parents = sorted(identifier(ref) for ref in refs)
        if len(set(parents)) != len(parents):
            raise ValueError("上游引用重复")
        start = clock(row["schedule"])
        due = clock(row["deadline"]) if "deadline" in row else None
        tier = row.get("tier1", False)
        if type(tier) is not bool or (tier and due is None):
            raise ValueError("tier1 必须为布尔值，一级交付必须指定 deadline")
        if due is not None and due < start:
            raise ValueError("deadline 早于本节点 schedule")
        times = {k: number(row[k], k) for k in ("p50", "p95", "interval", "backoff")}
        if times["p50"] > times["p95"] or not times["interval"]:
            raise ValueError("须满足 p50 ≤ p95 且 interval > 0")
        nodes[key] = dict(times, parents=parents, start=start, due=due, tier=tier,
                          retries=number(row["retries"], "retries", integer=True))
    return dict(sorted(nodes.items())), threshold


def graph(nodes):
    children = {key: [] for key in nodes}
    remaining = {}
    for key, node in nodes.items():
        remaining[key] = len(node["parents"])
        for parent in node["parents"]:
            if parent in nodes:
                children[parent].append(key)
    # Missing references retain an unresolved edge, blocking only affected schedules.
    ready = deque(k for k in nodes if not remaining[k])
    order = []
    while ready:
        key = ready.popleft()
        order.append(key)
        for child in children[key]:
            remaining[child] -= 1
            if not remaining[child]:
                ready.append(child)
    return children, order


def reachable(key, children):
    seen = set()
    stack = [key]
    while stack:
        for child in children[stack.pop()]:
            if child not in seen:
                seen.add(child)
                stack.append(child)
    return seen


def schedule(nodes, order, metric):
    finish, paths = {}, {}
    for k in order:
        node = nodes[k]
        # Sorted parents give deterministic witnesses for tied completion times.
        parent = max(node["parents"], key=finish.get, default=None)
        start = node["start"]
        path = []
        if parent is not None and finish[parent] >= start:
            start, path = finish[parent], paths[parent]
        finish[k] = start + node[metric]
        paths[k] = path + [k]
    return finish, paths


def simulate(source, delay, nodes, order, baseline, children):
    # Propagate only the excess over each child's original start time.
    shifts = {source: delay}
    for k in order:
        if k not in shifts:
            continue
        for child in children[k]:
            planned = baseline[child] - nodes[child]["p95"]
            extra = baseline[k] + shifts[k] - planned
            if extra > shifts.get(child, ZERO):
                shifts[child] = extra
    shifts.pop(source)
    return dict(delay_min=fixed(delay), shifts_min={k: fixed(v) for k, v in shifts.items()},
                delayed_tier1=[k for k in shifts if nodes[k]["tier"]],
                new_misses=[k for k, v in shifts.items() if nodes[k]["due"] is not None
                            and baseline[k] <= nodes[k]["due"] < baseline[k] + v])


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return audit(*validate(data))


def audit(nodes, threshold):
    children, order = graph(nodes)
    median, paths50 = schedule(nodes, order, "p50")
    high, paths95 = schedule(nodes, order, "p95")
    complete = len(order) == len(nodes)
    alerts, rows = [], []

    def alert(code, key, refs=None):
        alerts.append(dict(level="WARN" if code == "FANOUT_HUB" else "CRITICAL",
                           code=code, id=key, message=MESSAGES[code], refs=refs or []))

    for key, node in nodes.items():
        downstream = reachable(key, children)
        missing = [p for p in node["parents"] if p not in nodes]
        if missing:
            alert("MISSING_UPSTREAM", key, missing)
        if key in downstream:
            alert("CYCLE", key)
            downstream.remove(key)
        due = node["due"]
        if not children[key] and due is None:
            alert("UNUSED_SINK", key)
        fanout = len(children[key])
        if D(fanout) >= threshold:
            alert("FANOUT_HUB", key)
        budget = node["p95"] + node["retries"] * node["backoff"]
        if budget > node["interval"]:
            alert("RETRY_OVERRUN", key)
        slack = due - high[key] if due is not None and key in high else None
        if slack is not None and slack < ZERO:
            alert("SLA_MISS", key)
        rows.append(dict(
            id=key, tier1=node["tier"], schedule=stamp(node["start"]),
            deadline=stamp(due) if due is not None else None,
            finish_p50=stamp(median[key]) if key in median else None,
            finish_p95=stamp(high[key]) if key in high else None,
            path_p50=paths50.get(key), path_p95=paths95.get(key),
            slack_min=fixed(slack) if slack is not None else None,
            budget_min=fixed(budget), interval_min=fixed(node["interval"]),
            fanout=fanout, downstream_count=len(downstream),
            downstream_tier1=sorted(k for k in downstream if nodes[k]["tier"]),
            simulations=[simulate(key, d, nodes, order, high, children) for d in DELAYS]
            if complete else None))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, hub_threshold=int(threshold),
                graph_valid=complete, alerts=alerts, nodes=rows)


def build_demo_data():
    def task(key, parents, start, p50, p95, **options):
        return dict(id=key, upstream=parents, schedule=start, p50=p50, p95=p95,
                    interval=60, retries=2, backoff=10, **options)

    return dict(nodes=[
        task("raw", [], "06:30", 20, 45),
        task("mart", ["raw"], "07:00", 15, 35),
        task("board", ["mart"], "07:30", 5, 15, deadline="08:00", tier1=True),
        task("feature", ["raw"], "07:45", 10, 15, deadline="08:00", tier1=True),
        task("archive", ["raw"], "09:00", 5, 10, deadline="10:00")])


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"截止时间、调度间隔、延迟场景及扇出阈值（{report['hub_threshold']}）均为{POLICY}。",
             "", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} `{a['id']}` {a['message']} "
                     + "、".join(a["refs"]))
    if not report["alerts"]:
        lines.append("无预警。")
    if not report["graph_valid"]:
        lines.append("\n存在环或缺失引用，受阻时间不可算，暂停全部延迟模拟。")
    lines += ["", "## 新鲜度与重试预算（分钟）", "",
              "|节点|一级|调度|P50 完成|P95 完成|截止|P95 余量|预算 / 间隔|",
              "|---|---|---|---|---|---|---|---|"]
    for n in report["nodes"]:
        cells = [n["id"], "是" if n["tier1"] else "否", n["schedule"], n["finish_p50"],
                 n["finish_p95"], n["deadline"], n["slack_min"],
                 f"{n['budget_min']} / {n['interval_min']}"]
        lines.append("|" + "|".join(c or "—" for c in cells) + "|")
    lines += ["", "## 关键路径与爆炸半径", ""]
    for n in report["nodes"]:
        lines += [f"### {n['id']}", "",
                  f"- 直接下游 {n['fanout']}，全部下游 {n['downstream_count']}，"
                  f"一级交付 {'、'.join(n['downstream_tier1']) or '无'}"]
        for metric in ("p50", "p95"):
            lines.append(f"- {metric.upper()} 路径 " + " → ".join(n["path_" + metric] or ["不可算"]))
        for s in n["simulations"] or []:
            changes = "、".join(f"{k} +{v}" for k, v in s["shifts_min"].items())
            lines.append(f"- P95 +{s['delay_min']} 分钟，下游推迟（分钟）{changes or '无'}，"
                         f"推迟的一级交付 {'、'.join(s['delayed_tier1']) or '无'}，"
                         f"新增超期 {'、'.join(s['new_misses']) or '无'}")
        lines.append("")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(token):
    raise ValueError("JSON 不接受非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = (sys.stdin.buffer.read() if str(args.input) == "-" else args.input.read_bytes())
            data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_object,
                              parse_float=str, parse_int=str, parse_constant=reject_constant)
        report = calculate(data)
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError, DecimalException):
        print("[ERROR] 无法读取有效的 UTF-8 JSON", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
