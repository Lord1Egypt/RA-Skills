#!/usr/bin/env python3
"""按独立稳态时段核算 Erlang-C 坐席需求。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_CEILING, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "客服/运维工单队列 Erlang-C 排班坐席核算、平均应答速度（ASA）与放弃率仿真器"
NOTICE = "仅作排班辅助工具，不构成最终审计或履约结论。放弃率以等待超过耐心时限的概率估算，未计离队反馈。"
DEFAULTS = dict(target_pct=80, target_sec=20, max_occupancy_pct=85,
                shrinkage_pct=20, patience_sec=60)
ZERO, ONE, HUNDRED = D(0), D(1), D(100)
BURNOUT = D(90)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("对象字段缺失或多余，必填 " + ", ".join(required))


def number(value, key, high, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,9})?", value):
        raise ValueError(f"{key} 格式错误")
    n = D(value)
    if not n.is_finite() or not ZERO <= n <= high or n.as_tuple().exponent < -9 or (positive and not n):
        raise ValueError(f"{key} 越界或超过九位小数")
    return n if n else ZERO


def integer(value, key, high):
    if type(value) is not int or not 0 <= value <= high:
        raise ValueError(f"{key} 必须是 0 至 {high} 的整数")
    return value


def fixed(n):
    rounded = n.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def policy(data):
    fields(data, (), DEFAULTS)
    p = {}
    for key, default in DEFAULTS.items():
        high = D(86400) if key.endswith("_sec") else HUNDRED
        p[key] = number(data.get(key, default), key, high, key != "shrinkage_pct")
    if p["target_pct"] == HUNDRED or p["shrinkage_pct"] == HUNDRED:
        raise ValueError("服务目标与损耗率均须低于 100%")
    return p


def solve(load, aht, agents, p):
    """单次递推 Erlang-B，同时求当前与最小可行方案的 C 值。"""
    if not load:
        return 0, ZERO, HUNDRED, HUNDRED
    minimum = current_pw = current_sl = None
    blocking = ONE
    n = 0
    while minimum is None or n < agents:
        n += 1
        product = load * blocking
        blocking = product / (D(n) + product)
        spare = D(n) - load
        if spare <= ZERO:
            continue
        candidate = minimum is None and load * HUNDRED <= D(n) * p["max_occupancy_pct"]
        if n != agents and not candidate:
            continue
        # 一、二坐席直接用化简式，避免 B 的中间舍入改变精确中点的进位。
        if n == 1:
            pw = load
        elif n == 2:
            pw = load * load / (D(2) + load)
        else:
            pw = D(n) * blocking / (spare + load * blocking)
        sl = HUNDRED * (ONE - pw * (-spare * p["target_sec"] / aht).exp())
        if n == agents:
            current_pw, current_sl = pw, sl
        if candidate and sl >= p["target_pct"]:
            minimum, required_sl = n, sl
    return minimum, current_pw, current_sl, required_sl


def interval(row, p, alerts):
    key = row["id"]
    rate = number(row["lambda"], "lambda", D(10000))
    aht = number(row["aht_sec"], "aht_sec", D(86400), True)
    agents = integer(row["agents"], "agents", 20000)
    load = rate * aht
    if load > D(10000) or load * HUNDRED > D(20000) * p["max_occupancy_pct"]:
        raise ValueError("负荷超过 10000 Erlang 或占用约束需要超过 20000 人")
    minimum, pw, sl, required_sl = solve(load, aht, agents, p)
    fte = D(minimum) * HUNDRED / (HUNDRED - p["shrinkage_pct"])
    occupancy = load * HUNDRED / D(agents) if agents else (None if load else ZERO)
    asa = abandon = None

    def alert(level, code, message):
        alerts.append(dict(id=key, level=level, code=code, message=message))

    if pw is None:
        alert("CRITICAL", "UNSTABLE", "在岗人数不超过正负荷，无有限稳态。")
    else:
        if load:
            spare = D(agents) - load
            asa = pw * aht / spare
            abandon = HUNDRED * pw * (-spare * p["patience_sec"] / aht).exp()
        else:
            asa = abandon = ZERO
        if sl < p["target_pct"]:
            alert("WARNING", "LOW_SL", "目标时限内应答比例不足。")
    if occupancy is not None:
        if occupancy > BURNOUT:
            alert("CRITICAL", "BURNOUT", "需求占用率超过 90%，存在过载风险。")
        if occupancy > p["max_occupancy_pct"]:
            alert("WARNING", "OVER_CAP", "需求占用率超过设定上限。")
    if minimum and load * HUNDRED > D(minimum) * BURNOUT:
        alert("CRITICAL", "PLAN_BURNOUT", "最小方案占用率超过 90%，请下调上限。")
    return dict(id=key, start_min=row["start_min"], end_min=row["end_min"],
                lambda_per_sec=fixed(rate), aht_sec=fixed(aht), agents=agents,
                erlangs=format(load.normalize(), "f"), occupancy_pct=None if occupancy is None else fixed(occupancy),
                p_wait=None if pw is None else fixed(pw),
                asa_sec=None if asa is None else fixed(asa),
                service_level_pct=None if sl is None else fixed(sl),
                abandonment_proxy_pct=None if abandon is None else fixed(abandon),
                required_active=minimum, required_sl_pct=fixed(required_sl),
                required_occupancy_pct=fixed(load * HUNDRED / D(minimum) if minimum else ZERO),
                scheduled_fte=fixed(fte), scheduled_agents=int(fte.to_integral_value(rounding=ROUND_CEILING)),
                active_gap=agents - minimum)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        fields(data, ["intervals"], ["policy"])
        p = policy(data.get("policy", {}))
        rows = data["intervals"]
        if not isinstance(rows, list) or not 1 <= len(rows) <= 96:
            raise ValueError("intervals 需要 1 至 96 个时段")
        seen = set()
        last = 0
        results, alerts = [], []
        for row in rows:
            fields(row, ["id", "start_min", "end_min", "lambda", "aht_sec", "agents"])
            key = row["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", key) or key in seen:
                raise ValueError("时段 id 格式错误或重复")
            seen.add(key)
            start = integer(row["start_min"], "start_min", 1439)
            end = integer(row["end_min"], "end_min", 1440)
            if not last <= start < end:
                raise ValueError("时段倒序、重叠或为空")
            last = end
            results.append(interval(row, p, alerts))
        return dict(policy_status="拟议 / PENDING_POLICY_PARAM", disclaimer=NOTICE,
                    policy={k: fixed(v) for k, v in dict(p, burnout_pct=BURNOUT).items()},
                    intervals=results, alerts=alerts)


def demo():
    return dict(intervals=[
        dict(id=key, start_min=start, end_min=start + 30, aht_sec=200, agents=count,
             **{"lambda": rate})
        for key, start, rate, count in [
            ("normal", 480, "0.04", 12), ("busy", 510, "0.043", 10),
            ("peak", 540, "0.05", 10)]])


def markdown(report):
    p = report["policy"]
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"**{report['policy_status']}**　目标 {p['target_sec']} 秒内应答 {p['target_pct']}%，"
             f"占用上限 {p['max_occupancy_pct']}%，过载红线 >{p['burnout_pct']}%，"
             f"损耗 {p['shrinkage_pct']}%，耐心 {p['patience_sec']} 秒。",
             "", "## 当前队列", "", "时段为当日分钟。— 表示无稳态或无定义。",
             "", "|编号|时段|每秒到达|AHT 秒|负荷|在岗|占用 %|等待概率|ASA 秒|应答达标率 %|放弃估算 %|",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in report["intervals"]:
        lines.append("|{id}|{start_min}–{end_min}|{lambda_per_sec}|{aht_sec}|{erlangs}|{agents}|"
                     "{occupancy_pct}|{p_wait}|{asa_sec}|{service_level_pct}|{abandonment_proxy_pct}|"
                     .format_map({k: "—" if v is None else v for k, v in r.items()}))
    lines += ["", "## 排班建议", "", "在岗差额为当前减最低需求，负数表示缺员。", "",
              "|编号|最低在岗|方案达标率 %|方案占用 %|排班 FTE|排班人数|在岗差额|",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for r in report["intervals"]:
        lines.append("|{id}|{required_active}|{required_sl_pct}|{required_occupancy_pct}|"
                     "{scheduled_fte}|{scheduled_agents}|{active_gap}|".format_map(r))
    lines += ["", "## 风险提示", ""]
    lines.extend("- **{level}** {id} / {code}　{message}".format_map(a) for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def decimal_token(token):
    if "e" in token.lower():
        raise ValueError("请使用普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if str(args.input) == "-" else args.input.read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique,
                              parse_float=decimal_token, parse_constant=decimal_token)
        report = calculate(data)
    except (ValueError, OSError, RecursionError, DecimalException) as exc:
        print("[ERROR] 输入无效", exc, file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
