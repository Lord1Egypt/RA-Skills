#!/usr/bin/env python3
"""分布式 GPU 训练抢占损益与检查点仿真。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "云端 GPU 训练任务 Spot 抢占式实例 vs 按需/预留成本、检查点间隔与中断损益仿真器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作训练预算辅助工具，非最终审计或交付承诺。P95 按有效训练期泊松事件数及固定平均损失估算。"
PLANS = {"spot": "Spot", "on_demand": "按需", "reserved_1y": "预留一年", "reserved_3y": "预留三年"}
HOURS = "useful_h node_mtbf_h checkpoint_h interval_h restart_h deadline_h".split()
LIMIT = D("15")
ZERO = D(0)


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys):
        raise ValueError("对象字段必须恰为 " + ", ".join(keys))


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,6})?", value):
        raise ValueError(f"{key} 格式错误")
    n = D(value)
    if (not n.is_finite() or not ZERO <= n <= D("100000000")
            or n.as_tuple().exponent < -6 or (not n and key in HOURS and key != "restart_h")):
        raise ValueError(f"{key} 超出范围或精度")
    return n or ZERO


def count(value, key):
    if type(value) is not int or not 1 <= value <= 100000:
        raise ValueError(f"{key} 必须为 1 至 100000 的整数")
    return D(value)


def fixed(n):
    s = format(n.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP), "f")
    return s.rstrip("0").rstrip(".") if D(s) else "0"


def poisson95(mean):
    """最小 k 使 P(X <= k) >= 0.95。输入上限保证 exp 不下溢。"""
    k = ZERO
    term = cumulative = (-mean).exp()
    while cumulative < D("0.95"):
        k += 1
        term = term * mean / k
        cumulative += term
    return k


def simulate(row):
    fields(row, ["id", "nodes", "gpus_per_node", "rates", *HOURS])
    nodes = count(row["nodes"], "nodes")
    gpus = nodes * count(row["gpus_per_node"], "gpus_per_node")
    fields(row["rates"], PLANS)
    rates = {k: number(row["rates"][k], k) for k in PLANS}
    work, mtbf, dump, interval, restart, deadline = (number(row[k], k) for k in HOURS)
    if work * nodes > D("100000") * mtbf:
        raise ValueError("单方案期望抢占次数不能超过 100000")
    mean = work * nodes / mtbf
    optimal = (2 * dump * mtbf / nodes).sqrt()

    # 末段结束即交付，整除时末段长为 interval，不额外落盘。
    saves = (work // interval) - (1 if work % interval == 0 else 0)
    tail = work - saves * interval
    io = saves * dump
    squares = saves * interval ** 2 + tail ** 2
    # 以公共分母保存期望耗时，避免循环小数在边界处误报。
    denom = 2 * mtbf
    redo_num = nodes * squares
    reload_num = 2 * work * nodes * restart
    waste_num = io * denom + redo_num
    wall_num = work * denom + waste_num + reload_num
    p95_count = poisson95(mean)
    p95_num = (work + io + p95_count * restart) * 2 * work + p95_count * squares
    meets = p95_num <= deadline * 2 * work
    alerts = []
    if waste_num * 100 > LIMIT * work * denom:
        alerts.append(dict(level="WARN", code="INTERVAL_WASTE", message="检查点写入与返工超过有效 GPU 时的 15%。"))
    if wall_num * rates["spot"] > work * denom * rates["on_demand"]:
        alerts.append(dict(level="CRITICAL", code="SPOT_PREMIUM", message="Spot 期望总费用高于按需。"))
    if not meets:
        alerts.append(dict(level="CRITICAL", code="DEADLINE_MISS", message="Spot P95 耗时超过交付期限。"))

    costs = {}
    for plan, rate in rates.items():
        duration = wall_num if plan == "spot" else work * denom
        costs[plan] = dict(rate=fixed(rate), wall_h=fixed(duration / denom),
                           total=fixed(duration * rate * gpus / denom),
                           effective_rate=fixed(duration * rate / (denom * work)))
    return dict(id=row["id"], gpu_count=fixed(gpus), useful_gpu_h=fixed(work * gpus),
                cluster_mtbf_h=fixed(mtbf / nodes), optimal_interval_h=fixed(optimal),
                interval_h=fixed(interval), checkpoints=fixed(saves), checkpoint_io_h=fixed(io),
                expected_events=fixed(mean), rework_h=fixed(redo_num / denom),
                reload_h=fixed(reload_num / denom), waste_pct=fixed(100 * waste_num / (denom * work)),
                p95_events=fixed(p95_count), p95_wall_h=fixed(p95_num / (2 * work)),
                deadline_h=fixed(deadline), meets_deadline=meets, costs=costs, alerts=alerts)


def calculate(data):
    fields(data, ["jobs"])
    jobs = data["jobs"]
    if not isinstance(jobs, list) or not 1 <= len(jobs) <= 50:
        raise ValueError("jobs 需要 1 至 50 个方案")
    seen = set()
    results = []
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        for row in jobs:
            key = row.get("id") if isinstance(row, dict) else None
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", key):
                raise ValueError("id 格式错误")
            if key in seen:
                raise ValueError("id 重复")
            seen.add(key)
            results.append(simulate(row))
    return dict(policy=POLICY, waste_limit_pct=fixed(LIMIT), disclaimer=NOTICE, jobs=results)


def build_demo_data():
    base = dict(gpus_per_node=8, useful_h=24, node_mtbf_h=96, checkpoint_h="0.05",
                restart_h="0.25", deadline_h=32,
                rates=dict(spot="2.4", on_demand=4, reserved_1y=3, reserved_3y="2.2"))
    return dict(jobs=[dict(base, id="small", nodes=4, interval_h=2),
                      dict(base, id="frequent", nodes=4, interval_h="0.25"),
                      dict(base, id="large", nodes=128, interval_h=2)])


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"阈值与期限均为{POLICY}，间隔损耗限值 {report['waste_limit_pct']}%。",
             NOTICE, "", "时间单位为小时，费用单位为元。按需和预留基线不计抢占及防抢占写入。"]
    for j in report["jobs"]:
        lines += ["", f"## {j['id']}（{j['gpu_count']} 张 GPU，有效 {j['useful_gpu_h']} GPU 时）", "",
                  f"集群 MTBF {j['cluster_mtbf_h']}，理论最优间隔 {j['optimal_interval_h']}，"
                  f"当前间隔 {j['interval_h']}，写入 {j['checkpoints']} 次。",
                  "", f"期望抢占 {j['expected_events']} 次，返工 {j['rework_h']}，"
                  f"写入 {j['checkpoint_io_h']}，重载 {j['reload_h']}，间隔损耗 {j['waste_pct']}%。",
                  "", f"Spot P95 抢占 {j['p95_events']} 次，耗时 {j['p95_wall_h']}，"
                  f"期限 {j['deadline_h']}，{'达标' if j['meets_deadline'] else '超期'}。",
                  "", "|方案|每 GPU 时单价|期望耗时|期望总费用|每有效 GPU 时成本|", "|---|---:|---:|---:|---:|"]
        for key, c in j["costs"].items():
            lines.append(f"|{PLANS[key]}|{c['rate']}|{c['wall_h']}|{c['total']}|{c['effective_rate']}|")
        lines.append("")
        lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in j["alerts"])
        if not j["alerts"]:
            lines.append("无预警。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if "e" in token.lower() or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("仅接受有限普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "参数错误，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", help="UTF-8 JSON 路径，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_float=decimal_token,
                              parse_constant=decimal_token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for j in report["jobs"] for a in j["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
