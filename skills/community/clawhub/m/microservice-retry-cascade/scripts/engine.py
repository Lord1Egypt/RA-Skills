#!/usr/bin/env python3
"""同步微服务调用图审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "微服务调用链熔断阈值、级联重试放大风暴（Retry Storm）与超时预算树审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为静态分析辅助工具，不构成最终审计结论或实测性能证明。"
ONE = D(1)
ZERO = D(0)
FIXED_POINT = re.compile(r"-?(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,6})?")
SERVICE_ID = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,47}")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段不符，必填 {required or '无'}，可选 {optional or '无'}")


def number(value, key, *, positive=False, integer=False, limit=None):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if not FIXED_POINT.fullmatch(str(value)):
        raise ValueError(f"{key} 格式无效")
    n = D(value)
    if (n < ZERO or (limit is not None and n > limit) or (positive and not n)
            or (integer and n != n.to_integral_value())):
        raise ValueError(f"{key} 超出范围或整数要求")
    return n or ZERO


def fixed(n):
    if n is None:
        return None
    return format(n.normalize(), "f") if n else "0"


def identifier(value):
    if not isinstance(value, str) or not SERVICE_ID.fullmatch(value):
        raise ValueError("服务 ID 格式无效")
    return value


def calculate(data):
    with localcontext() as ctx:
        # 最多 63 跳，每跳至多 1000 次尝试，保留全部十进制位。
        ctx.prec = 224
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "gateway sla_ms services calls", "retry_cap")
    root = identifier(data["gateway"])
    sla = number(data["sla_ms"], "sla_ms", positive=True)
    cap = number(data.get("retry_cap", 32), "retry_cap", positive=True, integer=True)
    for key, minimum, maximum in (("services", 1, 64), ("calls", 0, 512)):
        if not isinstance(data[key], list) or not minimum <= len(data[key]) <= maximum:
            raise ValueError(f"{key} 需要 {minimum} 至 {maximum} 条记录")

    alerts, edges, paths = [], [], []
    times, graph = {}, {}

    def alert(code, message, level="CRITICAL"):
        alerts.append(dict(level=level, code=code, message=message))

    for service in data["services"]:
        fields(service, "id", "timeout_ms")
        name = identifier(service["id"])
        if name in times:
            raise ValueError("重复服务 ID")
        times[name] = None
        graph[name] = {}
        if "timeout_ms" in service:
            times[name] = number(service["timeout_ms"], "timeout_ms", positive=True)
        else:
            alert("MISSING_TIMEOUT", f"{name} 缺少超时，相关预算无法核定")
    if root not in graph:
        raise ValueError("入口服务不存在")

    for call in data["calls"]:
        fields(call, "caller callee critical retries backoff_ms overhead_ms", "breaker bulkhead_limit")
        a, b = identifier(call["caller"]), identifier(call["callee"])
        if a not in graph or b not in graph or b in graph[a]:
            raise ValueError("调用端点不存在或有重复调用边")
        if type(call["critical"]) is not bool:
            raise ValueError("critical 需要布尔值")
        retries = number(call["retries"], "retries", integer=True, limit=D(999))
        waits = call["backoff_ms"]
        if not isinstance(waits, list) or D(len(waits)) != retries:
            raise ValueError("每次重试必须对应一个退避时间")
        backoff = sum((number(w, "backoff_ms") for w in waits), ZERO)
        overhead = number(call["overhead_ms"], "overhead_ms")
        attempts = ONE + retries
        extra = backoff + overhead
        graph[a][b] = attempts, extra
        label = f"{a} → {b}"
        required = None if times[b] is None else times[b] * attempts + extra
        edges.append(dict(caller=a, callee=b, attempts=fixed(attempts), backoff_sum_ms=fixed(backoff),
                          overhead_ms=fixed(overhead), caller_ms=fixed(times[a]), callee_ms=fixed(times[b]),
                          required_ms=fixed(required)))
        if required is not None and times[a] is not None and times[a] < required:
            alert("TIMEOUT_CASCADE", f"{label} 预算不足，可能提前返回 504 并遗留后台工作")

        breaker = call.get("breaker", {})
        settings = ("error_rate_pct", "min_volume", "half_open_probes")
        fields(breaker, "", " ".join(settings))
        for key, value in breaker.items():
            if key == "error_rate_pct":
                number(value, key, positive=True, limit=D(100))
            else:
                number(value, key, positive=True, integer=True)
        missing = [k for k in settings if k not in breaker]
        if missing:
            alert("INCOMPLETE_BREAKER", f"{label} 熔断器缺少 {', '.join(missing)}",
                  "CRITICAL" if call["critical"] else "WARNING")
        if "bulkhead_limit" in call:
            number(call["bulkhead_limit"], "bulkhead_limit", positive=True, integer=True)
        else:
            alert("MISSING_BULKHEAD", f"{label} 缺少并发隔离上限", "WARNING")

    # 先线性检测环，避免在有环图中枚举大量无效前缀。
    visited, stack = set(), []

    def visit(node):
        if node in stack:
            cycle = stack[stack.index(node):] + [node]
            alert("SYNC_CYCLE", "同步环路 " + " → ".join(cycle))
        elif node not in visited:
            visited.add(node)
            stack.append(node)
            for child in graph[node]:
                visit(child)
            stack.pop()

    visit(root)
    cyclic = any(a["code"] == "SYNC_CYCLE" for a in alerts)
    outside = sorted(graph.keys() - visited)
    if outside:
        alert("UNREACHABLE", "入口不可达 " + ", ".join(outside), "WARNING")
        for name in outside:
            visit(name)

    budgets = []

    def walk(route, multiplier):
        node = route[-1]
        if graph[node]:
            for child, (attempts, _) in graph[node].items():
                walk(route + [child], multiplier * attempts)
            return
        if len(paths) >= 4096:
            raise ValueError("入口至叶路径超过 4096 条")
        budget = times[node]
        for a, b in reversed(list(zip(route, route[1:]))):
            attempts, extra = graph[a][b]
            if budget is None or times[a] is None:
                budget = None
                break
            budget = max(times[a], attempts * budget + extra)
        paths.append(dict(nodes=route, multiplier=fixed(multiplier), budget_ms=fixed(budget)))
        if multiplier > cap:
            alert("RETRY_STORM", f"{' → '.join(route)} 放大 {fixed(multiplier)} 倍，超过 {fixed(cap)} 倍")
        if budget is not None:
            budgets.append(budget)

    if not cyclic:
        walk([root], ONE)
    longest = max(budgets) if budgets and len(budgets) == len(paths) else None
    if any(t > sla for t in budgets) or (times[root] is not None and times[root] > sla):
        alert("SLA_EXCEEDED", "入口超时或已知路径预算超过 SLA")
    return dict(policy=POLICY, disclaimer=NOTICE, gateway=root, sla_ms=fixed(sla),
                retry_cap=fixed(cap), critical_path_ms=fixed(longest), edges=edges,
                paths=paths, alerts=alerts)


def markdown_terms(text):
    # 服务 ID 不含反引号。告警中的字段名等同形词也按行内代码原样显示。
    return SERVICE_ID.sub(r"`\g<0>`", text)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"阈值均为{r['policy']}。入口 {markdown_terms(r['gateway'])}，放大上限 {r['retry_cap']} 倍，"
             f"SLA {r['sla_ms']} ms，关键路径预算（ms）{r['critical_path_ms'] or '未知'}。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{markdown_terms(a['message'])}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 单跳预算（ms）", "", "|调用|尝试次数|下游|退避合计|开销|所需|上游|",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for e in r["edges"]:
        values = [e[k] or "未知" for k in ("attempts", "callee_ms", "backoff_sum_ms",
                                         "overhead_ms", "required_ms", "caller_ms")]
        call = markdown_terms(f"{e['caller']} → {e['callee']}")
        lines.append(f"|{call}|" + "|".join(values) + "|")
    lines += ["", "## 入口至叶路径", "", "|路径|放大倍数|预算（ms）|", "|---|---:|---:|"]
    for p in r["paths"]:
        route = markdown_terms(" → ".join(p["nodes"]))
        lines.append(f"|{route}|{p['multiplier']}|{p['budget_ms'] or '未知'}|")
    if not r["paths"]:
        lines.append("\n入口可达环路，暂停路径测算。")
    return "\n".join(lines)


def build_demo_data():
    services = [dict(id=k, timeout_ms=v) for k, v in
                (("gateway", 900), ("order", 220), ("stock", 50), ("store", 15), ("cache", 20))]
    calls = []
    for a, b in (("gateway", "order"), ("order", "stock"), ("stock", "store"), ("gateway", "cache")):
        waits = [] if b == "cache" else [1, 2, 3]
        row = dict(caller=a, callee=b, retries=len(waits), backoff_ms=waits, overhead_ms=2,
                   critical=b != "cache", bulkhead_limit=20)
        if b != "store":
            row["breaker"] = dict(error_rate_pct=50, min_volume=20, half_open_probes=2)
        else:
            del row["bulkhead_limit"]
        calls.append(row)
    return dict(gateway="gateway", sla_ms=1000, services=services, calls=calls)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_numeric(token):
    if not FIXED_POINT.fullmatch(token):
        raise ValueError("仅支持有限定点数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_int=parse_numeric, parse_float=parse_numeric, parse_constant=parse_numeric)
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
