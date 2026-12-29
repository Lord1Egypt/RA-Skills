#!/usr/bin/env python3
"""水库连续亏缺调蓄容量测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "水库连续亏缺调蓄容量测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，须人工复核，不作为最终审计或调度依据。"
ZERO = Decimal("0")
STEP = Decimal("0.01")


def volume(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, Decimal):
        if not value.is_finite() or value.adjusted() >= 30 or value.as_tuple().exponent < -12:
            raise ValueError(f"{key} 数值超出范围")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,12})?", token):
        raise ValueError(f"{key} 须用普通十进制，整数最多30位，小数最多12位")
    number = Decimal(token)
    if number < ZERO:
        raise ValueError(f"{key} 不可为负")
    return number or ZERO


def decimal_token(token):
    if "e" in token or "E" in token:
        raise ValueError("不支持科学计数法")
    return token  # 保留原文，避免极小数转换为指数形式。


def invalid_constant(token):
    raise ValueError("不支持非有限数")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_input(raw):
    return json.loads(raw, parse_float=decimal_token, parse_constant=invalid_constant,
                      object_pairs_hook=unique_object)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def index(value, key):
    if type(value) is not int or not 1 <= value <= 100000:
        raise ValueError(f"{key} 须为 1 至 100000 的整数")
    return value


def display(value):
    rounded = value.quantize(STEP, rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    # 两项相加并累积十万期，最多 36 位整数、12 位小数。
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "periods", "capacity period_count")
    periods = data["periods"]
    if not isinstance(periods, list) or not 1 <= len(periods) <= 100000:
        raise ValueError("periods 须为含 1 至 100000 条记录的数组")
    end = index(data["period_count"], "period_count") if "period_count" in data else None
    capacity = volume(data["capacity"], "capacity") if "capacity" in data else None
    previous = 0
    peak = deficit = ZERO
    peak_period = span = None
    rows, alerts = [], []

    def gap(start, stop):
        interval = str(start) if start == stop else f"{start} 至 {stop}"
        alerts.append(dict(level="WARNING", code="MISSING_PERIODS",
                           message=f"缺少第 {interval} 期，分段从零起算，峰值仅为下界。"))

    for row in periods:
        fields(row, "period inflow release evaporation")
        p = index(row["period"], "period")
        if p <= previous or (end is not None and p > end):
            raise ValueError("期号须唯一、严格递增且不超出统计范围")
        if p > previous + 1:
            gap(previous + 1, p - 1)
            deficit = ZERO
        incoming, release, evaporation = (
            volume(row[k], f"第 {p} 期 {k}") for k in ("inflow", "release", "evaporation")
        )
        demand = release + evaporation - incoming
        deficit = max(ZERO, deficit + demand)
        if deficit > ZERO:
            if span is None:
                span = dict(start=p, end=p)
            elif span["end"] == p - 1:
                span["end"] = p
        if deficit > peak:
            peak, peak_period = deficit, p
        rows.append(dict(period=p, net_demand=display(demand), deficit=display(deficit)))
        previous = p

    if end is not None and end > previous:
        gap(previous + 1, end)
    if capacity is not None and peak > capacity:
        alerts.append(dict(level="CRITICAL", code="CAPACITY_EXCEEDED",
                           message="未舍入亏缺峰值超过拟议容量，请复核。"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                capacity=display(capacity) if capacity is not None else None,
                peak_storage=display(peak), peak_period=peak_period,
                first_deficit_span=span, periods=rows, alerts=alerts)


def build_demo_data():
    return dict(capacity="45", periods=[
        dict(period=1, inflow=120, release=90, evaporation=5),
        dict(period=2, inflow=70, release=95, evaporation=5),
        dict(period=3, inflow=80, release=100, evaporation=4),
        dict(period=4, inflow=160, release=90, evaporation=5),
        dict(period=6, inflow=85, release=90, evaporation=3),
    ])


def render_markdown(report):
    span = report["first_deficit_span"]
    interval = f"第 {span['start']} 至 {span['end']} 期" if span else "无"
    limit = report["capacity"] if report["capacity"] is not None else "未提供"
    lines = [f"# {TITLE}", "", NOTICE, "", f"容量参数为{POLICY}。体积单位为万立方米。",
             "", "## 测算结果", "", f"- 拟议容量 {limit}",
             f"- 调蓄容量峰值 {report['peak_storage']}，首次峰值期号 {report['peak_period'] or '无'}",
             f"- 首次观测亏缺区间 {interval}", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 逐期水量平衡", "", "|期号|净需求|期末亏缺|", "|---:|---:|---:|"]
    lines.extend(f"|{r['period']}|{r['net_demand']}|{r['deficit']}|" for r in report["periods"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请使用 --help 查看用法。\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="读取 UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_input(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
