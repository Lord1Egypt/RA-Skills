#!/usr/bin/env python3
"""计件工资保底补差核算，单人多周期。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "计件工资保底补差核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助核算，不构成最终审计结论，须由人工复核。"
ZERO = D("0")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 30 or value.as_tuple().exponent < -12:
            raise ValueError(f"{key} 超出十进制范围")
        raw = format(value, "f")
    else:
        raw = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,12})?", raw):
        raise ValueError(f"{key} 仅允许普通十进制，整数最多30位，小数最多12位")
    n = D(raw)
    if n < ZERO:
        raise ValueError(f"{key} 不能为负")
    return n or ZERO


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("禁止科学计数法")
    return number(raw, "JSON 数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象字段必须严格为 {names}")


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[A-Za-z0-9\u4e00-\u9fff][A-Za-z0-9\u4e00-\u9fff_.-]{0,63}", value):
        raise ValueError("周期或工票标识无效")
    return value


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    return format(n.quantize(D("0.01"), rounding=ROUND_HALF_UP), "f")


def calculate(data):
    # 每个因子最多42位有效数字，乘积最多84位，预留累计进位。
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "periods")
    if not isinstance(data["periods"], list) or not data["periods"]:
        raise ValueError("periods 必须为非空数组")
    seen_periods = set()
    origins = {}
    conflicts = []
    warnings = []
    rows = []
    total_earnings = total_gap = ZERO
    for period in data["periods"]:
        fields(period, "period_id hours hourly_floor tickets")
        pid = identifier(period["period_id"])
        if pid in seen_periods:
            raise ValueError("period_id 重复")
        seen_periods.add(pid)
        hours = number(period["hours"], "hours")
        floor = number(period["hourly_floor"], "hourly_floor")
        if not isinstance(period["tickets"], list):
            raise ValueError("tickets 必须为数组")
        earnings = ZERO
        details = []
        for ticket in period["tickets"]:
            fields(ticket, "ticket_id accepted_units task_rate")
            tid = identifier(ticket["ticket_id"])
            units = number(ticket["accepted_units"], "accepted_units")
            rate = number(ticket["task_rate"], "task_rate")
            if units and not hours:
                raise ValueError("有验收量时工时必须为正")
            if tid in origins:
                conflicts.append(dict(level="CRITICAL", code="DUPLICATE_TICKET",
                                      period_id=pid, ticket_id=tid, first_period_id=origins[tid]))
                continue
            origins[tid] = pid
            amount = units * rate
            earnings += amount
            details.append(dict(ticket_id=tid, accepted_units=plain(units),
                                task_rate=plain(rate), amount=money(amount)))
        guarantee = hours * floor
        gap = max(ZERO, guarantee - earnings)
        if gap:
            warnings.append(dict(level="WARNING", code="TOP_UP", period_id=pid))
        total_earnings += earnings
        total_gap += gap
        rows.append(dict(period_id=pid, hours=plain(hours), hourly_floor=plain(floor),
                         tickets=details, earnings=money(earnings),
                         guarantee=money(guarantee), top_up=money(gap)))
    report = dict(policy=POLICY, disclaimer=NOTICE, alerts=conflicts or warnings,
                  periods=[], totals=None)
    if not conflicts:
        report.update(periods=rows, totals=dict(earnings=money(total_earnings),
                      top_up=money(total_gap), payable=money(total_earnings + total_gap)))
    return report


def build_demo_data():
    def ticket(tid, units, rate):
        return dict(ticket_id=tid, accepted_units=units, task_rate=rate)

    return dict(periods=[
        dict(period_id="甲", hours=8, hourly_floor=20,
             tickets=[ticket("A1", 40, 3), ticket("A2", 20, 2)]),
        dict(period_id="乙", hours=8, hourly_floor=20, tickets=[ticket("B1", 30, 4)]),
        dict(period_id="丙", hours=6, hourly_floor=20, tickets=[ticket("A1", 10, 5)])])


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"小时保底标准为{report['policy']}。金额单位为元。",
             report["disclaimer"], "", "## 复核提示", ""]
    for alert in report["alerts"]:
        prefix = f"- **{alert['level']}** {alert['code']} 周期 `{alert['period_id']}`"
        if alert["code"] == "DUPLICATE_TICKET":
            lines.append(prefix + f" 工票 `{alert['ticket_id']}` 重复，首次出现于周期 `{alert['first_period_id']}`。")
        else:
            lines.append(prefix + " 计件收入低于保底。")
    if not report["alerts"]:
        lines.append("无预警。")
    totals = report["totals"]
    if totals is None:
        return "\n".join(lines + ["", "工票冲突，暂停核算。请核对后重新运行。"])
    lines += ["", "## 周期核算", "", "|周期|工时|小时保底|计件收入|保底额|补差|",
              "|---|---:|---:|---:|---:|---:|"]
    for p in report["periods"]:
        lines.append("|`{period_id}`|{hours}|{hourly_floor}|{earnings}|{guarantee}|{top_up}|".format(**p))
    lines += ["", "计件收入 {earnings} 元，补差 {top_up} 元，应付 {payable} 元。".format(**totals),
              "各期独立补差，按未舍入值汇总后四舍五入至分。", "", "## 工票明细", "",
              "|周期|工票|验收量|单价|金额|", "|---|---|---:|---:|---:|"]
    for p in report["periods"]:
        for t in p["tickets"]:
            lines.append("|`{}`|`{ticket_id}`|{accepted_units}|{task_rate}|{amount}|".format(p["period_id"], **t))
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="工票冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["totals"] is None else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
