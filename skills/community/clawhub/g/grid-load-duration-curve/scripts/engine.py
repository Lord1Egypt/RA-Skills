#!/usr/bin/env python3
"""电网负荷持续曲线容量分解。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "电网负荷持续曲线容量分解"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不作为最终审计结论或调度依据。"
ZERO = D("0")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("须使用普通十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError("十进制数精度无效")
        token = format(value, "f")
    else:
        token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("数值限整数部分 30 位、小数部分 12 位，禁止指数及特殊值")
    n = D(token)
    if n < ZERO:
        raise ValueError("数值不能为负")
    return n or ZERO


def decimal_token(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    # 保留原始小数位，避免微小数自动转成指数形式。
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_json(source):
    return json.loads(source, parse_float=decimal_token, parse_int=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def plain(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def validate(data):
    if not isinstance(data, dict) or set(data) != {"intervals", "breakpoints_mw"}:
        raise ValueError("顶层必须且仅含 intervals 和 breakpoints_mw")
    for key in data:
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f"{key} 须为非空数组")
    bounds = [ZERO]
    for item in data["breakpoints_mw"]:
        upper = number(item)
        if upper <= bounds[-1]:
            raise ValueError("容量上限须为正且严格递增")
        bounds.append(upper)
    rows = []
    seen = set()
    for row in data["intervals"]:
        if not isinstance(row, dict) or set(row) != {"id", "load_mw", "duration_h"}:
            raise ValueError("时段必须且仅含 id、load_mw 和 duration_h")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", key):
            raise ValueError("时段标识无效")
        if key in seen:
            raise ValueError("时段标识重复")
        seen.add(key)
        load, hours = number(row["load_mw"]), number(row["duration_h"])
        if not hours:
            raise ValueError("时长必须为正")
        rows.append((load, hours, key))
    rows.sort(key=lambda row: row[0], reverse=True)
    return rows, bounds


def calculate(data):
    with localcontext() as ctx:
        # 两个至多 42 位的因子与累加位数，另留除法舍入保护位。
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        rows, bounds = validate(data)
        hours = total = ZERO
        curve = []
        for load, duration, key in rows:
            hours += duration
            total += load * duration
            curve.append(dict(id=key, load_mw=plain(load), duration_h=plain(duration),
                              cumulative_h=plain(hours)))

        # 从最小负荷起扫描。每个上限下的累计电量之差即该段电量。
        remaining = hours
        settled = covered = ZERO
        index = len(rows) - 1
        tranches = []
        for lower, upper in zip(bounds, bounds[1:]):
            while index >= 0 and rows[index][0] <= upper:
                load, duration, _ = rows[index]
                settled += load * duration
                remaining -= duration
                index -= 1
            clipped = settled + upper * remaining
            energy = clipped - covered
            covered = clipped
            width = upper - lower
            pct = energy * D("100") / (width * hours)
            tranches.append(dict(lower_mw=plain(lower), upper_mw=plain(upper),
                                 width_mw=plain(width), energy_mwh=plain(energy),
                                 utilization_pct=plain(pct.quantize(D("0.01"), rounding=ROUND_HALF_UP))))
        uncovered = total - covered
        alerts = []
        if uncovered > ZERO:
            alerts.append(dict(level="CRITICAL", code="UNCOVERED_ENERGY",
                               message="存在超出末段容量上限的未覆盖电量。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, total_h=plain(hours),
                    total_energy_mwh=plain(total), uncovered_energy_mwh=plain(uncovered),
                    curve=curve, tranches=tranches, alerts=alerts)


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"容量上限及告警规则为{POLICY}。",
             "", f"总时长 {r['total_h']} h，总电量 {r['total_energy_mwh']} MWh，"
             f"未覆盖电量 {r['uncovered_energy_mwh']} MWh。", "", "## 风险提示", ""]
    for alert in r["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']} {alert['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 容量分解", "", "|下限 MW|上限 MW|宽度 MW|电量 MWh|利用率 %|",
              "|---:|---:|---:|---:|---:|"]
    for t in r["tranches"]:
        lines.append(f"|{t['lower_mw']}|{t['upper_mw']}|{t['width_mw']}|"
                     f"{t['energy_mwh']}|{t['utilization_pct']}|")
    lines += ["", "## 负荷持续曲线", "", "|时段|负荷 MW|时长 h|累计 h|", "|---|---:|---:|---:|"]
    for row in r["curve"]:
        lines.append(f"|`{row['id']}`|{row['load_mw']}|{row['duration_h']}|{row['cumulative_h']}|")
    return "\n".join(lines)


def demo():
    return dict(breakpoints_mw=[40, 80, 100], intervals=[
        dict(id="谷段", load_mw=32, duration_h=8),
        dict(id="峰段", load_mw=112, duration_h=4),
        dict(id="平段", load_mw=72, duration_h=12)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else read_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
