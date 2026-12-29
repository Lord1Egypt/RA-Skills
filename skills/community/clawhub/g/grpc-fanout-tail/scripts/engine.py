#!/usr/bin/env python3
"""并行调用序列化开销与尾延迟，离线经验分布模型。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "并行调用序列化开销与尾延迟"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作离线设计辅助工具，须经专业复核，不构成最终审计结论。"
ONE = D(1)
ZERO = D(0)
TARGET = D("0.99")


def demo():
    return {
        "independent": True, "p99_limit_ms": "30",
        "calls": [
            {"id": "lookup", "payload_bytes": 4000, "encode_ns_per_byte": 15,
             "decode_ns_per_byte": 10, "histogram": [[8, 994], [28, 6]]},
            {"id": "detail", "payload_bytes": 8000, "encode_ns_per_byte": 20,
             "decode_ns_per_byte": 5, "histogram": [[10, 994], [36, 6]]}
        ],
        "traces": [
            {"timestamp_ms": 0, "latencies_ms": {"lookup": 8, "detail": 10}},
            {"timestamp_ms": 100, "latencies_ms": {"lookup": 9, "detail": 35}}
        ]
    }


def parse_token(token):
    if "e" in token.lower() or len(token) > 32:
        raise ValueError("禁止指数或过长数值")
    return D(token)


def reject_constant(token):
    raise ValueError("禁止非有限数值")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON 键重复")
        result[key] = value
    return result


def load_json(raw):
    return json.loads(raw, parse_float=parse_token, parse_int=parse_token,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)


def number(value, label, *, integral=False, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{label} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,12})?", value):
        raise ValueError(f"{label} 格式错误")
    n = D(value)
    if (not n.is_finite() or not ZERO <= n < D("1e18")
            or n.as_tuple().exponent < -12 or (positive and not n)
            or (integral and n != n.to_integral_value())):
        raise ValueError(f"{label} 超出范围或精度无效")
    return n if n else ZERO


def fmt(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(required))


def rows(value, label, limit):
    if not isinstance(value, list) or not 1 <= len(value) <= limit:
        raise ValueError(f"{label} 须为 1 至 {limit} 项数组")
    return value


def read_call(call):
    fields(call, ("id", "payload_bytes", "encode_ns_per_byte", "decode_ns_per_byte", "histogram"))
    name = call["id"]
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", name):
        raise ValueError("调用 ID 格式无效")
    size = number(call["payload_bytes"], "payload_bytes", integral=True)
    encode = number(call["encode_ns_per_byte"], "encode_ns_per_byte")
    decode = number(call["decode_ns_per_byte"], "decode_ns_per_byte")
    overhead = size * (encode + decode) / D(1000000)
    total = ZERO
    previous = None
    points = []
    for pair in rows(call["histogram"], "histogram", 1000):
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("直方图项须为 [基础延迟毫秒, 频数]")
        latency = number(pair[0], "基础延迟")
        if previous is not None and latency <= previous:
            raise ValueError("基础延迟须严格递增")
        previous = latency
        total += number(pair[1], "频数", integral=True, positive=True)
        points.append((latency + overhead, total))
    return name, overhead, points


def combine(calls):
    events = {}
    denominator = ONE
    summaries = []
    for name, (overhead, points) in calls.items():
        total = points[-1][1]
        denominator *= total
        marginal = next(t for t, count in points if count >= total * TARGET)
        summaries.append(dict(id=name, overhead_ms=fmt(overhead), samples=fmt(total),
                              p99_ms=fmt(marginal)))
        for t, count in points:
            events.setdefault(t, {})[name] = count

    cumulative = dict.fromkeys(calls, ZERO)
    curve = []
    p99 = None
    for t in sorted(events):
        cumulative.update(events[t])
        numerator = ONE
        for count in cumulative.values():
            numerator *= count
        # Compare before division so even an apparent tie at display precision is safe.
        if p99 is None and numerator >= TARGET * denominator:
            p99 = t
        probability = (numerator / denominator).quantize(D("1e-12"), rounding=ROUND_HALF_UP)
        curve.append(dict(ms=fmt(t), probability=fmt(probability)))
    return summaries, curve, p99


def compare_traces(traces, calls, model):
    previous = None
    maxima = []
    output = []
    for row in rows(traces, "traces", 10000):
        fields(row, ("timestamp_ms", "latencies_ms"))
        stamp = number(row["timestamp_ms"], "timestamp_ms")
        if previous is not None and stamp <= previous:
            raise ValueError("同步时间戳须严格递增")
        previous = stamp
        values = row["latencies_ms"]
        fields(values, calls)
        maximum = max(number(values[name], "同步延迟") for name in calls)
        maxima.append(maximum)
        output.append(dict(timestamp_ms=fmt(stamp), max_ms=fmt(maximum)))
    cutoff = TARGET * D(len(maxima))
    p99 = next(t for rank, t in enumerate(sorted(maxima), 1) if D(rank) >= cutoff)
    return dict(maxima=output, p99_ms=fmt(p99), delta_ms=fmt(p99 - model))


def calculate(data):
    with localcontext() as ctx:
        # At most 32 factors with at most 21 integer digits each, plus division guard digits.
        ctx.prec = 720
        ctx.rounding = ROUND_HALF_UP
        fields(data, ("independent", "calls"), ("p99_limit_ms", "traces"))
        if data["independent"] is not True:
            raise ValueError("须明确声明 independent 为 true")
        calls = {}
        for call in rows(data["calls"], "calls", 32):
            name, overhead, points = read_call(call)
            if name in calls:
                raise ValueError("调用 ID 重复")
            calls[name] = (overhead, points)
        summaries, curve, model = combine(calls)
        trace = compare_traces(data["traces"], calls, model) if "traces" in data else None
        alerts = []
        if trace and D(trace["delta_ms"]) > ZERO:
            alerts.append(dict(level="WARN", code="TRACE_HIGHER", message="同步 P99 高于独立模型"))
        limit = None
        if "p99_limit_ms" in data:
            limit = number(data["p99_limit_ms"], "p99_limit_ms", positive=True)
            if model > limit:
                alerts.append(dict(level="CRITICAL", code="MODEL_LIMIT", message="模型 P99 超过拟议上限"))
            if trace and D(trace["p99_ms"]) > limit:
                alerts.append(dict(level="CRITICAL", code="TRACE_LIMIT", message="同步 P99 超过拟议上限"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, independent=True,
                    p99_limit_ms=fmt(limit) if limit is not None else None, calls=summaries,
                    max_cdf=curve, parallel_p99_ms=fmt(model), trace=trace, alerts=alerts)


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"独立性假设、告警规则与上限均为{POLICY}。",
             "", f"独立模型并行最大值 P99 为 **{r['parallel_p99_ms']} ms**，"
             f"上限（ms）为 {r['p99_limit_ms'] or '未设置'}。", "", "## 同步对照", ""]
    trace = r["trace"]
    if trace:
        lines += [f"同步 P99 为 {trace['p99_ms']} ms，较模型相差 {trace['delta_ms']} ms。",
                  "", "|时间戳（ms）|最大延迟（ms）|", "|---:|---:|"]
        lines.extend(f"|{m['timestamp_ms']}|{m['max_ms']}|" for m in trace["maxima"])
    else:
        lines.append("未提供同步样本。")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 单次调用", "", "|调用|编解码开销（ms）|样本数|含开销 P99（ms）|",
              "|---|---:|---:|---:|"]
    lines.extend(f"|`{c['id']}`|{c['overhead_ms']}|{c['samples']}|{c['p99_ms']}|" for c in r["calls"])
    lines += ["", "## 并行最大值累计分布", "", "|延迟（ms）|累计概率|", "|---:|---:|"]
    lines.extend(f"|{p['ms']}|{p['probability']}|" for p in r["max_cdf"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏模拟")
    source.add_argument("--input", type=Path, help="本地 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警返回 2")
    try:
        args = parser.parse_args(argv)
        data = demo() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
