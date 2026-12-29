#!/usr/bin/env python3
"""向量索引容量与分片核算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "向量数据库（HNSW / IVF-PQ）索引内存占用、量化压缩比、分片规划与 OOM 风险核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作容量规划辅助工具，不构成最终审计结论或性能承诺。并发与时延须经压测验证。"
GB = D("1000000000")
ONE = D(1)
ZERO = D(0)
LIMIT = D("1000000000000")
DEFAULTS = dict(upper_factor="1.1", headroom="1.5", shard_bytes=0, max_multiple=4)
REQUIRED = set("id n dim m pq_parts nlist payload_bytes node_gb shards replicas "
               "target_qps latency_ms concurrency price_per_gb".split())
FRACTIONAL = set("upper_factor headroom max_multiple target_qps latency_ms price_per_gb node_gb".split())
NONNEGATIVE = {"payload_bytes", "price_per_gb", "shard_bytes"}


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 类型错误")
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,12})(?:\.[0-9]{1,9})?", str(value)):
        raise ValueError(f"{key} 须为普通十进制数，最多九位小数")
    x = D(value)
    if not ZERO <= x <= LIMIT or (not x and key not in NONNEGATIVE):
        raise ValueError(f"{key} 超出范围")
    if key not in FRACTIONAL and x != x // ONE:
        raise ValueError(f"{key} 应为整数")
    if key in ("headroom", "upper_factor", "max_multiple") and x < ONE:
        raise ValueError(f"{key} 不得小于 1")
    return x or ZERO


def validate(row):
    if not isinstance(row, dict) or not REQUIRED <= row.keys() <= REQUIRED.union(DEFAULTS):
        raise ValueError("场景字段缺失或多余")
    name = row["id"]
    if not isinstance(name, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,31}", name):
        raise ValueError("场景 id 无效")
    p = {k: number(v, k) for k, v in {**DEFAULTS, **row}.items() if k != "id"}
    if p["dim"] % p["pq_parts"]:
        raise ValueError("dim 必须能被 pq_parts 整除")
    if max(p["shards"], p["nlist"]) > p["n"]:
        raise ValueError("shards 和 nlist 不得超过 n")
    return p


def ceil_div(a, b):
    return a // b + (ONE if a % b else ZERO)


def fixed(x):
    return format(x, "f")


def plan(p, name, vector, links, codes, book, copies):
    n, s, r = p["n"], p["shards"], p["replicas"]
    cap = p["node_gb"] * GB
    factor = p["headroom"]
    overhead = p["shard_bytes"]
    unit = vector + links + codes + p["payload_bytes"]
    # 先取可容纳的整字节，再扣除每片常驻开销，避免用舍入后的 GB 反推。
    available = cap // factor - book - overhead
    slots = available // unit if available > ZERO else ZERO
    minimum = ceil_div(n, slots) if slots else None
    small, extra = divmod(n, s)
    large = ceil_div(n, s)

    def stored(count):
        return ceil_div(unit * count, ONE) + book

    def peak(count):
        return ceil_div((stored(count) + overhead) * factor, ONE)

    disk = ((s - extra) * stored(small) + extra * stored(large)) * r
    ram = disk + overhead * s * r
    cluster = ((s - extra) * peak(small) + extra * peak(large)) * r
    node = peak(large)
    issues = []
    if node > cap:
        issues.append("NODE_OOM")
    if minimum and s > minimum * p["max_multiple"]:
        issues.append("OVER_SHARDED")
    if r < copies:
        issues.append("QPS_SHORTFALL")
    if name == "IVF-PQ" and small < p["nlist"]:
        issues.append("SPARSE_LISTS")
    return dict(
        method=name, vector_bytes=n * vector, graph_bytes=disk / r - s * book
        - n * (vector + codes + p["payload_bytes"]),
        code_bytes=n * codes, book_bytes_per_shard=book,
        payload_bytes=n * p["payload_bytes"], disk_gb=disk / GB,
        ram_gb=ram / GB, peak_gb=cluster / GB, node_peak_gb=node / GB,
        compression=(n * p["dim"] * D(4) * r / ram).quantize(D("0.000000001")),
        monthly_cost=(cluster * p["price_per_gb"] / GB).quantize(D("0.01")),
        min_shards=minimum, min_replicas=copies,
        alerts=[dict(level="WARNING" if code == "SPARSE_LISTS" else "CRITICAL",
                     code=code) for code in issues])


def scenario(row, p):
    d = p["dim"]
    links = p["m"] * D(2) * D(4) * p["upper_factor"]
    book = (p["nlist"] + D(256)) * d * D(4)
    copies = ceil_div(p["target_qps"] * p["latency_ms"], D(1000) * p["concurrency"])
    methods = [
        ("Flat", d * D(4), ZERO, ZERO, ZERO),
        ("HNSW-FP32", d * D(4), links, ZERO, ZERO),
        ("HNSW-FP16", d * D(2), links, ZERO, ZERO),
        ("HNSW-SQ8", d, links, ZERO, ZERO),
        ("HNSW-Binary", ceil_div(d, D(8)), links, ZERO, ZERO),
        ("IVF-PQ", ZERO, ZERO, p["pq_parts"], book),
    ]
    return dict(id=row["id"], parameters=p,
                plans=[plan(p, *method, copies) for method in methods])


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"scenarios"}:
        raise ValueError("根对象仅允许 scenarios")
    rows = data["scenarios"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
        raise ValueError("scenarios 需要 1 至 100 个场景")
    with localcontext() as ctx:
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        seen = set()
        results = []
        for row in rows:
            p = validate(row)
            if row["id"] in seen:
                raise ValueError("场景 id 重复")
            seen.add(row["id"])
            results.append(scenario(row, p))
        return dict(policy=POLICY, disclaimer=NOTICE, scenarios=results)


def demo():
    return dict(scenarios=[dict(id="rag_demo", n=10000000, dim=768, m=32,
                                pq_parts=96, nlist=4096, payload_bytes=80,
                                node_gb=16, shards=2, replicas=2, target_qps=600,
                                latency_ms=40, concurrency=16, price_per_gb="3.5",
                                shard_bytes=64000000)])


def markdown(report):
    lines = [f"# {TITLE}", "", f"所有规划参数均为{POLICY}。{NOTICE}", "",
             "按当前部署汇总，单节点取最大片。月费按峰值计，副本含主本。"]
    for item in report["scenarios"]:
        p = item["parameters"]
        lines += ["", "## " + item["id"], "",
                  f"分片 {fixed(p['shards'])}，每片副本 {fixed(p['replicas'])}，"
                  f"节点上限 {fixed(p['node_gb'])} GB，峰值系数 {fixed(p['headroom'])}，"
                  f"目标 {fixed(p['target_qps'])} QPS，预算 {fixed(p['latency_ms'])} ms。", "",
                  "|方案|常驻 GB|峰值 GB|单节点峰值 GB|磁盘 GB|压缩倍数|月费（元）|最少片|最少副本|风险|",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
        for plan_row in item["plans"]:
            values = [fixed(plan_row[k]) if plan_row[k] is not None else "无可行解"
                      for k in ("ram_gb", "peak_gb", "node_peak_gb", "disk_gb",
                                "compression", "monthly_cost", "min_shards", "min_replicas")]
            risk = "、".join(a["level"] + " " + a["code"] for a in plan_row["alerts"])
            lines.append("|" + "|".join([plan_row["method"], *values, risk or "正常"]) + "|")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def literal(token):
    if not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("不接受指数或非有限数")
    return token


def read_input(path):
    raw = sys.stdin.buffer.read() if path == "-" else Path(path).read_bytes()
    return json.loads(raw.decode("utf-8-sig"), parse_float=literal, parse_int=literal,
                      parse_constant=literal, object_pairs_hook=unique)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = calculate(demo() if args.demo else read_input(args.input))
        print(markdown(report) if args.format == "md" else
              json.dumps(report, ensure_ascii=False, default=fixed, indent=2))
    except (OSError, UnicodeError, RecursionError, DecimalException, json.JSONDecodeError):
        print("[ERROR] 无法读取或解析输入", file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"[ERROR] {error}", file=sys.stderr)
        return 1
    critical = any(a["level"] == "CRITICAL" for item in report["scenarios"]
                   for row in item["plans"] for a in row["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
