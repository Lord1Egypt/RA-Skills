#!/usr/bin/env python3
"""共享 API 限流器的确定性到达序列回放。"""
import argparse
import json
import re
import sys
from collections import deque
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "API 限流算法（令牌桶/漏桶/滑动窗口）突发承载、边界双倍穿透与多租户公平性仿真器"
LABELS = {"fixed": "固定窗口", "sliding": "滑动日志", "token": "令牌桶", "leaky": "漏桶"}
ZERO, ONE = D(0), D(1)
PARAMS = ("window_s", "limit", "rate_qps", "burst", "safe_qps", "fairness_min")


def plain(value):
    return format(value, "f") if value else "0"


def ratio(a, b):
    return plain((a / b).quantize(D("0.00000001"), rounding=ROUND_HALF_UP))


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为数值")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,13}(?:\.[0-9]{1,9})?", value):
        raise ValueError(f"{key} 十进制格式错误")
    n = D(value)
    if not n.is_finite() or not ZERO <= n <= D("1000000000000") or n.as_tuple().exponent < -9:
        raise ValueError(f"{key} 超出范围或精度")
    if key != "time_s" and not n:
        raise ValueError(f"{key} 必须为正")
    if key in ("limit", "burst") and n != n.to_integral_value():
        raise ValueError(f"{key} 必须为整数")
    if key == "fairness_min" and n > ONE:
        raise ValueError("fairness_min 不得超过 1")
    return n.normalize() if n else ZERO


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("字段必须为 " + ", ".join(keys))


