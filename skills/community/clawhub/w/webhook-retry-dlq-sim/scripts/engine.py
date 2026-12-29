#!/usr/bin/env python3
"""离线 Webhook 投递策略审计与故障仿真。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "Webhook 与事件总线幂等键校验、指数退避抖动重试风暴与死信队列（DLQ）积压仿真器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供离线仿真与辅助核查，不构成最终审计结论或生产容量承诺。"
ZERO = D(0)
MINUTE = D(60)
LIMIT = D(3)
WINDOW = D(300)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(v, key, low, high, places=0):
    if isinstance(v, bool) or not isinstance(v, (int, D, str)):
        raise ValueError(f"{key} 类型错误")
    if isinstance(v, str) and not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,3})?", v):
        raise ValueError(f"{key} 格式错误")
    n = D(v)
    if not n.is_finite() or not D(low) <= n <= D(high):
        raise ValueError(f"{key} 超出范围 {low} 至 {high}")
    if not n:
        return ZERO
    if n != n.quantize(D(1).scaleb(-places), rounding=ROUND_HALF_UP):
        raise ValueError(f"{key} 最多 {places} 位小数")
    return n.normalize()


def fixed(n):
    return format(n.normalize() if n else ZERO, "f")


def average(n):
    return fixed(n.quantize(D("0.000000001"), rounding=ROUND_HALF_UP))


def audit(config, logs, retries, alert):
    fields(config, "deduplicate verify_hmac jitter retry_statuses", "replay_window_s")
    for key in ("deduplicate", "verify_hmac", "jitter"):
        if type(config[key]) is not bool:
            raise ValueError(f"{key} 必须为布尔值")
    if not config["deduplicate"]:
        alert("CRITICAL", "NO_DEDUP", "消费者未启用幂等去重")
    if not config["verify_hmac"]:
        alert("CRITICAL", "NO_HMAC", "消费者未启用 HMAC 验签")
    window = number(config.get("replay_window_s", 0), "replay_window_s", 0, 86400, 3)
    if not window:
        alert("CRITICAL", "NO_WINDOW", "缺少有效的时间戳防重放窗口")
    elif window > WINDOW:
        alert("WARN", "LONG_WINDOW", "防重放窗口超过 300 秒")
    if retries and not config["jitter"]:
        alert("WARN", "SYNC_RETRY", "重试未启用抖动")
    statuses = config["retry_statuses"]
    if not isinstance(statuses, list) or len(statuses) > 200:
        raise ValueError("retry_statuses 需要状态码数组")
    codes = [number(v, "status", 400, 599) for v in statuses]
    if len(set(codes)) != len(codes):
        raise ValueError("重复状态码")
    if retries:
        for code in sorted(codes):
            if code in (D(400), D(401), D(404)):
                alert("CRITICAL", "PERMANENT_RETRY", f"重试永久错误 {fixed(code)}")
            elif code < D(500) and code not in (D(408), D(429)):
                alert("WARN", "REVIEW_4XX", f"复核客户端错误 {fixed(code)} 的重试条件")
    if not isinstance(logs, list) or not 1 <= len(logs) <= 1000:
        raise ValueError("logs 需提供 1 至 1000 条样本")
    seen = set()
    previous = ZERO
    for i, row in enumerate(logs, 1):
        fields(row, "received_s", "event_id hmac timestamp_s")
        received = number(row["received_s"], "received_s", 0, 9999999999, 3)
        if received < previous:
            raise ValueError("接收时间逆序")
        previous = received
        for key in ("event_id", "hmac"):
            value = row.get(key)
            if value is not None and not isinstance(value, str):
                raise ValueError(f"{key} 必须为字符串或 null")
            if not value or not value.strip():
                alert("CRITICAL", "MISSING_" + key.upper(), f"样本 {i} 缺少 {key}")
            elif not re.fullmatch(r"[A-Za-z0-9_.:=+/-]{1,256}", value):
                raise ValueError(f"{key} 标记格式无效")
            elif key == "event_id":
                if value in seen:
                    raise ValueError("重复 event_id")
                seen.add(value)
        if row.get("timestamp_s") is None:
            alert("CRITICAL", "NO_TIMESTAMP", f"样本 {i} 缺少签名时间戳")
        else:
            stamp = number(row["timestamp_s"], "timestamp_s", 0, received, 3)
            if window and received - stamp > window:
                alert("CRITICAL", "STALE", f"样本 {i} 已超过防重放窗口")


def simulate(rate, outage, retries, base, multiplier, timeout, jitter):
    # Each group contributes a constant retry rate over a half-open interval.
    half = rate // D(2)
    groups = [(half, D("0.5")), (rate - half, D(1))] if jitter else [(rate, D(1))]
    changes = {}
    backlog = ZERO
    end = outage
    for size, fraction in groups:
        if not size:
            continue
        offset = ZERO
        delay = base
        for _ in range(int(retries)):
            if offset >= outage:
                break
            stop = outage - offset
            offset += timeout + max(D(1), (delay * fraction).quantize(D(1), rounding=ROUND_HALF_UP))
            end = max(end, offset + stop)
            if end > D(604800):
                raise ValueError("仿真跨度超过七天")
            changes[offset] = changes.get(offset, ZERO) + size
            changes[offset + stop] = changes.get(offset + stop, ZERO) - size
            delay *= multiplier
        failed = max(ZERO, outage - offset)
        backlog += failed * size
        if failed:
            end = max(end, outage + timeout)

    rows = []
    active = volume = start = ZERO
    peak = local_peak = rate
    boundary = MINUTE
    while boundary < end:
        changes.setdefault(boundary, ZERO)
        boundary += MINUTE
    changes.setdefault(max(boundary, MINUTE), ZERO)
    for t in sorted(changes):
        volume += active * (t - start)
        local_peak = max(local_peak, rate + active)
        if t % MINUTE == ZERO:
            peak = max(peak, local_peak)
            rows.append(dict(minute=int(t / MINUTE), new_rps=fixed(rate),
                             retry_rps=average(volume / MINUTE),
                             total_rps=average(rate + volume / MINUTE),
                             peak_rps=fixed(local_peak)))
            local_peak = rate
            volume = ZERO
        active += changes[t]
        start = t
    return rows, peak, backlog, end


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "baseline_rps outage_s max_retries base_delay_s multiplier timeout_s "
           "capacity_rps event_bytes redrive_rps consumer logs")
    rate = number(data["baseline_rps"], "baseline_rps", 1, 1000000)
    outage = number(data["outage_s"], "outage_s", 0, 86400)
    retries = number(data["max_retries"], "max_retries", 0, 20)
    base = number(data["base_delay_s"], "base_delay_s", 1, 86400)
    factor = number(data["multiplier"], "multiplier", 1, 10, 3)
    timeout = number(data["timeout_s"], "timeout_s", 1, 3600)
    capacity = number(data["capacity_rps"], "capacity_rps", 1, 10000000, 3)
    size = number(data["event_bytes"], "event_bytes", 1, 1000000000)
    limit = number(data["redrive_rps"], "redrive_rps", "0.001", 1000000, 3)
    alerts = []

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    config = data["consumer"]
    audit(config, data["logs"], retries, alert)
    rows, peak, count, end = simulate(rate, outage, retries, base, factor, timeout, config["jitter"])
    if peak > rate * LIMIT:
        alert("CRITICAL", "RETRY_STORM", "秒峰值放大超过 3 倍")
    if peak > capacity:
        alert("CRITICAL", "OVER_CAPACITY", "秒峰值超过下游容量")
    safe = min(limit, max(ZERO, capacity - rate))
    duration = ZERO
    if count and not safe:
        alert("CRITICAL", "REDRIVE_BLOCKED", "基线已占满容量，暂停死信回放")
        duration = None
    elif count:
        duration = count // safe
        if duration * safe < count:
            duration += D(1)
    dlq = dict(count=fixed(count), storage_bytes=fixed(count * size),
               start_s=fixed(end), safe_rps=fixed(safe),
               duration_s=None if duration is None else fixed(duration))
    return dict(policy=POLICY, disclaimer=NOTICE, capacity_rps=fixed(capacity),
                peak_rps=fixed(peak), amplification=average(peak / rate),
                minutes=rows, dlq=dlq, alerts=alerts)


def demo():
    return dict(baseline_rps=20, outage_s=120, max_retries=3, base_delay_s=5,
                multiplier=2, timeout_s=2, capacity_rps=65, event_bytes=512, redrive_rps=50,
                consumer=dict(deduplicate=True, verify_hmac=True, jitter=False,
                              replay_window_s=301, retry_statuses=[400, 429, 503]),
                logs=[dict(received_s=10, timestamp_s=9, event_id="evt-A", hmac="sig-A"),
                      dict(received_s=12, timestamp_s=11)])


def markdown(r):
    q = r["dlq"]
    duration = "暂停" if q["duration_s"] is None else q["duration_s"] + " 秒"
    lines = [f"# {TITLE}", "", r["disclaimer"], "", "策略参数均为" + r["policy"],
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 投递流量", "",
              f"秒峰值 {r['peak_rps']} RPS，放大 {r['amplification']} 倍，下游容量 {r['capacity_rps']} RPS。",
              "", "|分钟|新增均值 RPS|重试均值 RPS|合计均值 RPS|秒峰值 RPS|", "|---:|---:|---:|---:|---:|"]
    lines.extend("|" + "|".join(map(str, row.values())) + "|" for row in r["minutes"])
    lines += ["", "## 死信与限速回放", "",
              f"积压 {q['count']} 条，共 {q['storage_bytes']} 字节。第 {q['start_s']} 秒起，"
              f"回放上限 {q['safe_rps']} RPS，耗时 {duration}。"]
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


def invalid_constant(token):
    raise ValueError("禁止非有限数")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
            parse_int=D, parse_float=D, parse_constant=invalid_constant)
        report = calculate(data)
    except (OSError, UnicodeError, DecimalException, RecursionError, json.JSONDecodeError):
        print("[ERROR] 无法读取有效的 UTF-8 JSON 数据", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
