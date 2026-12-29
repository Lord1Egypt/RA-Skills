#!/usr/bin/env python3
"""同规格节点池的资源请求、成本归属与双维装箱审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "Kubernetes FinOps 容器资源降配（Requests vs P95）与节点装箱（Bin-Packing）浪费审计器"
NOTICE = "仅为辅助工具，非最终审计结论。装箱忽略调度约束，闲置与余量估值不可再加到缩容收益。"
ZERO, HUNDRED = D(0), D(100)
DIMS = ("cpu", "memory")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key, limit=D("1000000"), positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,7}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 格式无效")
    n = D(value)
    if (not n.is_finite() or not ZERO <= n <= limit or n.as_tuple().exponent < -6
            or (positive and not n)):
        raise ValueError(f"{key} 越界或精度无效")
    return n or ZERO


def label(value):
    if not isinstance(value, str) or not re.fullmatch("[a-z][a-z0-9-]{0,62}", value):
        raise ValueError("标识格式无效")
    return value


def pct(part, total):
    return (part * HUNDRED / total).quantize(D("0.000001"), rounding=ROUND_HALF_UP)


def packing(pods, key, capacity, count, node_cost):
    # 同一分母 cpu_capacity * memory_capacity，按主资源份额精确比较。
    def order(pod):
        cpu, mem = pod[key]
        return -max(cpu * capacity[1], mem * capacity[0]), -cpu, -mem, pod["id"]

    free, bins = [], []
    for pod in sorted(pods, key=order):
        cpu, mem = pod[key]
        if cpu > capacity[0] or mem > capacity[1]:
            return dict(status="OVERSIZED", bins=[], required_nodes=None,
                        reducible_nodes=0, savings_usd=ZERO)
        for i, (c, m) in enumerate(free):
            if cpu <= c and mem <= m:
                break
        else:
            i = len(free)
            free.append(capacity)
            bins.append([])
        c, m = free[i]
        free[i] = (c - cpu, m - mem)
        bins[i].append(pod["id"])
    saved = max(0, count - len(bins))
    return dict(status="FIT" if len(bins) <= count else "EXTRA_BINS",
                bins=bins, required_nodes=len(bins), reducible_nodes=saved,
                savings_usd=D(saved) * node_cost)


def allocate(pods, group, idle, requested):
    rows = {}
    for pod in pods:
        name = pod[group]
        row = rows.setdefault(name, dict(requested_usd=ZERO, slack_usd=ZERO))
        for key in row:
            row[key] += pod[key]
    cumulative = previous = ZERO
    result = []
    for name in sorted(rows):
        row = rows[name]
        cumulative += row["requested_usd"]
        share = idle if cumulative == requested else (
            idle * cumulative / requested).quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
        result.append({group: name, **row, "idle_share_usd": share - previous})
        previous = share
    return result


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "capacity rates nodes workloads", "headroom_pct percentile imbalance_pct")
    head = number(data.get("headroom_pct", 20), "headroom_pct", HUNDRED)
    gap = number(data.get("imbalance_pct", 40), "imbalance_pct", HUNDRED, True)
    metric = data.get("percentile", "p95")
    if metric not in ("p95", "p99"):
        raise ValueError("percentile 只接受 p95 或 p99")

    def pair(obj, positive=False):
        fields(obj, "cpu memory")
        return tuple(number(obj[k], k, positive=positive) for k in DIMS)

    capacity = pair(data["capacity"], True)
    rates = pair(data["rates"], True)

    def cost(values):
        return values[0] * rates[0] + values[1] * rates[1]

    for key, limit in (("nodes", 1000), ("workloads", 5000)):
        if not isinstance(data[key], list) or not 1 <= len(data[key]) <= limit:
            raise ValueError(f"{key} 须有 1 至 {limit} 项")
    used = {label(name): [ZERO, ZERO] for name in data["nodes"]}
    if len(used) != len(data["nodes"]):
        raise ValueError("节点重复")
    pods, seen, alerts = [], set(), []

    def alert(level, code, subject):
        alerts.append(dict(level=level, code=code, subject=subject))

    for row in data["workloads"]:
        fields(row, "id namespace team node request p95 p99")
        pod = {k: label(row[k]) for k in ("id", "namespace", "team", "node")}
        if pod["id"] in seen or pod["node"] not in used:
            raise ValueError("工作负载重复或节点不存在")
        seen.add(pod["id"])
        request = pair(row["request"], True)
        low, high = pair(row["p95"]), pair(row["p99"])
        if any(a > b for a, b in zip(low, high)):
            raise ValueError("P95 不得超过 P99")
        if high[1] > capacity[1] or high[0] > capacity[0]:
            raise ValueError("单 Pod 观测超出节点容量")
        totals = used[pod["node"]]
        for i in range(2):
            totals[i] += request[i]
            if totals[i] > capacity[i]:
                raise ValueError("节点请求合计超出容量")
        observed = low if metric == "p95" else high
        target = tuple(v * (HUNDRED + head) / HUNDRED for v in observed)
        reclaim = tuple(max(ZERO, r - t) for r, t in zip(request, target))
        risks = [d for d, r, t in zip(DIMS, request, target) if r < t]
        status = "UNDER_REQUESTED" if risks else "OVER_REQUESTED" if any(reclaim) else "RIGHT_SIZED"
        pods.append(dict(**pod, request=request, p95=low, p99=high, target=target,
                         reclaim=reclaim, risk_dimensions=risks, status=status,
                         requested_usd=cost(request), slack_usd=cost(reclaim)))
    pods.sort(key=lambda p: p["id"])
    for pod in pods:
        if pod["status"] != "RIGHT_SIZED":
            alert("CRITICAL" if pod["risk_dimensions"] else "WARN", pod["status"], pod["id"])

    nodes = []
    c, m = capacity
    for name, (x, y) in sorted(used.items()):
        delta = x * m - y * c
        stranded = [ZERO, ZERO]
        if abs(delta) * HUNDRED >= gap * c * m:
            index = 1 if delta > ZERO else 0
            stranded[index] = capacity[index] - used[name][index]
            alert("WARN", "IMBALANCE", name)
        nodes.append(dict(id=name, allocated=dict(zip(DIMS, (x, y))),
                          cpu_pct=pct(x, c), memory_pct=pct(y, m),
                          stranded=dict(zip(DIMS, stranded)), idle_usd=cost((c-x, m-y))))

    node_cost = cost(capacity)
    total = D(len(nodes)) * node_cost
    requested = sum((p["requested_usd"] for p in pods), ZERO)
    idle = total - requested
    current, target_plan = (packing(pods, k, capacity, len(nodes), node_cost)
                            for k in ("request", "target"))
    if target_plan["status"] != "FIT":
        alert("CRITICAL" if target_plan["status"] == "OVERSIZED" else "WARN",
              target_plan["status"], "cluster")
    summary = dict(total_usd=total, requested_usd=requested, idle_usd=idle,
                   slack_usd=sum((p["slack_usd"] for p in pods), ZERO),
                   reclaim={d: sum((p["reclaim"][i] for p in pods), ZERO)
                            for i, d in enumerate(DIMS)},
                   optimization_yield_pct=pct(target_plan["savings_usd"], total))
    for pod in pods:
        for k in ("request", "p95", "p99", "target", "reclaim"):
            pod[k] = dict(zip(DIMS, pod[k]))
    return dict(disclaimer=NOTICE, policy=dict(tag="拟议 / PENDING_POLICY_PARAM",
                percentile=metric, headroom_pct=head, imbalance_pct=gap),
                capacity=dict(zip(DIMS, capacity)), rates=dict(zip(DIMS, rates)),
                workloads=pods, nodes=nodes, alerts=alerts, current_ffd=current,
                target_ffd=target_plan, summary=summary,
                by_namespace=allocate(pods, "namespace", idle, requested),
                by_team=allocate(pods, "team", idle, requested))


def demo():
    def pod(name, node, team, cpu, mem, low, high):
        return dict(id=name, node=node, namespace="apps", team=team,
                    request=dict(cpu=cpu, memory=mem),
                    p95=dict(zip(DIMS, low)), p99=dict(zip(DIMS, high)))

    return dict(capacity=dict(cpu=10, memory=20), rates=dict(cpu=12, memory=3),
                nodes=["n-a", "n-b", "n-c"], workloads=[
                    pod("cache", "n-a", "blue", "4.5", 18, (2, 8), (3, 12)),
                    pod("worker", "n-b", "green", 1, 3, (2, 3), (3, 4)),
                    pod("api", "n-c", "blue", "1.2", "2.4", (1, 2), (1, 2))])


def fixed(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def markdown(r):
    def pair(v):
        return f"{v['cpu']} / {v['memory']}"

    p, s = r["policy"], r["summary"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"{p['tag']} · {p['percentile'].upper()} 加 {p['headroom_pct']}% 安全余量，"
             f"分配率差达到 {p['imbalance_pct']} 个百分点预警。资源按 vCPU / GiB，金额按美元/月。",
             "", "## 集群成本", "",
             f"总额 {s['total_usd']}，已请求 {s['requested_usd']}，空闲 {s['idle_usd']}，"
             f"请求余量 {s['slack_usd']}，可回收 {pair(s['reclaim'])}，"
             f"目标缩容收益率 {s['optimization_yield_pct']}%。", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['subject']} {a['code']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 工作负载", "", "不足维度可能存在 CPU 限流或内存 OOM 风险。", "",
              "|Pod|节点|命名空间|团队|请求|P95|P99|目标|可回收|余量估值|状态|不足维度|",
              "|---"*12+"|"]
    for w in r["workloads"]:
        lines.append("|" + "|".join([w["id"], w["node"], w["namespace"], w["team"],
                     *(pair(w[k]) for k in ("request", "p95", "p99", "target", "reclaim")),
                     w["slack_usd"], w["status"], ", ".join(w["risk_dimensions"]) or "无"]) + "|")
    lines += ["", "## 节点分配", "", f"单节点容量 {pair(r['capacity'])}，单位月价 {pair(r['rates'])}。",
              "", "|节点|CPU %|内存 %|潜在搁置|空闲成本|", "|---"*5+"|"]
    for n in r["nodes"]:
        lines.append(f"|{n['id']}|{n['cpu_pct']}|{n['memory_pct']}|{pair(n['stranded'])}|{n['idle_usd']}|")
    lines += ["", "## FFD 装箱", ""]
    for title, key in (("当前", "current_ffd"), ("目标", "target_ffd")):
        plan = r[key]
        bins = "；".join(", ".join(b) for b in plan["bins"]) or "单项超容量"
        lines.append(f"- {title} {plan['status']}，所需节点 {plan['required_nodes'] or '未知'}，"
                     f"可减 {plan['reducible_nodes']}，月省 {plan['savings_usd']}。分箱为 {bins}。")
    for title, key in (("命名空间", "namespace"), ("团队", "team")):
        lines += ["", f"## 按{title}分摊", "", f"|{title}|请求成本|余量估值|空闲分摊|", "|---"*4+"|"]
        for g in r["by_"+key]:
            lines.append(f"|{g[key]}|{g['requested_usd']}|{g['slack_usd']}|{g['idle_share_usd']}|")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 键重复")
    return obj


def literal(token):
    if not re.fullmatch(r"-?[0-9]{1,7}(?:\.[0-9]{1,6})?", token):
        raise ValueError("仅接受有限普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    try:
        args = parser.parse_args(argv)
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique,
                              parse_int=literal, parse_float=literal, parse_constant=literal)
        report = calculate(data)
        output = json.dumps(report, default=fixed, ensure_ascii=False, indent=2)
        print(output if args.format == "json" else markdown(json.loads(output)))
        return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"输入无效，{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
