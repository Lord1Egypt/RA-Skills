#!/usr/bin/env python3
"""离线审计单个消费者组的超时、再均衡事件与分区快照。"""

import argparse
import json
import re
import sys
from collections import deque
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "Kafka 消费者组再均衡风暴（Rebalance Storm）、心跳超时耦合与分区粘性分配审计器"
TAG = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本辅助工具仅评估所给快照和事件的风险，不构成最终审计结论。"
ZERO = D(0)
HOUR = D(3600000)
DEFAULTS = {"safety_factor": "1.5", "large_group_size": "10",
            "storm_per_hour": "6", "max_partition_gap": "1"}
EAGER = ("RangeAssignor", "RoundRobinAssignor", "StickyAssignor")
COOPERATIVE = "CooperativeStickyAssignor"


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"对象字段不符，必填 {required or '无'}，可选 {optional or '无'}")


def decimal_token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,20}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("仅接受普通十进制，整数部分最多20位，小数部分最多12位")
    return D(raw)


def number(value, key, *, integer=True, minimum=ZERO):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 数值类型无效")
    n = value if isinstance(value, D) else decimal_token(str(value))
    if (not n.is_finite() or n < minimum or n >= D(10) ** 20
            or n.as_tuple().exponent < -12 or (integer and n != n.to_integral_value())):
        raise ValueError(f"{key} 数值越界或精度无效")
    return n if n else ZERO


def identifier(row, key, seen):
    value = row[key]
    if (not isinstance(value, str) or not value or value != value.strip()
            or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
                   or 0xd800 <= ord(c) <= 0xdfff for c in value)):
        raise ValueError(f"{key} 标识无效")
    if value in seen:
        raise ValueError(f"{key} 重复")
    seen.add(value)


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded(n):
    return plain(n.quantize(D("0.0001"), rounding=ROUND_HALF_UP))


def read_policy(obj):
    fields(obj, "", " ".join(DEFAULTS))
    return {k: number(obj.get(k, v), k, integer=k in ("large_group_size", "max_partition_gap"),
                      minimum=ZERO if k == "storm_per_hour" else D(1))
            for k, v in DEFAULTS.items()}


def snapshot(members):
    if not isinstance(members, list) or not members:
        raise ValueError("members 必须为非空数组")
    ids, instances, counts = set(), set(), []
    for row in members:
        fields(row, "member_id partitions", "group.instance.id")
        identifier(row, "member_id", ids)
        if "group.instance.id" in row:
            identifier(row, "group.instance.id", instances)
        counts.append(number(row["partitions"], "partitions"))
    total, size = sum(counts, ZERO), D(len(counts))
    if not total:
        raise ValueError("快照分区总数必须为正")
    # 最少搬移数：优先把余数配额给当前分区最多的成员。
    base, extra = divmod(total, size)
    moves = ZERO
    for i, count in enumerate(sorted(counts, reverse=True)):
        target = base + (D(1) if D(i) < extra else ZERO)
        moves += max(ZERO, count - target)
    return dict(members=size, static_members=D(len(instances)), total=total,
                minimum=min(counts), maximum=max(counts), gap=max(counts) - min(counts),
                moves=moves, balance_score=rounded((total - moves) * D(100) / total))


