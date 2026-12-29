#!/usr/bin/env python3
"""电力偏差双价结算与对账。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "电力偏差双价结算与对账"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助对账工具，不构成最终审计或结算依据。"
ZERO = Decimal("0")
CENT = Decimal("0.01")
ROOT = "expected_count intervals statement_cash tolerance"
ROW = "interval_id contracted_mwh metered_mwh contract_price surplus_price deficit_price"


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_number(token):
    if "e" in token or "E" in token or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法和非有限值")
    if len(token) > 64:
        raise ValueError("数字过长")
    return Decimal(token)


def load_json(source):
    return json.loads(source, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象须且仅须包含 {names}")


def number(obj, key, *, signed=False, digits=24, places=12):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str):
        if not re.fullmatch(r"-?[0-9]{1,48}(?:\.[0-9]{1,12})?", value):
            raise ValueError(f"{key} 格式无效")
    n = Decimal(value)
    if (not n.is_finite() or n.as_tuple().exponent < -places
            or n.adjusted() >= digits or (not signed and n < ZERO)):
        raise ValueError(f"{key} 超出范围或精度限制")
    return n or ZERO


def plain(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def cash(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded or ZERO, ".2f")


def calculate(data):
    fields(data, ROOT)
    rows = data["intervals"]
    count = number(data, "expected_count", digits=6)
    if not isinstance(rows, list) or not rows or count != len(rows):
        raise ValueError("intervals 不能为空，且须与 expected_count 一致")
    statement = number(data, "statement_cash", signed=True, digits=48, places=2)
    tolerance = number(data, "tolerance", digits=48, places=2)
    details = []
    with localcontext() as ctx:
        # 两个 24+12 位数相乘，累计至多六位数个时段，预留进位。
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        total = ZERO
        for index, row in enumerate(rows, 1):
            fields(row, ROW)
            if number(row, "interval_id", digits=6) != index:
                raise ValueError(f"第 {index} 个时段编号错误，检查重复、缺失或乱序")
            contracted = number(row, "contracted_mwh")
            metered = number(row, "metered_mwh")
            contract = number(row, "contract_price", signed=True)
            surplus = number(row, "surplus_price", signed=True)
            deficit = number(row, "deficit_price", signed=True)
            delta = metered - contracted
            base = contracted * contract
            adjustment = max(delta, ZERO) * surplus - max(-delta, ZERO) * deficit
            net = base + adjustment
            total += net
            details.append(dict(interval_id=index, contracted_mwh=plain(contracted),
                                metered_mwh=plain(metered), contract_price=plain(contract),
                                surplus_price=plain(surplus), deficit_price=plain(deficit),
                                delta_mwh=plain(delta), contract_cash=plain(base),
                                adjustment_cash=plain(adjustment), interval_cash=plain(net)))
        settled = total.quantize(CENT, rounding=ROUND_HALF_UP)
        gap = abs(settled - statement)
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, expected_count=len(rows),
                    intervals=details, total_cash=cash(settled), statement_cash=cash(statement),
                    absolute_gap=cash(gap), tolerance=cash(tolerance),
                    status="CRITICAL" if gap > tolerance else "OK")


def render_markdown(report):
    result = "差额超出容差，请复核。" if report["status"] == "CRITICAL" else "差额在容差内。"
    lines = [
        f"# {TITLE}", "", report["disclaimer"], "", "## 总额核对", "",
        f"**{report['status']}** {result}",
        f"共 {report['expected_count']} 个时段，结算总额 {report['total_cash']} 元，"
        f"账单金额 {report['statement_cash']} 元，绝对差额 {report['absolute_gap']} 元。",
        f"容差 {report['tolerance']} 元（{report['policy']}）。",
        "", "## 时段明细", "", "电量单位为 MWh，单价为元/MWh，金额为元。汇总后四舍五入到分。",
        "", "|序号|合同量|计量量|合同价|盈余价|短缺价|偏差量|合同额|偏差调整|时段额|",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    keys = ROW.split() + ["delta_mwh", "contract_cash", "adjustment_cash", "interval_cash"]
    for row in report["intervals"]:
        lines.append("|" + "|".join(str(row[k]) for k in keys) + "|")
    return "\n".join(lines)


def build_demo_data():
    return dict(expected_count=3, statement_cash="9000.00", tolerance="0.50", intervals=[
        dict(interval_id=1, contracted_mwh=10, metered_mwh=10,
             contract_price=300, surplus_price=240, deficit_price=360),
        dict(interval_id=2, contracted_mwh=10, metered_mwh="10.5",
             contract_price=300, surplus_price=-20, deficit_price=360),
        dict(interval_id=3, contracted_mwh=10, metered_mwh="9.5",
             contract_price=300, surplus_price=240, deficit_price=360),
    ])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="读取 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="超出容差时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
