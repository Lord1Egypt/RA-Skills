#!/usr/bin/env python3
"""OLTP 分片设计离线审计。"""

import argparse
from bisect import bisect_left
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re
import sys

TITLE = "分布式数据库分库分表 Sharding Key 热点倾斜、跨分片广播放大与扩容迁移量审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本辅助工具仅按输入样本和路由假设测算，不构成最终审计结论或上线批准。"
ZERO, HUNDRED = D(0), D(100)
WARN, CRITICAL = D(2), D(5)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象须恰含字段 {names}")


def array(value, limit=100000, minimum=1):
    if not isinstance(value, list) or not minimum <= len(value) <= limit:
        raise ValueError(f"数组长度须在 {minimum} 至 {limit} 之间")
    return value


def identifier(value):
    if (not isinstance(value, str) or not re.fullmatch("[A-Za-z_][A-Za-z_0-9]{0,63}", value)
            or value.lower() in ("nan", "inf", "infinity")):
        raise ValueError("标识符无效")
    return value


def unique(value, seen):
    if value in seen:
        raise ValueError("标识符或键值重复")
    seen.add(value)
    return value


def number(value, label, minimum=ZERO, maximum=D("99999999999999999999"), integer=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{label} 类型错误")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,20}(?:\.[0-9]{1,9})?", value):
        raise ValueError(f"{label} 需要普通十进制数")
    n = D(value)
    if (not n.is_finite() or not minimum <= n <= maximum or n.as_tuple().exponent < -9
            or (integer and n != n.to_integral_value())):
        raise ValueError(f"{label} 超界、精度过高或非所需整数")
    return n if n else ZERO


