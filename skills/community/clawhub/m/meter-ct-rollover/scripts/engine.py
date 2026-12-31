#!/usr/bin/env python3
"""互感倍率与电表翻转核量。"""

import argparse
import json
import re
import sys
from datetime import datetime
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "互感倍率与电表翻转核量"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助核量工具，不构成最终审计或结算结论。"
ZERO = D("0")


def numeric_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("只接受普通十进制数，整数最多30位，小数最多12位")
    return D(token)


def number(value, key, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为数值")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 30:
            raise ValueError(f"{key} 超出数值范围")
        n = value
    else:
        n = numeric_token(str(value))
    if n < ZERO or (positive and not n):
        raise ValueError(f"{key} 须为" + ("正数" if positive else "非负数"))
    return n or ZERO


def plain(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def energy(n):
    rounded = n.quantize(D("0.001"), rounding=ROUND_HALF_UP)
    return format(rounded.copy_abs() if not rounded else rounded, "f")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def ordered(rows, minimum):
    if not isinstance(rows, list) or not minimum <= len(rows) <= 100000:
        raise ValueError(f"记录数组须有 {minimum} 至 100000 项")
    previous = ""
    for row in rows:
        at = row.get("at") if isinstance(row, dict) else None
        if not isinstance(at, str) or not re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}", at):
            raise ValueError("at 须为 YYYY-MM-DDTHH:MM:SS")
        datetime.fromisoformat(at)
        if at <= previous:
            raise ValueError("时间须严格递增")
        previous = at
        yield at, row


def calculate(data):
    with localcontext() as ctx:
        # 四个最多30位整数因子，最多五位累计进位，保留全部小数。
        ctx.prec = 180
        ctx.rounding = ROUND_HALF_UP
        return reconcile(data)


def reconcile(data):
    fields(data, "modulus readings ratios billed_kwh", "tolerance_kwh jump_kwh")
    modulus = number(data["modulus"], "modulus", True)
    billed = number(data["billed_kwh"], "billed_kwh")
    tolerance = number(data.get("tolerance_kwh", "0.001"), "tolerance_kwh")
    jump = number(data.get("jump_kwh", "1000"), "jump_kwh", True)
    points = {}
    ids = set()
    for at, row in ordered(data["readings"], 2):
        fields(row, "id at value wraps" if points else "id at value")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key) or key in ids:
            raise ValueError("读数 ID 无效或重复")
        ids.add(key)
        value = number(row["value"], "value")
        turns = number(row.get("wraps", ZERO), "wraps")
        if value >= modulus or turns != turns.to_integral_value():
            raise ValueError("读数须小于模数，翻转圈数须为整数")
        points[at] = (key, value, turns)

    ratios = {}
    for at, row in ordered(data["ratios"], 1):
        fields(row, "at ct pt")
        if at not in points or at == next(reversed(points)):
            raise ValueError("倍率生效点须有实读数，且早于末次读数")
        ratios[at] = (number(row["ct"], "ct", True), number(row["pt"], "pt", True))
    if next(iter(points)) not in ratios:
        raise ValueError("首读时刻缺少倍率")

    intervals, alerts = [], []
    total = ZERO
    times = list(points)
    for start, end in zip(times, times[1:]):
        if start in ratios:
            ct, pt = ratios[start]
        first, before, _ = points[start]
        last, after, turns = points[end]
        delta = after - before + turns * modulus
        if delta < ZERO:
            raise ValueError(f"{first} 至 {last} 展开后增量为负，请核查圈数")
        kwh = delta * ct * pt
        total += kwh
        is_jump = kwh > jump
        intervals.append(dict(start=start, end=end, start_id=first, end_id=last,
                              before=plain(before), after=plain(after), wraps=plain(turns),
                              delta=plain(delta), ct=plain(ct), pt=plain(pt),
                              energy_kwh=energy(kwh), jump=is_jump))
        if is_jump:
            alerts.append(dict(level="WARNING", code="JUMP",
                               message=f"{first} 至 {last} 区间电量超出跳变阈值"))
    difference = total - billed
    if abs(difference) > tolerance:
        alerts.append(dict(level="CRITICAL", code="BILL_CONFLICT",
                           message="核量与账单的绝对差额超出容差"))
    return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, modulus=plain(modulus),
                tolerance_kwh=plain(tolerance), jump_kwh=plain(jump), intervals=intervals,
                total_kwh=energy(total), billed_kwh=plain(billed),
                difference_kwh=energy(difference), alerts=alerts)


def build_demo_data():
    times = [f"2026-01-0{i}T00:00:00" for i in range(1, 5)]
    return dict(modulus=10000, billed_kwh=1700,
                readings=[dict(id="A", at=times[0], value=9998),
                          dict(id="B", at=times[1], value=1, wraps=1),
                          dict(id="C", at=times[2], value=16, wraps=0),
                          dict(id="D", at=times[3], value=17, wraps=0)],
                ratios=[dict(at=times[0], ct=40, pt=1), dict(at=times[1], ct=50, pt=2)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"阈值为{POLICY}。跳变阈值 {r['jump_kwh']} kWh，"
             f"账单容差 {r['tolerance_kwh']} kWh。", "", "## 账单核对", "",
             f"核量 {r['total_kwh']} kWh，账单 {r['billed_kwh']} kWh，"
             f"核量减账单 {r['difference_kwh']} kWh。", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", f"## 分段核量（模数 {r['modulus']}）", "",
              "|起点|终点|起读|止读|圈数|增量|CT|PT|电量 kWh|跳变|",
              "|---|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for i in r["intervals"]:
        lines.append(f"|{i['start_id']} {i['start']}|{i['end_id']} {i['end']}|"
                     f"{i['before']}|{i['after']}|{i['wraps']}|{i['delta']}|"
                     f"{i['ct']}|{i['pt']}|{i['energy_kwh']}|{'是' if i['jump'] else '否'}|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=numeric_token,
                      parse_float=numeric_token, parse_constant=numeric_token,
                      object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