def churn(data):
    start = number(data["start_ms"], "start_ms")
    end = number(data["end_ms"], "end_ms")
    if end <= start or not isinstance(data["events"], list):
        raise ValueError("要求 start_ms < end_ms 且 events 为数组")
    recent, seen = deque(), set()
    previous, peak = start, ZERO
    for row in data["events"]:
        fields(row, "event_id timestamp_ms")
        identifier(row, "event_id", seen)
        t = number(row["timestamp_ms"], "timestamp_ms")
        if not previous <= t < end:
            raise ValueError("事件须按时间非降序且位于 [start_ms,end_ms)")
        previous = t
        while recent and recent[0] <= t - HOUR:
            recent.popleft()
        recent.append(t)
        peak = max(peak, D(len(recent)))
    duration, count = end - start, D(len(seen))
    return dict(duration_ms=duration, events=count, peak_hour=peak,
                average_per_hour=rounded(count * HOUR / duration))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 110
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "config p99_record_process_ms members start_ms end_ms events", "policy")
    policy = read_policy(data.get("policy", {}))
    cfg = data["config"]
    numeric = "heartbeat.interval.ms session.timeout.ms max.poll.interval.ms max.poll.records"
    delay = "group.initial.rebalance.delay.ms"
    fields(cfg, numeric + " partition.assignment.strategy", delay)
    hb, session, poll, records = (number(cfg[k], k, minimum=D(1)) for k in numeric.split())
    initial = number(cfg[delay], delay) if delay in cfg else None
    strategy = cfg["partition.assignment.strategy"]
    if strategy not in EAGER + (COOPERATIVE,):
        raise ValueError("partition.assignment.strategy 须为支持的单个短类名")
    p99 = number(data["p99_record_process_ms"], "p99_record_process_ms", integer=False)
    if not p99:
        raise ValueError("p99_record_process_ms 必须为正")
    budget = records * p99 * policy["safety_factor"]
    balance, traffic = snapshot(data["members"]), churn(data)
    alerts = []

    def flag(code, message, level="WARNING"):
        alerts.append(dict(level=level, code=code, message=message))

    if hb * D(3) > session:
        flag("HEARTBEAT_RATIO", "心跳间隔超过会话超时的三分之一，核查心跳余量。", "CRITICAL")
    if poll < budget:
        flag("POLL_LIVELOCK", "轮询间隔不足，批内可能被移出组并反复再均衡。请减少批量或延长间隔。", "CRITICAL")
    if initial is None:
        flag("MISSING_DELAY", "未提供 group.initial.rebalance.delay.ms，请核实初始入组等待配置。")
    if strategy in EAGER and balance["members"] >= policy["large_group_size"]:
        flag("EAGER_LARGE_GROUP", "大组全量撤销分区可能导致全组暂停，建议评估 CooperativeStickyAssignor。")
    if balance["static_members"] < balance["members"]:
        flag("DYNAMIC_MEMBERS", "滚动重启前建议为动态成员配置稳定且唯一的 group.instance.id。")
    limit = policy["storm_per_hour"]
    if (traffic["events"] * HOUR > limit * traffic["duration_ms"]
            or traffic["peak_hour"] > limit):
        flag("REBALANCE_STORM", f"折算频率或滚动一小时峰值超过{TAG}阈值，请核查离组及超时记录。", "CRITICAL")
    if balance["gap"] > policy["max_partition_gap"]:
        flag("PARTITION_SKEW", "分区数极差过大，请核对订阅范围和分区分配。")
    status = "CRITICAL" if any(a["level"] == "CRITICAL" for a in alerts) else (
        "WARNING" if alerts else "OK")
    return dict(title=TITLE, disclaimer=NOTICE, policy_tag=TAG, policy=policy, status=status,
                assignor=strategy, timeouts=dict(heartbeat_ms=hb, session_ms=session,
                poll_ms=poll, required_poll_ms=budget, initial_delay_ms=initial),
                churn=traffic, balance=balance, alerts=alerts)


def render_markdown(r):
    t, b, c = r["timeouts"], r["balance"], r["churn"]
    delay = t["initial_delay_ms"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"## 审计结果 · {r['status']}", "",
             f"策略为 {r['assignor']}，静态成员 {b['static_members']} / {b['members']}。",
             f"全部审计阈值均为{TAG}。", "",
             "，".join(f"`{k}` = {v}" for k, v in r["policy"].items()), "",
             "|指标|观测或配置|", "|---|---:|",
             f"|心跳 / 会话超时 (ms)|{t['heartbeat_ms']} / {t['session_ms']}|",
             f"|轮询上限 / 批次所需 (ms)|{t['poll_ms']} / {t['required_poll_ms']}|",
             f"|初始等待 (ms)|{delay if delay is not None else '未提供'}|",
             f"|窗口 (ms) / 再均衡次数|{c['duration_ms']} / {c['events']}|",
             f"|平均每小时 / 滚动一小时峰值|{c['average_per_hour']} / {c['peak_hour']}|",
             f"|分区总数 / 最少 / 最多 / 极差|{b['total']} / {b['minimum']} / {b['maximum']} / {b['gap']}|",
             f"|理论最少搬移数 / 均衡分|{b['moves']} / {b['balance_score']}|", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("未触发预警。")
    return "\n".join(lines)


def demo():
    return {"config": {"heartbeat.interval.ms": 3000, "session.timeout.ms": 10000,
                       "max.poll.interval.ms": 300000, "max.poll.records": 500,
                       "partition.assignment.strategy": "RangeAssignor"},
            "p99_record_process_ms": 450, "start_ms": 0, "end_ms": 3600000,
            "members": [dict(member_id=f"m{i}", partitions=n)
                        for i, n in enumerate([6, 0] + [3] * 8)],
            "events": [dict(event_id=f"e{i}", timestamp_ms=D(i) * D(60000)) for i in range(7)]}


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load(text):
    return json.loads(text, parse_float=decimal_token, parse_int=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请用 --help 查看用法\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else load(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        output = json.dumps(report, default=plain, ensure_ascii=False, indent=2)
        print(output if args.format == "json" else render_markdown(json.loads(output)))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print("[ERROR] 输入无效，", "无法读取文件" if isinstance(exc, OSError) else str(exc),
              file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
