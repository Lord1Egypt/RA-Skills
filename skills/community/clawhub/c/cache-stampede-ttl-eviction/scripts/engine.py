#!/usr/bin/env python3
"""离线缓存过期与淘汰风险审计。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "分布式缓存雪崩（Stampede）、TTL 抖动防同步过期与淘汰抖动内存碎片审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅作辅助分析，不构成最终审计结论。风险需结合实际负载和系统指标复核。"
ZERO, ONE, WINDOW = D("0"), D("1"), D("60")
LIMIT = D("999999999999999999")
DEFAULTS = dict(cliff_keys=D("1000"), amplification=D("2"), hit_floor=D("0.9"),
                eviction_limit=ONE, frag_floor=ONE, frag_ceiling=D("1.5"),
                byte_cap=D("1048576"), element_cap=D("10000"))


def number(value, key, *, whole=False, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 数字格式错误")
    n = D(value)
    if (not n.is_finite() or not ZERO <= n <= LIMIT or n.as_tuple().exponent < -6
            or (positive and not n) or (whole and n != n.to_integral_value())):
        raise ValueError(f"{key} 数值越界、精度或整数约束错误")
    return n if n else ZERO


def fixed(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def ratio(a, b):
    if not b:
        return None
    return fixed((a / b).quantize(D("0.000001"), rounding=ROUND_HALF_UP))


def fields(obj, required, optional=()):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional):
        raise ValueError(f"字段缺失或多余，必填字段为 {required}")


def policy_values(raw):
    fields(raw, "", DEFAULTS)
    values = {}
    for key, default in DEFAULTS.items():
        whole = key in ("cliff_keys", "byte_cap", "element_cap")
        values[key] = number(raw.get(key, default), key, whole=whole, positive=True)
    if (values["cliff_keys"] <= ONE or values["amplification"] <= ONE
            or values["hit_floor"] > ONE or values["frag_floor"] >= values["frag_ceiling"]):
        raise ValueError("策略阈值冲突")
    return values


def rows(data, name, schema, seen):
    items = data[name]
    if not isinstance(items, list) or len(items) > 10000:
        raise ValueError(f"{name} 应为不超过 10000 项的数组")
    for row in items:
        fields(row, "id " + schema)
        ident = row["id"]
        if (not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", ident)
                or ident in seen or ident.lower() in ("nan", "inf", "infinity")):
            raise ValueError(f"{name} 标识无效或重复")
        seen.add(ident)
        yield row


def flag(row, key):
    if not isinstance(row[key], bool):
        raise ValueError(f"{key} 必须为布尔值")
    return row[key]


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "metrics ttl_histogram warm_batches keys", ("policy",))
    p = policy_values(data.get("policy", {}))
    alerts = []

    def alert(level, code, target, message):
        alerts.append(dict(level=level, code=code, target=target, message=message))

    m = data["metrics"]
    fields(m, "hits misses evicted_per_sec expired_per_sec mem_fragmentation_ratio")
    hits = number(m["hits"], "hits", whole=True)
    misses = number(m["misses"], "misses", whole=True)
    ev = number(m["evicted_per_sec"], "evicted_per_sec")
    ex = number(m["expired_per_sec"], "expired_per_sec")
    frag = number(m["mem_fragmentation_ratio"], "mem_fragmentation_ratio", positive=True)
    metrics = dict(hits=fixed(hits), misses=fixed(misses), hit_ratio=ratio(hits, hits + misses),
                   evicted_per_sec=fixed(ev), expired_per_sec=fixed(ex),
                   eviction_ratio=ratio(ev, ex), mem_fragmentation_ratio=fixed(frag))
    if hits < p["hit_floor"] * (hits + misses):
        alert("WARN", "LOW_HIT", "metrics", "命中率偏低，复核热点覆盖和失效策略。")
    if ev > p["eviction_limit"] * ex:
        alert("WARN", "EVICTION_THRASH", "metrics", "淘汰压力偏高，检查容量和淘汰策略。")
    if frag < p["frag_floor"]:
        alert("CRITICAL", "SWAP_RISK", "metrics", "存在换页抖动风险，核对驻留内存和交换区。")
    elif frag > p["frag_ceiling"]:
        alert("WARN", "FRAGMENTATION", "metrics", "碎片率偏高，检查分配器和内存回收。")

    seen, groups = set(), {}
    for name, schema in (("ttl_histogram", "ttl_sec count jittered"),
                         ("warm_batches", "warm_sec ttl_sec count jittered")):
        previous = ZERO
        for row in rows(data, name, schema, seen):
            ttl = number(row["ttl_sec"], "ttl_sec", whole=True, positive=True)
            warm = number(row.get("warm_sec", ZERO), "warm_sec", whole=True)
            stamp = ttl if name == "ttl_histogram" else warm
            if stamp < previous:
                raise ValueError(f"{name} 时间必须非递减")
            previous = stamp
            start = ((warm + ttl) // WINDOW) * WINDOW
            group = groups.setdefault(start, dict(total=ZERO, unjittered=ZERO, ids=[]))
            count = number(row["count"], "count", whole=True, positive=True)
            group["total"] += count
            if not flag(row, "jittered"):
                group["unjittered"] += count
            group["ids"].append(row["id"])

    buckets = []
    for start, group in sorted(groups.items()):
        n = group["unjittered"]
        band = None
        if n >= p["cliff_keys"]:
            # 每个目标桶最多安排 cliff_keys - 1 个未抖动键。
            band = ((n - ONE) // (p["cliff_keys"] - ONE) + ONE) * WINDOW - ONE
            alert("CRITICAL", "TTL_CLIFF", fixed(start),
                  f"同步过期风险，建议对未抖动键独立随机增加 0 至 {fixed(band)} 秒并复核分布。")
        buckets.append(dict(start_sec=fixed(start), end_exclusive_sec=fixed(start + WINDOW),
                            ids=group["ids"], total=fixed(group["total"]), unjittered=fixed(n),
                            jitter_max_sec=fixed(band) if band is not None else None))

    keys = []
    for row in rows(data, "keys", "qps db_rebuild_sec singleflight mutex bytes elements", seen):
        ident = row["id"]
        factor = number(row["qps"], "qps") * number(row["db_rebuild_sec"], "db_rebuild_sec")
        single, mutex = flag(row, "singleflight"), flag(row, "mutex")
        size = number(row["bytes"], "bytes", whole=True, positive=True)
        count = number(row["elements"], "elements", whole=True)
        shards = max((size - ONE) // p["byte_cap"], (count - ONE) // p["element_cap"]) + ONE
        if factor >= p["amplification"] and not (single or mutex):
            alert("CRITICAL", "HOT_MISS", ident, "并发回源风险，建议合并请求或加互斥锁。")
        if shards > ONE:
            alert("WARN", "BIG_KEY", ident, f"可能阻塞事件循环，建议均衡拆为至少 {fixed(shards)} 片。")
        keys.append(dict(id=ident, amplification=fixed(factor), protected=single or mutex,
                         bytes=fixed(size), elements=fixed(count), shards=fixed(shards)))
    return dict(policy=POLICY, disclaimer=NOTICE, thresholds={k: fixed(v) for k, v in p.items()},
                metrics=metrics, buckets=buckets, keys=keys, alerts=alerts)


def render_markdown(r):
    m = r["metrics"]
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"## 策略（{r['policy']}）", "",
             "，".join(f"{k}={v}" for k, v in r["thresholds"].items()), "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}（{a['target']}）{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 缓存指标", "",
              f"命中 {m['hits']}，未命中 {m['misses']}，命中率 {m['hit_ratio'] or '无样本'}。",
              f"每秒淘汰 {m['evicted_per_sec']}，每秒过期 {m['expired_per_sec']}，"
              f"淘汰过期比 {m['eviction_ratio'] or '分母为零'}，碎片率 {m['mem_fragmentation_ratio']}。",
              "", "## 过期分布", "", "|时间段（秒）|来源|总键数|未抖动|建议增加秒数|", "|---|---|---:|---:|---|"]
    for b in r["buckets"]:
        band = "0 至 " + b["jitter_max_sec"] if b["jitter_max_sec"] else "—"
        lines.append(f"|[{b['start_sec']}, {b['end_exclusive_sec']})|{', '.join(b['ids'])}|"
                     f"{b['total']}|{b['unjittered']}|{band}|")
    lines += ["", "## 键审计", "", "|键|回源放大因子|有保护|字节|元素|建议分片数|", "|---|---:|---|---:|---:|---:|"]
    for k in r["keys"]:
        lines.append(f"|{k['id']}|{k['amplification']}|{'是' if k['protected'] else '否'}|"
                     f"{k['bytes']}|{k['elements']}|{k['shards']}|")
    return "\n".join(lines)


def build_demo_data():
    return dict(metrics=dict(hits=930, misses=70, evicted_per_sec=9, expired_per_sec=3,
                             mem_fragmentation_ratio="1.6"),
                ttl_histogram=[dict(id="base", ttl_sec=120, count=700, jittered=False),
                               dict(id="spread", ttl_sec=240, count=200, jittered=True)],
                warm_batches=[dict(id="batch", warm_sec=30, ttl_sec=100, count=500, jittered=False)],
                keys=[dict(id="hot", qps=80, db_rebuild_sec="0.25", singleflight=False,
                           mutex=False, bytes=3000000, elements=12000),
                      dict(id="safe", qps=80, db_rebuild_sec="0.25", singleflight=True,
                           mutex=False, bytes=256, elements=0)])


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def literal(token):
    return number(token, "JSON 数字")


def decode(raw):
    return json.loads(raw, parse_int=literal, parse_float=literal, parse_constant=literal,
                      object_pairs_hook=unique)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数错误，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else decode(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}" if type(exc) is ValueError else "[ERROR] 无法读取或解析输入",
              file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
