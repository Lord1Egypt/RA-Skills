#!/usr/bin/env python3
"""基金高水位业绩报酬计提与结算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "基金高水位业绩报酬计提与结算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "仅为辅助测算工具，不构成最终审计结论或付款指令。"
ZERO = D("0")
CENT = D("0.01")
REQUIRED = {"series_id", "units", "opening_mark", "pre_fee_nav", "fee_rate", "crystallize"}


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    raw = str(value) if isinstance(value, int) else value
    if isinstance(raw, str):
        if not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,24})?", raw):
            raise ValueError(f"{key} 需要普通十进制，整数最多 40 位，小数最多 24 位")
        raw = D(raw)
    if not raw.is_finite() or raw < ZERO or raw.adjusted() >= 40 or raw.as_tuple().exponent < -24:
        raise ValueError(f"{key} 超出非负十进制范围")
    return raw if raw else ZERO


def parse_number(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return number(token, "JSON 数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_data(source):
    return json.loads(source, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP)


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"series"}:
        raise ValueError("顶层对象仅允许 series")
    rows = data["series"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError("series 必须包含 1 至 10000 条记录")
    seen = set()
    results, alerts = [], []
    accrued_total = payable_total = ZERO
    with localcontext() as ctx:
        # 三个因子最多各 64 位，汇总另留进位空间。
        ctx.prec = 200
        ctx.rounding = ROUND_HALF_UP
        for index, row in enumerate(rows):
            if not isinstance(row, dict) or not REQUIRED <= row.keys() <= REQUIRED | {"reported_payable"}:
                raise ValueError(f"series[{index}] 字段缺失或多余")
            sid = row["series_id"]
            if not isinstance(sid, str) or not re.fullmatch(r"[\w.-]{1,64}", sid):
                raise ValueError(f"series[{index}] 标识无效")
            if sid in seen:
                raise ValueError(f"series[{index}] 系列重复")
            seen.add(sid)
            flag = row["crystallize"]
            if not isinstance(flag, bool):
                raise ValueError("crystallize 必须是布尔值")
            units = number(row["units"], "units")
            mark = number(row["opening_mark"], "opening_mark")
            nav = number(row["pre_fee_nav"], "pre_fee_nav")
            rate = number(row["fee_rate"], "fee_rate")
            if not units or rate > D("1"):
                raise ValueError("份额须为正，费率须在 [0,1] 内")

            excess = max(ZERO, nav - mark)
            unit_fee = excess * rate
            after = nav - unit_fee
            closing = max(mark, after) if flag else mark
            accrued = money(unit_fee * units)
            payable = accrued if flag else money(ZERO)
            accrued_total += accrued
            payable_total += payable
            reported = None
            if "reported_payable" in row:
                amount = number(row["reported_payable"], "reported_payable")
                if amount != money(amount):
                    raise ValueError("reported_payable 须为整分")
                reported = str(money(amount))
                if amount != payable:
                    alerts.append(dict(level="CRITICAL", code="PAYABLE_CONFLICT",
                                       series_id=sid, message=f"申报应付 {reported} 与测算应付 {payable} 不符"))
            results.append(dict(series_id=sid, units=plain(units), opening_mark=plain(mark),
                                pre_fee_nav=plain(nav), fee_rate=plain(rate), crystallize=flag,
                                unit_excess=plain(excess), unit_fee=plain(unit_fee),
                                post_fee_nav=plain(after), closing_mark=plain(closing),
                                accrued_fee=str(accrued), payable_fee=str(payable),
                                reported_payable=reported))
        return dict(skill_id="327_fund_high_water_mark", policy=POLICY, disclaimer=DISCLAIMER,
                    series=results, total_accrued=str(accrued_total), total_payable=str(payable_total),
                    total_uncrystallized=str(accrued_total - payable_total), alerts=alerts)


def build_demo_data():
    return {"series": [
        dict(series_id="A", units=10000, opening_mark="1.1", pre_fee_nav="1.25",
             fee_rate="0.2", crystallize=True, reported_payable=300),
        dict(series_id="B", units=5000, opening_mark=1, pre_fee_nav="1.08",
             fee_rate="0.2", crystallize=False, reported_payable=80),
        dict(series_id="C", units=2000, opening_mark="1.2", pre_fee_nav="1.05",
             fee_rate="0.15", crystallize=True),
    ]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"高水位、费率与结算参数均为{report['policy']}。金额单位为元。", "",
             f"计提合计 **{report['total_accrued']}**，其中应付 **{report['total_payable']}**，"
             f"未结算 **{report['total_uncrystallized']}**。", "",
             "## 系列明细", "",
             "|系列|份额|期初高水位|费前净值|费率|正超额|单位费用|费后净值|结算|期末高水位|计提|应付|申报应付|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|"]
    for row in report["series"]:
        lines.append(("|`{series_id}`|{units}|{opening_mark}|{pre_fee_nav}|{fee_rate}|"
                      "{unit_excess}|{unit_fee}|{post_fee_nav}|{flag}|{closing_mark}|"
                      "{accrued_fee}|{payable_fee}|{declared}|").format(
                          **row, flag="是" if row["crystallize"] else "否",
                          declared=row["reported_payable"] or "—"))
    lines += ["", "## 核对提示", ""]
    for alert in report["alerts"]:
        lines.append("- **{level}** {code} 系列 `{series_id}`：{message}".format(**alert))
    if not report["alerts"]:
        lines.append("未发现申报冲突。未申报的系列未核对。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = load_data(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
