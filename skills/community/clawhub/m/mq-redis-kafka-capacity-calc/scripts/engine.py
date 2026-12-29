#!/usr/bin/env python3
"""Redis 与消息队列容量核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, Inexact, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "Redis 内存/分片与 Kafka/MQ 分区容量、消费积压追平时间及磁盘留存核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为容量规划辅助工具，不构成最终审计结论。"
ZERO, ONE = D("0"), D("1")
POLICIES = ("noeviction", "allkeys-lru", "allkeys-lfu", "allkeys-random",
            "volatile-lru", "volatile-lfu", "volatile-random", "volatile-ttl")


def plain(n):
    if not n:
        return "0"
    value = format(n, "f")
    return value.rstrip("0").rstrip(".") if "." in value else value


def exact(a, b):
    """有限小数直接输出，循环小数保留精确分数。"""
    with localcontext() as ctx:
        ctx.clear_flags()
        result = a / b
        if not ctx.flags[Inexact]:
            return plain(result)
    while a != a.to_integral_value() or b != b.to_integral_value():
        a, b = a * 10, b * 10
    x, y = a, b
    while y:
        x, y = y, x % y
    return f"{plain(a / x)}/{plain(b / x)}"


def ceiling(a, b):
    whole, rest = divmod(a, b)
    return whole + ONE if rest else whole


def number(row, key, *, integer=False, positive=False, default=None):
    raw = row.get(key, default)
    if isinstance(raw, bool) or not isinstance(raw, (D, str, int)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(raw, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw):
        raise ValueError(f"{key} 格式错误")
    n = D(raw)
    if (not n.is_finite() or not ZERO <= n <= D("1e24")
            or not -12 <= n.as_tuple().exponent <= 24
            or (integer and n != n.to_integral_value()) or (positive and not n)):
        raise ValueError(f"{key} 数值范围、精度或整数约束错误")
    return n if n else ZERO


def fields(row, required, optional=""):
    keys = set(required.split()) | {"id"}
    if not keys <= row.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 id {required}，可选 {optional or '无'}")


def redis(row, alert):
    fields(row, "key_count avg_payload_bytes overhead_bytes shards maxmemory_bytes",
           "mem_fragmentation_ratio cow_factor replicas eviction_policy")
    keys = number(row, "key_count", integer=True)
    size = number(row, "avg_payload_bytes", positive=True) + number(row, "overhead_bytes")
    shards = number(row, "shards", positive=True, integer=True)
    limit = number(row, "maxmemory_bytes", positive=True, integer=True)
    frag = number(row, "mem_fragmentation_ratio", default="1.3")
    cow = number(row, "cow_factor", default="1")
    copies = ONE + number(row, "replicas", integer=True, default=0)
    if frag < ONE or not ONE <= cow <= D("2"):
        raise ValueError("碎片系数须至少为 1，写时复制系数须在 1 至 2 之间")
    policy = row.get("eviction_policy")
    if policy is not None and not isinstance(policy, str):
        raise ValueError("eviction_policy 类型错误")
    if not policy or not policy.strip():
        policy = None
        alert("CRITICAL", "MISSING_POLICY", "未配置淘汰策略")
    elif policy not in POLICIES:
        raise ValueError("不支持的淘汰策略")
    hottest = ceiling(keys, shards) * size
    if hottest >= limit:
        alert("CRITICAL", "MAXMEMORY", "最满分片逻辑用量达到或超过 maxmemory")
    capacity = ceiling(limit, size) - ONE
    minimum = ceiling(keys, capacity) if capacity else (None if keys else ZERO)
    return dict(logical_bytes=keys * size, busiest_bytes=hottest, maxmemory_bytes=limit,
                shards=shards, min_shards=minimum, eviction_policy=policy,
                mem_fragmentation_ratio=frag, cow_factor=cow, copies=copies,
                node_ram_bytes=hottest * frag * cow,
                total_ram_bytes=keys * size * frag * cow * copies)


def mq(row, alert):
    fields(row, "system peak_msg_rate avg_msg_bytes retention_sec replication_factor "
           "brokers max_partitions_per_broker per_partition_produce_mbps "
           "per_partition_consume_mbps", "compression_ratio safety_margin target_mbps partitions")
    if row["system"] not in ("Kafka", "RocketMQ", "RabbitMQ"):
        raise ValueError("消息系统类型无效")
    rate = number(row, "peak_msg_rate")
    size = number(row, "avg_msg_bytes", positive=True)
    seconds = number(row, "retention_sec", positive=True)
    copies = number(row, "replication_factor", integer=True, positive=True)
    brokers = number(row, "brokers", integer=True, positive=True)
    if copies > brokers:
        raise ValueError("复制因子不能超过 Broker 数")
    limit = number(row, "max_partitions_per_broker", integer=True, positive=True)
    produce = number(row, "per_partition_produce_mbps", positive=True)
    consume = number(row, "per_partition_consume_mbps", positive=True)
    compression = number(row, "compression_ratio", positive=True, default="1")
    margin = number(row, "safety_margin", default="0")
    numerator = rate * size * seconds * copies * (ONE + margin)
    peak = rate * size * D("8") / D("1000000")
    target = number(row, "target_mbps") if "target_mbps" in row else peak
    if target < peak:
        alert("CRITICAL", "TARGET_CONFLICT", "目标吞吐低于峰值原始吞吐")
    minimum = max(ONE, ceiling(target, min(produce, consume)))
    planned = (number(row, "partitions", integer=True, positive=True)
               if "partitions" in row else minimum)
    if planned < minimum:
        alert("CRITICAL", "PARTITION_SHORTAGE", "计划分区不足以承载目标吞吐")
    busiest = ceiling(planned * copies, brokers)
    if busiest > limit:
        alert("WARNING", "OVER_PARTITIONED", "单台分区副本数超过拟议上限")
    return dict(system=row["system"], compression_ratio=compression, safety_margin=margin,
                disk_bytes=exact(numerator, compression), peak_mbps=peak, target_mbps=target,
                min_partitions=minimum, partitions=planned, busiest_broker_partitions=busiest,
                max_partitions_per_broker=limit)


def lag(row, alert):
    fields(row, "lag_messages produce_rate drain_rate")
    count = number(row, "lag_messages", integer=True)
    net = number(row, "drain_rate") - number(row, "produce_rate")
    if net <= ZERO:
        alert("CRITICAL", "NO_CATCH_UP", "消费速率未超过生产速率，缺少追平能力")
    return dict(lag_messages=count, net_rate=net,
                catch_up_sec=exact(count, net) if net > ZERO else None)


def calculate(data):
    handlers = {"redis": redis, "mq": mq, "lag": lag}
    if not isinstance(data, dict) or not data or not data.keys() <= handlers.keys():
        raise ValueError("需要 redis、mq、lag 中至少一组")
    report = dict(policy=POLICY, disclaimer=NOTICE, redis=[], mq=[], lag=[], alerts=[])
    seen = set()
    with localcontext() as ctx:
        # 每因子至多 37 位有效数字，预留乘积与有限小数除法所需精度。
        ctx.prec = 320
        ctx.rounding = ROUND_HALF_UP
        for group, handler in handlers.items():
            if group not in data:
                continue
            rows = data[group]
            if not isinstance(rows, list) or not rows:
                raise ValueError(f"{group} 需要非空数组")
            for row in rows:
                ident = row.get("id") if isinstance(row, dict) else None
                if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", ident):
                    raise ValueError("id 无效")
                if ident in seen:
                    raise ValueError("id 重复")
                seen.add(ident)

                def alert(level, code, message):
                    report["alerts"].append(dict(id=ident, level=level, code=code, message=message))

                values = handler(row, alert)
                report[group].append(dict(id=ident, **{
                    k: plain(v) if isinstance(v, D) else v for k, v in values.items()}))
    return report


def build_demo_data():
    return dict(
        redis=[dict(id="cache", key_count=8000000, avg_payload_bytes=480, overhead_bytes=64,
                    shards=4, maxmemory_bytes=1073741824, replicas=1, cow_factor="2")],
        mq=[dict(id="events", system="Kafka", peak_msg_rate=50000, avg_msg_bytes=500,
                 retention_sec=86400, replication_factor=3, brokers=3, compression_ratio="2",
                 safety_margin="0.2", per_partition_produce_mbps=25,
                 per_partition_consume_mbps=20, max_partitions_per_broker=8)],
        lag=[dict(id="fast", lag_messages=900000, produce_rate=50000, drain_rate=55000),
             dict(id="slow", lag_messages=600000, produce_rate=50000, drain_rate=48000)])


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"默认值及策略阈值均为{POLICY}。{NOTICE}", "", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** `{a['id']}` `{a['code']}` {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    tables = (
        ("redis", "Redis 内存与分片", "标识|逻辑 B|最满分片 B|单片上限 B|分片|最少分片|策略|碎片倍数|写时复制倍数|总份数|单节点峰值 B|集群合计 B"),
        ("mq", "消息留存与分区", "标识|系统|压缩比|余量比例|磁盘 B|峰值 Mbps|目标 Mbps|最少分区|计划分区|单台最多副本|单台上限"),
        ("lag", "积压追平", "标识|积压条数|净消费条/秒|追平秒数"),
    )
    missing = {"min_shards": "单键无法容纳", "eviction_policy": "缺失", "catch_up_sec": "无法追平"}
    for key, title, header in tables:
        if not report[key]:
            continue
        lines.extend(["", f"## {title}", "", f"|{header}|", "|---" * len(header.split("|")) + "|"])
        for row in report[key]:
            cells = [v if v is not None else missing[k] for k, v in row.items()]
            cells[0] = f"`{cells[0]}`"
            lines.append("|" + "|".join(cells) + "|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def invalid_constant(_):
    raise ValueError("不允许非有限数")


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
            parse_constant=invalid_constant, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
