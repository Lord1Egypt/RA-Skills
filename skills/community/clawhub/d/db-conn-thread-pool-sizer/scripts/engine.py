#!/usr/bin/env python3
"""单个数据库节点的连接预算与应用线程容量估算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_CEILING, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "数据库连接池与服务线程池容量核算器（利特尔法则/锁争用/多实例连接上限校核）"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助估算，分位延迟用于压力情景，不能证明锁争用或泄漏，非最终审计结论。"
DB_FIELDS = ("db_max_connections core_count effective_spindle_count admin migration "
             "monitoring db_wait_timeout_ms per_conn_mb available_ram_mb")
SERVICE_FIELDS = ("id replicas max_pool_size min_idle peak_qps p95_ms p99_ms cpu_count "
                  "wait_ms compute_ms connection_timeout_ms request_timeout_ms max_lifetime_ms")
ZERO = D(0)
ONE = D(1)
PLAIN_DECIMAL = re.compile(r"-?(?:0|[1-9][0-9]{0,12})(?:\.[0-9]{1,6})?")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"对象字段不符，必填 {required}，可选 {optional or '无'}")


def parse_decimal(token, key="JSON"):
    # 在 Decimal 归一化之前检查原文，否则无法区分 1e-6 和 0.000001。
    if not PLAIN_DECIMAL.fullmatch(token):
        raise ValueError(f"{key} 数字格式错误")
    return D(token)


def number(obj, key, *, count=False, allow_zero=False):
    raw = obj[key]
    if isinstance(raw, bool) or not isinstance(raw, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    n = parse_decimal(raw, key) if isinstance(raw, str) else D(raw)
    if (not n.is_finite() or not -6 <= n.as_tuple().exponent <= 0 or
            not ZERO <= n <= D("1000000000000") or (not allow_zero and not n)):
        raise ValueError(f"{key} 超出范围或精度")
    if count and n.as_tuple().exponent != 0:
        raise ValueError(f"{key} 须为不带小数点的整数")
    return n if n else ZERO


def fixed(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def ceiling(n):
    return n.to_integral_value(rounding=ROUND_CEILING)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "database services")
    db = data["database"]
    fields(db, DB_FIELDS, "safe_cap")
    services = data["services"]
    if not isinstance(services, list) or not 1 <= len(services) <= 1000:
        raise ValueError("services 须含 1 至 1000 条记录")
    cap = number(db, "safe_cap") if "safe_cap" in db else D("0.8")
    if cap > ONE:
        raise ValueError("safe_cap 不能超过 1")
    maximum = number(db, "db_max_connections", count=True)
    limit = maximum * cap
    reserved = sum((number(db, k, count=True, allow_zero=True)
                    for k in ("admin", "migration", "monitoring")), ZERO)
    heuristic = (number(db, "core_count", count=True) * D(2)
                 + number(db, "effective_spindle_count", count=True, allow_zero=True))
    timeout = number(db, "db_wait_timeout_ms")
    per_conn = number(db, "per_conn_mb")
    ram = number(db, "available_ram_mb")
    rows, alerts, seen = [], [], set()
    pooled = idle = demand = ZERO

    def alert(level, code, message, sid=None):
        alerts.append(dict(level=level, code=code, service_id=sid, message=message))

    for s in services:
        fields(s, SERVICE_FIELDS)
        sid = s["id"]
        if not isinstance(sid, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", sid):
            raise ValueError("服务 id 格式错误")
        if sid in seen:
            raise ValueError("服务 id 重复")
        seen.add(sid)
        replicas = number(s, "replicas", count=True)
        pool = number(s, "max_pool_size", count=True)
        minimum = number(s, "min_idle", count=True, allow_zero=True)
        qps = number(s, "peak_qps", allow_zero=True)
        p95, p99 = number(s, "p95_ms"), number(s, "p99_ms")
        if minimum > pool or p95 > p99:
            raise ValueError(f"{sid} 的 min_idle 超过池上限或 P95 超过 P99")
        l95, l99 = (qps * latency / D(1000) for latency in (p95, p99))
        cpu = number(s, "cpu_count", count=True)
        wait = number(s, "wait_ms", allow_zero=True)
        compute = number(s, "compute_ms")
        threads = ceiling(cpu * (compute + wait) / compute)
        connection = number(s, "connection_timeout_ms")
        request = number(s, "request_timeout_ms")
        lifetime = number(s, "max_lifetime_ms")
        if connection >= request:
            alert("CRITICAL", "REQUEST_TIMEOUT", f"取连接超时 {fixed(connection)} ms "
                  f"须小于请求超时 {fixed(request)} ms", sid)
        if lifetime >= timeout:
            alert("CRITICAL", "LIFETIME", f"连接寿命 {fixed(lifetime)} ms "
                  f"须小于数据库空闲超时 {fixed(timeout)} ms", sid)
        if pool < l99:
            alert("WARNING", "POOL_SHORT", "单副本池上限低于 P99 情景需求", sid)
        pooled += replicas * pool
        idle += replicas * minimum
        demand += replicas * l99
        rows.append(dict(id=sid, replicas=replicas, max_pool_size=pool, min_idle=minimum,
                         l95=l95, l99=l99, pool95=ceiling(l95), pool99=ceiling(l99),
                         worker_threads=threads, connections=replicas * pool))

    total = pooled + reserved
    idle_mb = idle * per_conn
    peak_mb = total * per_conn
    if total > limit:
        alert("CRITICAL", "CONNECTION_STORM", "含预留连接总数超过安全上限，请收紧池预算")
    if demand > heuristic:
        alert("WARNING", "LOCK_PRESSURE", "P99 合计并发超过数据库经验值，请压测锁等待")
    if pooled > heuristic:
        alert("WARNING", "POOL_LARGE", "应用池总上限超过数据库经验值，请核查实际活跃数")
    if idle_mb > ram:
        alert("WARNING", "IDLE_RAM", "仅常驻空闲连接已超内存预算，请调低 min_idle")
    if peak_mb > ram:
        alert("WARNING", "PEAK_RAM", "满池含预留连接超内存预算")
    summary = dict(db_max_connections=maximum, safe_cap=cap, safe_limit=limit,
                   reserved=reserved, pooled=pooled, total=total, headroom=limit-total,
                   hikari=heuristic, aggregate_l99=demand, idle_connections=idle,
                   idle_mb=idle_mb, peak_mb=peak_mb, available_ram_mb=ram)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, summary=summary,
                services=rows, alerts=alerts)


def render_markdown(report):
    s = {k: fixed(v) for k, v in report["summary"].items()}
    lines = [f"# {TITLE}", "", f"策略与经验阈值均为{POLICY}。{NOTICE}", "",
             "## 共享节点预算", "",
             "连接上限 {db_max_connections} × 安全比例 {safe_cap} = {safe_limit}。"
             "应用 {pooled} + 预留 {reserved} = {total}，剩余 {headroom}。".format(**s),
             "", "P99 合计并发 {aggregate_l99}，Hikari 经验值 {hikari}。".format(**s),
             "", "常驻空闲 {idle_connections} 个连接占 {idle_mb} MB，"
             "满池含预留占 {peak_mb} MB，可用 {available_ram_mb} MB。".format(**s),
             "", "## 单副本估算与多副本汇总", "",
             "|服务|副本|池上限|最小空闲|L95|L99|P95 需池|P99 需池|工作线程|全副本池上限|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in report["services"]:
        lines.append("|" + "|".join(fixed(v) if isinstance(v, D) else v
                                     for v in row.values()) + "|")
    lines += ["", "## 风险提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} [{a['service_id'] or '共享节点'}] {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def build_demo_data():
    db = dict(db_max_connections=100, core_count=8, effective_spindle_count=1,
              admin=4, migration=2, monitoring=2, db_wait_timeout_ms=600000,
              per_conn_mb=12, available_ram_mb=512)
    base = dict(id="read", replicas=2, max_pool_size=8, min_idle=2, peak_qps=100,
                p95_ms=20, p99_ms=45, cpu_count=4, wait_ms=15, compute_ms=5,
                connection_timeout_ms=500, request_timeout_ms=2000, max_lifetime_ms=540000)
    batch = dict(base, id="batch", replicas=4, max_pool_size=16, min_idle=12,
                 peak_qps=400, connection_timeout_ms=2000, max_lifetime_ms=620000)
    return dict(database=db, services=[base, batch])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="读取 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="有严重风险时返回 2")
    argv = sys.argv[1:] if argv is None else argv
    if any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f for arg in argv for c in arg):
        parser.error("参数不能含控制字符")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=parse_decimal,
            parse_float=parse_decimal, parse_constant=parse_decimal, object_pairs_hook=unique_object)
        report = calculate(data)
    except DecimalException:
        print("[ERROR] 输入无效，十进制数值运算异常", file=sys.stderr)
        return 1
    except (OSError, ValueError, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, default=fixed)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
