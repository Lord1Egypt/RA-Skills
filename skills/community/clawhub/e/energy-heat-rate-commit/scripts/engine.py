#!/usr/bin/env python3
"""单机逐小时启停费用测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "机组启停最小运行成本"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成调度指令或最终审计结论。"
ZERO = D(0)
PARAMS = ("min_output", "max_output", "startup_fee", "idle_cost", "a", "b", "c",
          "min_on_hours", "min_off_hours", "initial_age")


def number(value, key, whole=False):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 应为十进制数")
    raw = str(value)
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 精度无效")
        raw = format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", raw):
        raise ValueError(f"{key} 格式无效，限整数部分24位、小数部分12位")
    n = D(raw)
    if n < ZERO or (whole and n != n.to_integral_value()):
        raise ValueError(f"{key} 应为非负{'整数' if whole else '数'}")
    return n if n else ZERO


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names):
        raise ValueError("字段必须完整且仅含 " + ", ".join(names))


def validate(data):
    fields(data, (*PARAMS, "initial_state", "hours"))
    p = {k: number(data[k], k, k.endswith("_hours") or k == "initial_age")
         for k in PARAMS}
    if p["min_output"] > p["max_output"]:
        raise ValueError("最小出力超过最大出力")
    if data["initial_state"] not in ("off", "on"):
        raise ValueError("initial_state 应为 off 或 on")
    rows = data["hours"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("hours 应为非空数组")
    demands = []
    for i, row in enumerate(rows, 1):
        fields(row, ("hour", "required_output"))
        if number(row["hour"], "hour", True) != D(i):
            raise ValueError("hour 必须从 1 起连续递增，不可重复")
        demands.append(number(row["required_output"], "required_output"))
    return p, demands


def calculate(data):
    with localcontext() as ctx:
        # 三个至多36位的因子相乘，保留累计进位余量。
        ctx.prec = 140
        ctx.rounding = ROUND_HALF_UP
        p, demands = validate(data)
        return optimize(p, demands, data["initial_state"])


def optimize(p, demands, initial):
    limits = {"off": p["min_off_hours"], "on": p["min_on_hours"]}
    # 达到最短时长后，后续可行转移相同。回溯后再还原真实时长。
    start = (initial, min(p["initial_age"], limits[initial]))
    layer = {start: (ZERO, None)}
    alerts = []
    failed = None
    for hour, need in enumerate(demands, 1):
        output = max(need, p["min_output"])
        running = p["idle_cost"] + (p["a"] * output + p["b"]) * output + p["c"]
        winners = {}
        # 上一层按整条路径字典序排列，同一前缀先尝试停机。
        for rank, ((prev, age), (cost, link)) in enumerate(layer.items()):
            for state in ("off", "on"):
                if (state == "off" and need) or (state == "on" and output > p["max_output"]):
                    continue
                switch = state != prev
                if switch and age < limits[prev]:
                    continue
                key = (state, min(D(1) if switch else age + D(1), limits[state]))
                fee = p["startup_fee"] if switch and state == "on" else ZERO
                op = running if state == "on" else ZERO
                total = cost + fee + op
                if key not in winners or total < winners[key][0]:
                    step = (state, output if state == "on" else ZERO, fee, op, total)
                    winners[key] = (total, (step, link), (rank, state))
        if not winners:
            failed = hour
            reason = ("需求超过最大出力" if need > p["max_output"]
                      else "最短停机时间未满，无法启动")
            alerts.append(dict(level="CRITICAL", code="INFEASIBLE",
                               message=f"第 {hour} 小时需求 {plain(need)}，{reason}"))
            break
        ordered = sorted(winners, key=lambda k: winners[k][2])
        layer = {k: winners[k][:2] for k in ordered}

    best, link = min(layer.values(), key=lambda item: item[0])
    steps = []
    while link is not None:
        step, link = link
        steps.append(step)
    path = []
    prev, age = initial, p["initial_age"]
    for hour, (state, output, fee, op, total) in enumerate(reversed(steps), 1):
        age = age + D(1) if state == prev else D(1)
        prev = state
        path.append(dict(hour=hour, required_output=plain(demands[hour - 1]),
                         state=state, age=int(age), output=plain(output),
                         startup_cost=money(fee), operating_cost=money(op),
                         cumulative_cost=money(total)))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, feasible=failed is None,
                first_infeasible_hour=failed, total_cost=money(best) if failed is None else None,
                path=path, alerts=alerts)


def build_demo_data():
    return dict(min_output=20, max_output=80, startup_fee=600, idle_cost=40,
                a="0.02", b=3, c=5, min_on_hours=2, min_off_hours=2,
                initial_state="off", initial_age=1,
                hours=[dict(hour=i, required_output=n)
                       for i, n in enumerate([0, 45, 0, 52, 90], 1)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"参数均为{POLICY}。{NOTICE}", "", "## 可行性与费用", ""]
    if r["feasible"]:
        lines.append(f"全时段可行，最低总成本 {r['total_cost']} 元。")
    else:
        lines.append("**CRITICAL** " + r["alerts"][0]["message"] + "。仅列可行前缀。")
    lines += ["", "## 逐小时计划（出力 MW，费用元）", "",
              "|小时|需求|状态|连续小时|出力|启动费|运行费|累计成本|",
              "|---:|---:|:---:|---:|---:|---:|---:|---:|"]
    for row in r["path"]:
        state = "开机" if row["state"] == "on" else "停机"
        lines.append("|" + "|".join(map(str, dict(row, state=state).values())) + "|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(raw):
    if "e" in raw.lower():
        raise ValueError("禁止科学计数法")
    return number(raw, "JSON 数字")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="不可行时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_token,
            parse_int=decimal_token, parse_constant=decimal_token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and not report["feasible"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