def fmt(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def ratio(a, b):
    return fmt((a / b).quantize(D("0.000000001"), rounding=ROUND_HALF_UP)) if b else None


def pct(a, b):
    return ratio(a * HUNDRED, b)


def ring(tokens, size):
    positions, owners = [], []
    for item in array(tokens):
        fields(item, "token shard")
        token = number(item["token"], "token", integer=True)
        owner = number(item["shard"], "shard", maximum=size - 1, integer=True)
        if positions and token <= positions[-1]:
            raise ValueError("环位置必须严格递增")
        positions.append(token)
        owners.append(owner)
    if len(set(owners)) != size:
        raise ValueError("环必须覆盖每个分片")
    return positions, owners


def locate(h, topology):
    positions, owners = topology
    i = bisect_left(positions, h)
    return owners[i] if i < len(positions) else owners[0]


def movement(keys, n, m, tokens):
    expanded = ring(tokens, m)
    retained = [(t, s) for t, s in zip(*expanded) if s < n]
    old = tuple(zip(*retained))
    count = D(len(keys))
    total = sum((gb for _, gb in keys), ZERO)
    result = dict(keys=fmt(count), gb=fmt(total))
    for method in ("modulo", "consistent"):
        moved = volume = ZERO
        for h, gb in keys:
            changed = (h % n != h % m if method == "modulo"
                       else locate(h, old) != locate(h, expanded))
            if changed:
                moved += 1
                volume += gb
        result[method] = dict(moved_keys=fmt(moved), moved_key_pct=pct(moved, count),
                              moved_gb=fmt(volume), moved_gb_pct=pct(volume, total))
    return result


def distribution(values, name, metric, alerts):
    size = D(len(values))
    total = sum(values, ZERO)
    weighted = sum(((D(2) * i - size - 1) * v
                    for i, v in enumerate(sorted(values), 1)), ZERO)
    peak = max(values) * size
    # Compare before rounding, including when the displayed ratio rounds to the limit.
    if peak > WARN * total:
        level = "CRITICAL" if peak > CRITICAL * total else "WARN"
        alerts.append(dict(level=level, candidate=name, code=metric.upper() + "_HOTSPOT"))
    return dict(total=fmt(total), gini=ratio(weighted, size * total),
                max_mean=ratio(peak, total))


def candidate(obj, n, seen, alerts):
    fields(obj, "name routing monotonic_writes bounds keys")
    name = unique(identifier(obj["name"]), seen)
    routing = obj["routing"]
    increasing = obj["monotonic_writes"]
    if routing not in ("range", "modulo") or type(increasing) is not bool:
        raise ValueError("routing 或 monotonic_writes 无效")
    length = int(n) - 1 if routing == "range" else 0
    bounds = [number(b, "bounds", integer=True) for b in array(obj["bounds"], length, length)]
    if any(a >= b for a, b in zip(bounds, bounds[1:])):
        raise ValueError("范围上界必须严格递增")
    rows, rates = [ZERO] * int(n), [ZERO] * int(n)
    distinct, samples = set(), []
    for item in array(obj["keys"]):
        fields(item, "value hash rows qps gb")
        value = unique(number(item["value"], "value", integer=True), distinct)
        h = number(item["hash"], "hash", integer=True)
        i = bisect_left(bounds, value) if routing == "range" else int(h % n)
        rows[i] += number(item["rows"], "rows", minimum=1, integer=True)
        rates[i] += number(item["qps"], "qps")
        samples.append((h, number(item["gb"], "gb", minimum=D("0.000000001"))))
    if routing == "range" and increasing:
        alerts.append(dict(level="WARN", candidate=name, code="MONOTONIC_RANGE_WRITE"))
    row_stats = distribution(rows, name, "rows", alerts)
    rate_stats = distribution(rates, name, "qps", alerts)
    total_rows, total_rate = D(row_stats["total"]), D(rate_stats["total"])
    shards = [dict(shard=fmt(D(i)), rows=fmt(r), row_pct=pct(r, total_rows),
                   qps=fmt(q), qps_pct=pct(q, total_rate))
              for i, (r, q) in enumerate(zip(rows, rates))]
    return dict(name=name, routing=routing, cardinality=fmt(D(len(distinct))),
                monotonic_writes=increasing, rows=row_stats, qps=rate_stats, shards=shards), samples


def workload(patterns, chosen, n):
    seen, detail = set(), []
    total = missing = tx = distributed = ZERO
    for p in array(patterns):
        fields(p, "id qps equal_keys transaction")
        pid = unique(identifier(p["id"]), seen)
        q = number(p["qps"], "qps", minimum=D("0.000000001"))
        keys = set()
        for k in array(p["equal_keys"], 128, 0):
            unique(identifier(k), keys)
        kind = p["transaction"]
        if kind not in ("none", "local", "2pc"):
            raise ValueError("transaction 无效")
        scatter = chosen not in keys
        total += q
        if scatter:
            missing += q
        if kind != "none":
            tx += q
        if kind == "2pc":
            distributed += q
        fanout = n if scatter else D(1)
        detail.append(dict(id=pid, missing_key=scatter, fanout=fmt(fanout), shard_qps=fmt(q * fanout)))
    physical = total + missing * (n - 1)
    return dict(patterns=detail, query_qps=fmt(total), missing_qps=fmt(missing),
                missing_pct=pct(missing, total), shard_qps=fmt(physical),
                amplification=ratio(physical, total), transaction_qps=fmt(tx),
                two_pc_qps=fmt(distributed), two_pc_pct=pct(distributed, tx))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 90, ROUND_HALF_UP
        fields(data, "n m chosen candidates patterns ring")
        n = number(data["n"], "n", 2, 4095, True)
        m = number(data["m"], "m", n + 1, 4096, True)
        chosen = identifier(data["chosen"])
        reports, seen, alerts = [], set(), []
        selected = None
        for obj in array(data["candidates"], 32):
            report, samples = candidate(obj, n, seen, alerts)
            reports.append(report)
            if report["name"] == chosen:
                selected = samples
        if selected is None:
            raise ValueError("chosen 必须引用已有候选键")
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, warn_gt=fmt(WARN),
                    critical_gt=fmt(CRITICAL), n=fmt(n), m=fmt(m), chosen=chosen,
                    candidates=reports, workload=workload(data["patterns"], chosen, n),
                    movement=movement(selected, n, m, data["ring"]), alerts=alerts)


