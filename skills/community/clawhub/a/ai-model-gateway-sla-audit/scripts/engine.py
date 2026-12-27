#!/usr/bin/env python3
"""离线核验单个网关压测窗口及其路由账单。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "企业大模型多模型网关并发压测、TTFT/SLA 达标与降级成本核验器"
ZERO = D("0")
HUNDRED = D("100")
# 指标、单位、合格方向、拟议阈值
RULES = {
    "concurrency": ("并发数", ">=", "100"),
    "ttft_p50_ms": ("首字 P50 ms", "<=", "500"),
    "ttft_p95_ms": ("首字 P95 ms", "<=", "1000"),
    "ttft_p99_ms": ("首字 P99 ms", "<=", "1500"),
    "e2e_p50_ms": ("端到端 P50 ms", "<=", "2000"),
    "e2e_p95_ms": ("端到端 P95 ms", "<=", "4000"),
    "e2e_p99_ms": ("端到端 P99 ms", "<=", "6000"),
    "batch_s": ("批次完成秒数", "<=", "300"),
    "gpu_pct": ("GPU 峰值 %", "<=", "80"),
    "cpu_pct": ("CPU 峰值 %", "<=", "80"),
    "memory_pct": ("内存峰值 %", "<=", "80"),
    "fallback_ms": ("降级最大时延 ms", "<=", "800"),
    "tps": ("输出 Token/s", ">=", "1000"),
    "rpm": ("成功请求/min", ">=", "600"),
    "rps": ("成功请求/s", ">=", "10"),
    "error_pct": ("错误率 %", "<", "1"),
    "timeout_pct": ("超时率 %", "<", "1"),
    "availability_pct": ("请求可用率 %", ">=", "99.9"),
    "breaker_pct": ("熔断判断准确率 %", ">=", "99"),
    "cost_per_1m": ("综合元/百万 Token", "<=", "10"),
}
COUNTS = {"requests", "errors", "timeouts", "tp", "tn", "fp", "fn"}
DIRECT = {k for k in RULES if k.endswith("_ms")} | {
    "concurrency", "batch_s", "gpu_pct", "cpu_pct", "memory_pct"}
ROUTE = {"id", "role", "input_tokens", "output_tokens", "input_price", "output_price"}


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(sorted(required)))


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,19}(?:\.[0-9]{1,9})?", value):
        raise ValueError(f"{key} 十进制格式无效")
    n = D(value)
    limit = HUNDRED if key.endswith("_pct") else D("1000000000000000000")
    if not n.is_finite() or not ZERO <= n <= limit or n.as_tuple().exponent < -9:
        raise ValueError(f"{key} 越界或精度超过九位小数")
    if key in COUNTS or key.endswith("_tokens") or key == "concurrency":
        if n != n.to_integral_value():
            raise ValueError(f"{key} 必须为整数")
    return n or ZERO


def fmt(n):
    fixed = format(n or ZERO, "f")
    return fixed.rstrip("0").rstrip(".") if "." in fixed else fixed


def billing(routes):
    if not isinstance(routes, list) or not 2 <= len(routes) <= 1000:
        raise ValueError("routes 需要 2 至 1000 行")
    seen = set()
    roles = set()
    tokens = output = weighted = ZERO
    rows = []
    for row in routes:
        fields(row, ROUTE)
        ident, role = row["id"], row["role"]
        if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", ident):
            raise ValueError("路由 id 格式无效")
        if ident in seen or role not in ("primary", "fallback"):
            raise ValueError("路由 id 重复或 role 无效")
        seen.add(ident)
        roles.add(role)
        values = {k: number(row[k], k) for k in sorted(ROUTE - {"id", "role"})}
        count = values["input_tokens"] + values["output_tokens"]
        if not count:
            raise ValueError("每条路由须有实际 Token 用量")
        charge = (values["input_tokens"] * values["input_price"]
                  + values["output_tokens"] * values["output_price"])
        weighted += charge
        output += values["output_tokens"]
        tokens += count
        rows.append(dict(id=ident, role=role, tokens=fmt(count), yuan=fmt(charge / D("1000000"))))
    if len(roles) != 2:
        raise ValueError("须同时提供主路由和降级路由")
    return rows, tokens, output, weighted


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, {"metrics", "routes"}, {"policy"})
    raw = data["metrics"]
    required = DIRECT | COUNTS | {"duration_s"}
    fields(raw, required)
    m = {k: number(raw[k], k) for k in sorted(required)}
    policy = data.get("policy", {})
    fields(policy, set(), RULES)
    limits = {k: number(policy.get(k, default), k) for k, (_, _, default) in RULES.items()}
    if not limits["concurrency"] or not limits["error_pct"] or not limits["timeout_pct"]:
        raise ValueError("并发目标和严格率上限须为正")
    total, duration = m["requests"], m["duration_s"]
    trials = sum((m[k] for k in ("tp", "tn", "fp", "fn")), ZERO)
    if not total or not duration or not trials:
        raise ValueError("请求量、窗口时长和熔断判定总数须为正")
    rows, tokens, output, weighted = billing(data["routes"])
    alerts, checks = [], []
    report = dict(policy="拟议 / PENDING_POLICY_PARAM",
                  disclaimer="仅供辅助筛查，不构成最终审计或验收结论。演示数据为模拟值。",
                  checks=checks, routes=rows, total_tokens=fmt(tokens),
                  total_yuan=fmt(weighted / D("1000000")), alerts=alerts)

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    for prefix in ("ttft", "e2e"):
        a, b, c = (m[f"{prefix}_p{p}_ms"] for p in ("50", "95", "99"))
        if not a <= b <= c:
            alert("CRITICAL", prefix + "_conflict", "实测分位数次序冲突")
    for p in ("50", "95", "99"):
        if m[f"ttft_p{p}_ms"] > m[f"e2e_p{p}_ms"]:
            alert("CRITICAL", "p" + p + "_conflict", "首字时延超过同分位端到端时延")
    if m["concurrency"] > total:
        alert("CRITICAL", "concurrency_conflict", "并发数超过窗口请求量")
    good = total - m["errors"] - m["timeouts"]
    if good < ZERO:
        alert("CRITICAL", "requests_conflict", "互斥错误及超时合计超过请求量，暂停请求派生指标")
    if not (m["tp"] + m["fn"]) or not (m["tn"] + m["fp"]):
        alert("WARNING", "breaker_coverage", "熔断样本未同时覆盖应触发和不应触发情形")

    ratios = dict(tps=(output, duration),
                  breaker_pct=((m["tp"] + m["tn"]) * HUNDRED, trials),
                  cost_per_1m=(weighted, tokens))
    if good >= ZERO:
        ratios.update(rpm=(good * D("60"), duration), rps=(good, duration),
                      error_pct=(m["errors"] * HUNDRED, total),
                      timeout_pct=(m["timeouts"] * HUNDRED, total),
                      availability_pct=(good * HUNDRED, total))
    for key, (label, op, _) in RULES.items():
        if key in DIRECT:
            numerator, denominator = m[key], D("1")
        elif key in ratios:
            numerator, denominator = ratios[key]
        else:
            continue
        # 交叉相乘后再比较，显示舍入不影响红线。
        bound = limits[key] * denominator
        passed = {"<=": numerator <= bound, ">=": numerator >= bound, "<": numerator < bound}[op]
        actual = (numerator / denominator).quantize(D("0.000000001"), rounding=ROUND_HALF_UP)
        checks.append(dict(metric=key, label=label, actual=fmt(actual), op=op,
                           limit=fmt(limits[key]), passed=passed,
                           numerator=fmt(numerator), denominator=fmt(denominator)))
        if not passed:
            alert("CRITICAL", key, f"{label} 未满足 {op} {fmt(limits[key])}")
    return report


def build_demo_data():
    return dict(metrics=dict(concurrency=120, requests=12000, duration_s=300,
                             errors=6, timeouts=2, tp=98, tn=100, fp=1, fn=1,
                             ttft_p50_ms=350, ttft_p95_ms=900, ttft_p99_ms=1650,
                             e2e_p50_ms=1500, e2e_p95_ms=3200, e2e_p99_ms=5000,
                             batch_s=280, gpu_pct=81, cpu_pct=70, memory_pct=80,
                             fallback_ms=850),
                routes=[dict(id="A", role="primary", input_tokens=600000, output_tokens=300000,
                             input_price=4, output_price=12),
                        dict(id="B", role="fallback", input_tokens=60000, output_tokens=40000,
                             input_price=20, output_price=80)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["policy"], "", r["disclaimer"], "", "## 核验提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 压测与 SLA", "", "实测最多显示九位小数，按原始分子与分母判定。",
              "", "|指标|实测|要求|结果|", "|---|---:|---:|---|"]
    for c in r["checks"]:
        result = "达标" if c["passed"] else "未达标"
        lines.append(f"|{c['label']}|{c['actual']}|{c['op']} {c['limit']}|{result}|")
    lines += ["", "## 路由费用", "", "|路由|角色|Token|元|", "|---|---|---:|---:|"]
    for row in r["routes"]:
        lines.append(f"|{row['id']}|{row['role']}|{row['tokens']}|{row['yuan']}|")
    lines += ["", f"合计 {r['total_tokens']} Token，费用 {r['total_yuan']} 元。"]
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def reject_constant(_):
    raise ValueError("禁止非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_float=D, parse_int=D,
                              parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