def timeline(rows):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100000:
        raise ValueError("requests 须有 1 至 100000 条")
    seen = set()
    last = ZERO
    for row in rows:
        fields(row, ("id", "tenant", "time_s"))
        for key in ("id", "tenant"):
            if not isinstance(row[key], str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", row[key]):
                raise ValueError(f"{key} 标识无效")
        if row["id"] in seen:
            raise ValueError("请求 id 重复")
        seen.add(row["id"])
        t = number(row["time_s"], "time_s")
        if t < last:
            raise ValueError("time_s 须非递减")
        last = t
        yield t, row["tenant"]


def expire(log, cutoff):
    while log and log[0] <= cutoff:
        log.popleft()


def calculate(data):
    with localcontext() as ctx:
        # 输入最多 13 位整数、9 位小数，桶增量乘积和公平性比较均可精确表示。
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return simulate(data)


def simulate(data):
    fields(data, (*PARAMS, "requests"))
    params = {k: number(data[k], k) for k in PARAMS}
    window, limit, rate, burst, safe, minimum = params.values()
    totals = {}
    accepted = {name: {} for name in LABELS}
    sliding, fixed_log = deque(), deque()
    bucket_id = None
    used = last = water = peak = ZERO
    tokens = burst
    peak_end = ZERO
    for t, tenant in timeline(data["requests"]):
        totals[tenant] = totals.get(tenant, ZERO) + ONE
        current = t // window
        if current != bucket_id:
            bucket_id, used = current, ZERO
        fixed_ok = used < limit
        if fixed_ok:
            used += ONE
            expire(fixed_log, t - window)
            fixed_log.append(t)
            if D(len(fixed_log)) > peak:
                peak, peak_end = D(len(fixed_log)), t

        expire(sliding, t - window)
        sliding_ok = D(len(sliding)) < limit
        if sliding_ok:
            sliding.append(t)

        increment = (t - last) * rate
        last = t
        tokens = min(burst, tokens + increment)
        token_ok = tokens >= ONE
        if token_ok:
            tokens -= ONE
        water = max(ZERO, water - increment)
        leaky_ok = water + ONE <= burst
        if leaky_ok:
            water += ONE

        for name, ok in (("fixed", fixed_ok), ("sliding", sliding_ok),
                         ("token", token_ok), ("leaky", leaky_ok)):
            if ok:
                counts = accepted[name]
                counts[tenant] = counts.get(tenant, ZERO) + ONE

    alerts = []
    if peak > limit:
        level = "CRITICAL" if peak == limit * D(2) else "WARN"
        alerts.append(dict(level=level, code="BOUNDARY", target="fixed",
                           message=f"跨界放行 {plain(peak)}，超过单窗 {plain(limit)}。"))
    envelope = burst + rate
    if envelope > safe:
        alerts.append(dict(level="CRITICAL", code="DOWNSTREAM", target="token",
                           message="令牌桶满桶加一秒补充量超过下游安全 QPS。"))
    results = {}
    total = sum(totals.values(), ZERO)
    for name, counts in accepted.items():
        tenants = {}
        squares = ZERO
        for tenant, demand in totals.items():
            x = counts.get(tenant, ZERO)
            squares += x * x
            tenants[tenant] = dict(allowed=int(x), rejected_429=int(demand - x),
                                   throttle_rate=ratio(demand - x, demand))
        allowed = sum(counts.values(), ZERO)
        # 非空序列中四种算法都允许首个请求，分母严格为正。
        numerator = allowed * allowed
        denominator = D(len(totals)) * squares
        if numerator < minimum * denominator:
            alerts.append(dict(level="CRITICAL", code="FAIRNESS", target=name,
                               message=f"{LABELS[name]}放行分配不均，需排查共享配额争用。"))
        results[name] = dict(allowed=int(allowed), rejected_429=int(total - allowed),
                             jain=ratio(numerator, denominator),
                             jain_exact=f"{int(numerator)}/{int(denominator)}", tenants=tenants)
    return dict(policy="拟议 / PENDING_POLICY_PARAM",
                disclaimer="仅为辅助仿真工具，非最终审计结论，不能替代实际压测。",
                parameters={k: plain(v) for k, v in params.items()},
                request_count=int(total), algorithms=results,
                fixed_peak=dict(count=int(peak), end_s=plain(peak_end),
                                multiple=ratio(peak, limit), excess=int(max(ZERO, peak - limit))),
                burst_plus_rate_qps=plain(envelope), alerts=alerts)


def build_demo_data():
    events = [("0.99", "A"), ("0.99", "A"), ("1", "A"), ("1", "A"),
              ("1", "B"), ("2", "B")]
    return dict(window_s=1, limit=2, rate_qps=2, burst=2, safe_qps=3, fairness_min="0.8",
                requests=[dict(id=f"r{i}", time_s=t, tenant=k)
                          for i, (t, k) in enumerate(events)])


def render_markdown(r):
    p, peak = r["parameters"], r["fixed_peak"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"所有阈值均为{r['policy']}。",
             f"共 {r['request_count']} 次请求，每 {p['window_s']} 秒限 {p['limit']} 次。"
             f"桶容量 {p['burst']}，速率 {p['rate_qps']} QPS，公平性下限 {p['fairness_min']}。",
             "", "## 风险提示", "",
             f"固定窗口滚动峰值 {peak['count']} 次，首次截至 {peak['end_s']} 秒，"
             f"为限额的 {peak['multiple']} 倍，超额 {peak['excess']} 次。",
             f"令牌桶一秒预算 {r['burst_plus_rate_qps']} QPS，下游上限 {p['safe_qps']} QPS。", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} {a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 共享限流对比", "", "|算法|放行|HTTP 429|Jain 指数|精确分数|",
              "|---|---:|---:|---:|---:|"]
    details = ["", "## 租户明细", "", "|算法|租户|放行|HTTP 429|限流率|", "|---|---|---:|---:|---:|"]
    for name, a in r["algorithms"].items():
        lines.append(f"|{LABELS[name]}|{a['allowed']}|{a['rejected_429']}|{a['jain']}|{a['jain_exact']}|")
        for tenant, row in a["tenants"].items():
            details.append(f"|{LABELS[name]}|{tenant}|{row['allowed']}|{row['rejected_429']}|{row['throttle_rate']}|")
    return "\n".join(lines + details)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def reject_constant(_):
    raise ValueError("禁止非有限数")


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
            args.input.read_text(encoding="utf-8-sig"), parse_float=D, parse_int=D,
            parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
