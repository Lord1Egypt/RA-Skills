#!/usr/bin/env python3
"""离线核对滚动发布的摘流、探针、容量与会话风险。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "负载均衡健康检查、会话保持（Sticky Session）与优雅停机（Connection Draining）零中断审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为配置审计辅助工具，不构成最终审计结论或零中断保证。"
SECONDS = (
    "preStop_delay", "lb_deregistration_propagation_sec", "app_graceful_shutdown",
    "max_inflight_request_p99", "termination_grace_period", "lb_drain_timeout",
    "shutdown_buffer", "interval", "failover_sla_sec",
)
COUNTS = ("unhealthy_threshold", "replicas", "maxUnavailable", "min_serving_replicas")
FLAGS = ("readiness_enabled", "liveness_enabled", "readiness_external_db",
         "liveness_external_db", "stateful", "sticky_cookie", "session_externalized")
FIELDS = {"id", *SECONDS, *COUNTS, *FLAGS}
ZERO = D("0")
ONE = D("1")


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("JSON 键重复")
        obj[key] = value
    return obj


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数")
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError("数值格式或精度无效")
    n = D(value)
    if not n.is_finite() or n < ZERO:
        raise ValueError("数值必须有限且非负")
    return n or ZERO


def plain(n):
    return format(n.normalize() if n else ZERO, "f")


def validate(row):
    if not isinstance(row, dict) or row.keys() != FIELDS:
        raise ValueError("服务字段缺失或多余")
    if not isinstance(row["id"], str) or not re.fullmatch(r"svc-[a-z]{1,16}", row["id"]):
        raise ValueError("服务 id 应为 svc- 加 1 至 16 个小写字母")
    for key in FLAGS:
        if type(row[key]) is not bool:
            raise ValueError(f"{key} 必须为布尔值")
    for probe in ("readiness", "liveness"):
        if row[probe + "_external_db"] and not row[probe + "_enabled"]:
            raise ValueError(f"{probe} 未启用却声明依赖")
    values = {k: number(row[k]) for k in SECONDS + COUNTS}
    for key in COUNTS:
        if values[key] != values[key].to_integral_value(rounding=ROUND_HALF_UP):
            raise ValueError(f"{key} 必须为整数")
    for key in ("replicas", "min_serving_replicas", "unhealthy_threshold",
                "interval", "failover_sla_sec"):
        if not values[key]:
            raise ValueError(f"{key} 必须为正")
    if max(values["maxUnavailable"], values["min_serving_replicas"]) > values["replicas"]:
        raise ValueError("不可用数或最低服务数超过总副本数")
    return values


def audit_service(row):
    v = validate(row)
    checks = []

    def check(code, level, message, actual, op, target):
        passed = actual >= target if op == ">=" else actual <= target
        checks.append(dict(code=code, level="PASS" if passed else level, message=message,
                           actual=plain(actual), op=op, target=plain(target)))

    def flag(code, level, message, passed_message, risk):
        checks.append(dict(code=code, level=level if risk else "PASS",
                           message=message if risk else passed_message,
                           actual=risk, op="==", target=False))

    check("PROPAGATION", "CRITICAL", "预停等待须覆盖摘流传播（秒）",
          v["preStop_delay"], ">=", v["lb_deregistration_propagation_sec"])
    check("INFLIGHT", "CRITICAL", "应用停机窗口须覆盖在途请求 P99（秒）",
          v["app_graceful_shutdown"], ">=", v["max_inflight_request_p99"])
    check("TERMINATION", "CRITICAL", "终止宽限须覆盖预停、排空和缓冲（秒）",
          v["termination_grace_period"], ">=",
          v["preStop_delay"] + v["lb_drain_timeout"] + v["shutdown_buffer"])
    flag("READINESS", "WARN", "缺少就绪探针，可能过早接流", "已启用就绪探针",
         not row["readiness_enabled"])
    flag("LIVENESS", "WARN", "缺少存活探针，需复核自愈机制", "已启用存活探针",
         not row["liveness_enabled"])
    flag("DB_RESTART", "CRITICAL", "存活探针依赖外部数据库，可能级联重启",
         "未声明存活探针对外部数据库的依赖", row["liveness_external_db"])
    check("FAILOVER", "CRITICAL", "判死时间须满足故障切换 SLA（秒）",
          v["unhealthy_threshold"] * v["interval"], "<=", v["failover_sla_sec"])
    check("HEADROOM", "CRITICAL", "发布期间再损失一个副本后须满足最低服务数",
          v["replicas"] - v["maxUnavailable"] - ONE, ">=", v["min_serving_replicas"])

    local = row["stateful"] and row["sticky_cookie"] and not row["session_externalized"]
    flag("LOCAL_SESSION", "WARN", "本地有状态粘性会话未外置，换节点可能丢失状态",
         "无仅存于本地的有状态粘性会话", local)
    flag("DRAIN_SPILL", "CRITICAL", "本地粘性会话未排空或排空窗口短于在途请求 P99",
         "排空窗口覆盖在途请求 P99" if local else "无本地粘性会话排空要求",
         local and (not v["lb_drain_timeout"] or
                    v["lb_drain_timeout"] < v["max_inflight_request_p99"]))
    return dict(id=row["id"], parameters={**{k: plain(n) for k, n in v.items()},
                                         **{k: row[k] for k in FLAGS}}, checks=checks)


def calculate(data):
    if not isinstance(data, dict) or data.keys() != {"services"}:
        raise ValueError("根对象仅允许 services")
    rows = data["services"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("services 必须为 1 至 1000 条记录的数组")
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        services = []
        seen = set()
        for row in rows:
            result = audit_service(row)
            if result["id"] in seen:
                raise ValueError("服务 id 重复")
            seen.add(result["id"])
            services.append(result)
        levels = {c["level"] for s in services for c in s["checks"]}
        status = next(level for level in ("CRITICAL", "WARN", "PASS") if level in levels)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, status=status, services=services)


def build_demo_data():
    normal = dict(id="svc-a", preStop_delay=5, lb_deregistration_propagation_sec=5,
                  app_graceful_shutdown=12, max_inflight_request_p99=10,
                  termination_grace_period=30, lb_drain_timeout=20, shutdown_buffer=5,
                  interval=3, unhealthy_threshold=3, failover_sla_sec=10, replicas=5,
                  maxUnavailable=1, min_serving_replicas=3, readiness_enabled=True,
                  liveness_enabled=True, readiness_external_db=True, liveness_external_db=False,
                  stateful=True, sticky_cookie=True, session_externalized=True)
    risky = dict(normal, id="svc-b", preStop_delay=2, app_graceful_shutdown=6,
                 termination_grace_period=10, lb_drain_timeout=5, interval=4,
                 maxUnavailable=2, liveness_external_db=True, session_externalized=False)
    return {"services": [normal, risky]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"总体结果 **{report['status']}**",
             f"\n全部策略阈值均为{POLICY}。{NOTICE}"]
    for service in report["services"]:
        p = service["parameters"]
        lines.extend(["", f"## {service['id']}", "",
                      f"排空 {p['lb_drain_timeout']} 秒，在途请求 P99 为 {p['max_inflight_request_p99']} 秒。",
                      "", "|检查项|级别|核查内容|实际值|要求|", "|---|---|---|---|---|"])
        for c in service["checks"]:
            actual = c["actual"]
            if isinstance(actual, bool):
                actual = "存在风险" if actual else "无此风险"
                requirement = "无此风险"
            else:
                requirement = f"{c['op']} {c['target']}"
            lines.append(f"|{c['code']}|{c['level']}|{c['message']}|{actual}|{requirement}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("命令行参数无效，请查看 --help")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    try:
        args = parser.parse_args(argv)
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_int=number, parse_float=number,
                              parse_constant=number, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        reason = str(exc) if type(exc) is ValueError else "请检查文件路径、编码及 JSON 结构"
        print(f"输入无效，{reason}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
