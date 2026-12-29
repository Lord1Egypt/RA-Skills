#!/usr/bin/env python3
"""比较缓存、异步批处理和级联推理的独立收益。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "大模型 Prompt Caching 缓存命中收益、异步 Batch API 与大小模型级联路由 ROI 优化器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，非最终审计结论。三方案独立对比实时大模型，节省额不可相加。"
ZERO, ONE, K, M = map(D, ("0", "1", "1000", "1000000"))
BATCH_RATE = D("0.5")
PARAMS = ("input_per_m output_per_m small_input_per_m small_output_per_m "
          "frontier_ms small_ms queue_ms critical_loss_ratio")
WORK = ("requests input_tokens output_tokens prefix_tokens interval_ms ttl_ms "
        "write_x read_x reuse_ratio sla_ms easy_ratio fallback_ratio")


def plain(value):
    if not value:
        return "0"
    s = format(value, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def ratio(a, b):
    return (a / b).quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)


def number(value, key="JSON"):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.as_tuple().exponent < -8 or value.adjusted() > 11:
            raise ValueError(f"{key} 格式或精度无效")
    elif not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,8})?", str(value)):
        raise ValueError(f"{key} 格式或精度无效")
    n = D(value)
    if n < ZERO or (key.endswith("_ratio") and n > ONE):
        raise ValueError(f"{key} 超出范围")
    if (key.endswith("_tokens") or key == "requests") and n != n.to_integral_value():
        raise ValueError(f"{key} 需要整数")
    return n or ZERO


def values(obj, keys, extra):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()) | {extra}:
        raise ValueError(f"字段须完整且无多余项，要求 {keys} {extra}")
    return {key: number(obj[key], key) for key in keys.split()}


def scenario(w, p, alerts):
    a = values(w, WORK, "id")
    n, i, o, prefix = (a[k] for k in ("requests", "input_tokens", "output_tokens", "prefix_tokens"))
    write, read = a["write_x"], a["read_x"]
    if not n or not i or prefix > i or not a["ttl_ms"] or not a["interval_ms"]:
        raise ValueError("请求量、输入、TTL 和间隔须为正，前缀不能超过输入")
    if write < ONE or read >= ONE:
        raise ValueError("要求 write_x ≥ 1 且 read_x < 1")

    def alert(level, code, message):
        alerts.append(dict(id=w["id"], level=level, code=code, message=message))

    def unit(in_price, out_price):
        return (i * in_price + o * out_price) / M

    big = unit(p["input_per_m"], p["output_per_m"])
    small = unit(p["small_input_per_m"], p["small_output_per_m"])
    base = big * n
    # Rolling TTL. The first request always writes a nonempty prefix.
    hits = ZERO
    if prefix and a["interval_ms"] < a["ttl_ms"]:
        hits = (n - ONE) * a["reuse_ratio"]
    writes = n - hits if prefix else ZERO
    delta = prefix * p["input_per_m"] / M * (
        writes * (write - ONE) - hits * (ONE - read))
    if delta > ZERO:
        level = "CRITICAL" if delta >= base * p["critical_loss_ratio"] else "WARN"
        alert(level, "CACHE_LOSS", "缓存写入溢价超过读取收益，建议关闭缓存或提高复用率。")
    cache = dict(prefix_ratio=ratio(prefix, i), hits=hits, writes=writes,
                 hit_ratio=ratio(hits, n),
                 break_even_ratio=ratio(write - ONE, write - read) if prefix else None,
                 break_even_exact=f"{plain(write - ONE)}/{plain(write - read)}" if prefix else None,
                 cost=base + delta, savings=-delta)

    latency = p["frontier_ms"]
    queue_cap = a["sla_ms"] - latency
    eligible = p["queue_ms"] <= queue_cap
    if queue_cap < ZERO:
        alert("CRITICAL", "SLA_CONFLICT", "实时大模型也超时，需调整服务方案。")
    saved = base * (ONE - BATCH_RATE) if eligible else ZERO
    batch = dict(queue_cap_ms=queue_cap, batch_requests=n if eligible else ZERO,
                 realtime_requests=ZERO if eligible else n, cost=base - saved, savings=saved)

    easy = a["easy_ratio"]
    escalated = easy * a["fallback_ratio"]
    big_share = ONE - easy + escalated
    blended = easy * small + big_share * big
    mean = easy * p["small_ms"] + big_share * latency
    worst = max(latency if easy < ONE else ZERO, p["small_ms"] if easy else ZERO,
                p["small_ms"] + latency if escalated else ZERO)
    if blended > big:
        alert("WARN", "ROUTER_LOSS", "级联成本高于直接调用大模型。")
    if worst > a["sla_ms"]:
        alert("WARN", "ROUTER_SLA", "级联存在超时路径，建议保留实时基准并复核。")
    router = dict(escalated_requests=n * escalated, fallback_tax_per_1k=K * escalated * big,
                  cost_per_1k=K * blended, mean_ms=mean, worst_ms=worst,
                  cost=n * blended, savings=n * (big - blended),
                  savings_ratio=ratio(big - blended, big))
    return dict(id=w["id"], baseline=base, cache=cache, batch=batch, router=router)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 120, ROUND_HALF_UP
        p = values(data, PARAMS, "workloads")
        if any(v == ZERO for k, v in p.items() if k != "queue_ms"):
            raise ValueError("价格、推理时延及严重亏损比例须为正")
        jobs = data["workloads"]
        if not isinstance(jobs, list) or not 1 <= len(jobs) <= 1000:
            raise ValueError("workloads 需要 1 至 1000 条记录")
        seen, rows, alerts = set(), [], []
        for job in jobs:
            key = job.get("id") if isinstance(job, dict) else None
            if not isinstance(key, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,31}", key) or key in seen:
                raise ValueError("负载 id 无效或重复")
            seen.add(key)
            rows.append(scenario(job, p, alerts))
        totals = dict(baseline=sum((r["baseline"] for r in rows), ZERO))
        for name in ("cache", "batch", "router"):
            totals[name + "_savings"] = sum((r[name]["savings"] for r in rows), ZERO)
        for key in ("batch_requests", "realtime_requests"):
            totals[key] = sum((r["batch"][key] for r in rows), ZERO)
        return dict(policy=POLICY, disclaimer=NOTICE, critical_loss_ratio=p["critical_loss_ratio"],
                    batch_rate=BATCH_RATE, queue_ms=p["queue_ms"], rows=rows, totals=totals, alerts=alerts)


def demo():
    warm = dict(id="shared", requests=1000, input_tokens=2000, output_tokens=200,
                prefix_tokens=1600, interval_ms=3000, ttl_ms=300000, write_x="1.25",
                read_x="0.10", reuse_ratio="0.9", sla_ms=90000000,
                easy_ratio="0.7", fallback_ratio="0.2")
    return dict(input_per_m=5, output_per_m=20, small_input_per_m=1, small_output_per_m=4,
                frontier_ms=800, small_ms=200, queue_ms=86400000, critical_loss_ratio="0.1",
                workloads=[warm, dict(warm, id="sparse", interval_ms=300000, sla_ms=900),
                           dict(warm, id="short", prefix_tokens=100, reuse_ratio=0, sla_ms=1200)])


def markdown(r):
    t = r["totals"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"价格、时延、路由比例和阈值均为{POLICY}。缓存增支严重线 {plain(r['critical_loss_ratio'])}，"
             f"批处理费率 {plain(BATCH_RATE)}，排队 {plain(r['queue_ms'])} ms。", "",
             f"实时基准 {plain(t['baseline'])}，缓存、批处理、级联分别节省 "
             + "、".join(plain(t[k + "_savings"]) for k in ("cache", "batch", "router"))
             + "（同一货币单位，负值为增支）。", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** `{a['id']}` {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    for row in r["rows"]:
        c, b, u = (row[k] for k in ("cache", "batch", "router"))
        lines += ["", f"## `{row['id']}`", "", "|方案|成本|节省|", "|---|---:|---:|",
                  f"|实时|{plain(row['baseline'])}|0|"]
        for label, plan in (("缓存", c), ("批处理分流", b), ("级联", u)):
            lines.append(f"|{label}|{plain(plan['cost'])}|{plain(plan['savings'])}|")
        lines += ["", f"- 缓存前缀占比 {plain(c['prefix_ratio'])}，命中率 {plain(c['hit_ratio'])}，"
                  f"保本命中率 {plain(c['break_even_ratio']) if c['break_even_ratio'] is not None else '不适用'}。",
                  f"- 可排队 {plain(b['queue_cap_ms'])} ms，批处理 {plain(b['batch_requests'])} 次，"
                  f"实时 {plain(b['realtime_requests'])} 次。",
                  f"- 级联每千次成本 {plain(u['cost_per_1k'])}，其中回退追加 {plain(u['fallback_tax_per_1k'])}，"
                  f"节省率 {plain(u['savings_ratio'])}，平均及最慢耗时 {plain(u['mean_ms'])} / {plain(u['worst_ms'])} ms。"]
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def parse(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_float=number,
                      parse_int=number, parse_constant=number)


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
        data = demo() if args.demo else parse(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, RecursionError, DecimalException) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2, default=plain, allow_nan=False))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