def build_demo_data():
    def sample(i, q):
        return dict(value=i, hash=i, rows=100, qps=q, gb="0.25")

    return dict(n=6, m=8, chosen="tenant",
                candidates=[
                    dict(name="tenant", routing="modulo", monotonic_writes=False, bounds=[],
                         keys=[sample(i, 89 if i == 7 else 1) for i in range(12)]),
                    dict(name="sequence", routing="range", monotonic_writes=True,
                         bounds=[1, 3, 5, 7, 9],
                         keys=[sample(i, 9 if i < 4 else 8) for i in range(12)])],
                patterns=[dict(id="lookup", qps=80, equal_keys=["tenant"], transaction="local"),
                          dict(id="batch", qps=10, equal_keys=[], transaction="2pc"),
                          dict(id="summary", qps=10, equal_keys=[], transaction="none")],
                ring=[dict(token=i, shard=i) for i in range(8)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"{POLICY}，峰均比 > {r['warn_gt']} 告警，> {r['critical_gt']} 严重。", "",
             "## 风险提示", ""]
    # identifier() excludes backticks and whitespace, so one code delimiter suffices.
    lines.extend(f"- **{a['level']}** `{a['candidate']}` · {a['code']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "比例保留至多九位小数，— 表示分母为零。"]
    for c in r["candidates"]:
        lines += ["", f"## `{c['name']}` · {c['routing']} · 基数 {c['cardinality']}", ""]
        for key, label in (("rows", "行数"), ("qps", "QPS")):
            s = c[key]
            lines.append(f"- {label}合计 {s['total']}，基尼系数 {s['gini'] or '—'}，峰均比 {s['max_mean'] or '—'}")
        lines += ["", "|分片|行数|行占比 %|QPS|QPS 占比 %|", "|---:|---:|---:|---:|---:|"]
        lines.extend(f"|{s['shard']}|{s['rows']}|{s['row_pct']}|{s['qps']}|{s['qps_pct'] or '—'}|"
                     for s in c["shards"])
    w, v = r["workload"], r["movement"]
    lines += ["", f"## 广播与事务 · `{r['chosen']}`", "",
              f"查询 {w['query_qps']} QPS，缺键 {w['missing_qps']} QPS（{w['missing_pct']}%），"
              f"分片合计 {w['shard_qps']} QPS，放大 {w['amplification']} 倍。", "",
              f"事务 {w['transaction_qps']} QPS，2PC {w['two_pc_qps']} QPS，"
              f"占比 {w['two_pc_pct'] + '%' if w['two_pc_pct'] else '—'}。", ""]
    lines.extend(f"- `{p['id']}` 扇出 {p['fanout']}，分片 QPS {p['shard_qps']}" for p in w["patterns"])
    lines += ["", f"## 扩容模拟 {r['n']} → {r['m']} · {v['keys']} 键，共 {v['gb']} GB", ""]
    for key, label in (("modulo", "取模"), ("consistent", "一致性哈希")):
        a = v[key]
        lines.append(f"- {label}迁移 {a['moved_keys']} 键（{a['moved_key_pct']}%），"
                     f"{a['moved_gb']} GB（{a['moved_gb_pct']}%）。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_json_decimal(token):
    # A zero with no remaining fractional places needs no Decimal exponent.
    match = re.fullmatch(r"-?0(?:\.(0+))?[eE]\+?([0-9]+)", token)
    if match:
        places = len(match[1] or "")
        exponent = match[2].lstrip("0") or "0"
        # Compare lengths first so even a huge exponent never needs a huge int.
        if len(exponent) > len(str(places)) or int(exponent) >= places:
            return ZERO
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    # Check the raw argument before Path normalizes "./-" to "-".
    source.add_argument("--input")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            (sys.stdin.read().removeprefix("\ufeff") if args.input == "-"
             else Path(args.input).read_text(encoding="utf-8-sig")), object_pairs_hook=unique_object,
            parse_float=parse_json_decimal, parse_int=D, parse_constant=D)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())

