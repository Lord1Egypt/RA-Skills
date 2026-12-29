#!/usr/bin/env python3
"""边缘 Worker 冷启动与配额审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_CEILING, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "边缘函数 / WebAssembly Worker 冷启动耗时、内存上限与子请求（Subrequest）配额审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为辅助工具，结果不构成最终审计结论或实际账单。"
DEFAULTS = dict(compressed_mb="1", uncompressed_mb="10", heap_mb="128",
                cpu_ms="10", subrequests="50")
PRICES = "monthly_requests request_price cpu_ms_price regional_monthly"
TRACE = "id start_ms cold latency_ms cpu_ms heap_mb fetch kv d1 self_calls depth_limit"
CONFLICT_FIELDS = {
    "COMPRESSED_EXCEEDS_ORIGINAL": ("compressed_mb", "uncompressed_mb"),
    "CPU_EXCEEDS_LATENCY": ("cpu_ms", "latency_ms"),
    "SELF_CALLS_EXCEED_FETCH": ("self_calls", "fetch"),
}
ZERO = D(0)


def number(value, key, *, whole=False, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须是十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,18})?", token):
        raise ValueError(f"{key} 格式或位数无效")
    n = D(token)
    if n < ZERO or (positive and not n) or (whole and n != n.to_integral_value()):
        raise ValueError(f"{key} 范围或整数约束不符")
    return n or ZERO


def fields(obj, required, optional=()):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional):
        raise ValueError(f"字段缺失或多余，必填 {required or '无'}")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def raw_number(token):
    if "e" in token.lower() or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止指数或非有限数")
    # Preserve the exact token and distinguish JSON numbers from string IDs.
    number(token, "JSON")
    return D(token)


def load_json(source):
    return json.loads(source, parse_float=raw_number, parse_int=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def display(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded(n):
    return display(n.quantize(D("0.01"), rounding=ROUND_HALF_UP))


def percentile(values, pct):
    if not values:
        return None
    rank = (D(len(values)) * D(pct) / D(100)).to_integral_value(rounding=ROUND_CEILING)
    return sorted(values)[int(rank - D(1))]


def calculate(data, *, raise_on_conflict=True):
    with localcontext() as ctx:
        # Three 24-digit factors, fractional rates and guard digits for division.
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        report = audit(data)
    # Preserve the validation contract for callers that expect ValueError.
    if raise_on_conflict:
        for alert in report["alerts"]:
            if alert["code"] in CONFLICT_FIELDS:
                left, right = CONFLICT_FIELDS[alert["code"]]
                raise ValueError(f"数值冲突，{left} > {right}")
    return report


def audit(data):
    fields(data, "bundle pricing traces", ("limits",))
    overrides = data.get("limits", {})
    fields(overrides, "", DEFAULTS)
    limits = {k: number(overrides.get(k, v), k, whole=k == "subrequests",
                        positive=k != "subrequests") for k, v in DEFAULTS.items()}
    bundle = data["bundle"]
    fields(bundle, "compressed_mb uncompressed_mb")
    sizes = {k: number(bundle[k], k, positive=True) for k in ("compressed_mb", "uncompressed_mb")}
    fields(data["pricing"], PRICES)
    prices = {k: number(data["pricing"][k], k, whole=k == "monthly_requests")
              for k in PRICES.split()}
    traces = data["traces"]
    if not isinstance(traces, list) or not traces:
        raise ValueError("traces 必须是非空数组")

    alerts = []
    rows = []
    seen = set()
    cold, warm, cpus, heaps = [], [], [], []
    previous = ZERO

    def check(code, actual, limit, trace_id=None):
        if actual > limit:
            alerts.append(dict(level="CRITICAL", code=code, id=trace_id,
                               actual=display(actual), limit=display(limit)))

    check("COMPRESSED_EXCEEDS_ORIGINAL", sizes["compressed_mb"], sizes["uncompressed_mb"])
    for key, value in sizes.items():
        check(key, value, limits[key])
    for t in traces:
        fields(t, TRACE)
        uid = t["id"]
        if not isinstance(uid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", uid) or uid in seen:
            raise ValueError("调用 ID 无效或重复")
        seen.add(uid)
        if type(t["cold"]) is not bool:
            raise ValueError("cold 须为布尔值")
        start, latency, cpu, heap = (number(t[k], k) for k in
                                     ("start_ms", "latency_ms", "cpu_ms", "heap_mb"))
        if start < previous:
            raise ValueError("起始时间逆序")
        previous = start
        fetch, kv, d1, calls = (number(t[k], k, whole=True) for k in
                                ("fetch", "kv", "d1", "self_calls"))
        depth = t["depth_limit"]
        if depth is not None:
            depth = number(depth, "depth_limit", whole=True, positive=True)
        check("CPU_EXCEEDS_LATENCY", cpu, latency, uid)
        check("SELF_CALLS_EXCEED_FETCH", calls, fetch, uid)
        total = fetch + kv + d1
        check("subrequests", total, limits["subrequests"], uid)
        check("heap_mb", heap, limits["heap_mb"], uid)
        check("cpu_ms", cpu, limits["cpu_ms"], uid)
        if calls and depth is None:
            alerts.append(dict(level="CRITICAL", code="UNBOUNDED_SELF_CALL", id=uid,
                               actual=display(calls), limit=None))
        rows.append(dict(id=uid, subrequests=display(total)))
        (cold if t["cold"] else warm).append(latency)
        cpus.append(cpu)
        heaps.append(heap)

    metrics = dict(sizes, peak_heap_mb=max(heaps), cpu_p95_ms=percentile(cpus, 95),
                   cpu_p99_ms=percentile(cpus, 99))
    for key in ("cpu_p95_ms", "cpu_p99_ms"):
        check(key, metrics[key], limits["cpu_ms"])
    c, w = percentile(cold, 99), percentile(warm, 99)
    if c is None or w is None:
        alerts.append(dict(level="WARNING", code="MISSING_COHORT", id=None,
                           actual=None, limit=None))
    count = D(len(traces))
    metrics.update(samples=count, cold_count=D(len(cold)), cold_p99_ms=c, warm_p99_ms=w,
                   delta_ms=None if c is None or w is None else c - w)
    stats = {k: None if v is None else display(v) for k, v in metrics.items()}
    stats["cold_pct"] = rounded(D(len(cold)) * D(100) / count)

    volume = prices["monthly_requests"]
    # Divide once per final amount to preserve half-cent ties.
    request_fee = volume * prices["request_price"]
    cpu_total = volume * sum(cpus, ZERO) * prices["cpu_ms_price"]
    region = prices["regional_monthly"]
    costs = dict(request_fee=rounded(request_fee), cpu_fee=rounded(cpu_total / count),
                 edge=rounded((request_fee * count + cpu_total) / count),
                 regional=rounded(region),
                 savings=rounded(((region - request_fee) * count - cpu_total) / count))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                limits={k: display(v) for k, v in limits.items()},
                pricing={k: display(v) for k, v in prices.items()},
                metrics=stats, invocations=rows, monthly=costs, alerts=alerts)


def demo():
    return dict(bundle=dict(compressed_mb="0.8", uncompressed_mb=4),
                pricing=dict(monthly_requests=1000000, request_price="0.000001",
                             cpu_ms_price="0.000002", regional_monthly=30),
                traces=[
                    dict(id="warm", start_ms=0, cold=False, latency_ms=8, cpu_ms=4,
                         heap_mb=64, fetch=1, kv=2, d1=0, self_calls=0, depth_limit=None),
                    dict(id="cold", start_ms=10, cold=True, latency_ms=62, cpu_ms=12,
                         heap_mb=129, fetch=48, kv=2, d1=1, self_calls=1, depth_limit=None)])


def markdown(report):
    m, cost, limits = report["metrics"], report["monthly"], report["limits"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"## 配额与计价（{POLICY}）", "",
             "，".join(f"{k}={v}" for k, v in limits.items()), "",
             "，".join(f"{k}={v}" for k, v in report["pricing"].items()), "",
             "## 运行画像", "",
             f"压缩 / 原包 {m['compressed_mb']} / {m['uncompressed_mb']} MB，"
             f"峰值堆 {m['peak_heap_mb']} MB，CPU P95 / P99 为 {m['cpu_p95_ms']} / {m['cpu_p99_ms']} ms。", "",
             f"冷启动 {m['cold_count']} / {m['samples']}（{m['cold_pct']}%），"
             f"冷 / 热 P99（ms）为 {m['cold_p99_ms'] or '缺样'} / {m['warm_p99_ms'] or '缺样'}，"
             f"冷减热（ms）为 {m['delta_ms'] or '不可估'}。", "",
             "|调用 ID|子请求数|", "|---|---:|"]
    lines.extend(f"|`{r['id']}`|{r['subrequests']}|" for r in report["invocations"])
    lines += ["", "## 月度估算（元）", "",
              f"请求费 {cost['request_fee']}，CPU 费 {cost['cpu_fee']}，边缘合计 {cost['edge']}，"
              f"区域容器 {cost['regional']}，节省 {cost['savings']}。", "",
              "## 风险提示", ""]
    for a in report["alerts"]:
        uid = f"`{a['id']}`" if a["id"] is not None else "整体"
        code = a["code"]
        if code in CONFLICT_FIELDS:
            left, right = CONFLICT_FIELDS[code]
            detail = f"数值冲突，{left}={a['actual']} > {right}={a['limit']}"
        elif code == "UNBOUNDED_SELF_CALL":
            detail = "自调用无深度保护，存在循环计费风险"
        elif code == "MISSING_COHORT":
            detail = "缺少冷或热样本"
        else:
            detail = f"{a['actual']} > {a['limit']}，存在部署失败或运行中止风险"
        lines.append(f"- **{a['level']}** {uid} {code}　{detail}")
    return "\n".join(lines if report["alerts"] else lines + ["未见超限。"])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if str(args.input) == "-" else args.input.read_bytes()
            data = load_json(raw.decode("utf-8-sig"))
        report = calculate(data, raise_on_conflict=False)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
