#!/usr/bin/env python3
"""固定制造费用正常产能分摊。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "固定制造费用正常产能分摊"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或记账依据。"
REQUIRED = {"id", "fixed_overhead", "normal_capacity", "actual_output", "sold_units"}
CENT = D("0.01")


def parse_decimal(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("须为普通十进制数，整数最多 30 位，小数最多 12 位")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=parse_decimal, parse_float=parse_decimal,
                      parse_constant=parse_decimal, object_pairs_hook=unique_object)


def number(row, key):
    value = row[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 30 or value.as_tuple().exponent < -12:
            raise ValueError(f"{key} 数值越界")
        n = value
    else:
        n = parse_decimal(str(value))
    if n < 0:
        raise ValueError(f"{key} 不得为负")
    return n if n else D(0)


def rounded(n, unit=CENT):
    result = n.quantize(unit, rounding=ROUND_HALF_UP)
    return result if result else result.copy_abs()


def quantity(n):
    return format(n.normalize(), "f")


def allocate(row, alerts):
    ident = row["id"]
    overhead = number(row, "fixed_overhead")
    normal = number(row, "normal_capacity")
    actual = number(row, "actual_output")
    sold = number(row, "sold_units")
    if not normal or sold > actual:
        raise ValueError("normal_capacity 必须为正且 sold_units 不得超过 actual_output")
    base = max(normal, actual)
    unsold = actual - sold
    # 先乘再除，避免循环小数单位费率使半分边界向下偏移。
    sold_cost = rounded(overhead * sold / base)
    inventory = rounded(overhead * unsold / base)
    expense = rounded(overhead * (base - actual) / base)
    total = rounded(overhead)
    subtotal = sold_cost + inventory + expense
    adjustment = rounded(total - subtotal)
    reported = None
    if "reported_unabsorbed" in row:
        reported = rounded(number(row, "reported_unabsorbed"))
    if overhead and actual < normal:
        alerts.append(dict(id=ident, level="WARNING", code="UNDER_CAPACITY",
                           message="实际产量低于正常产能，未分摊部分应计入当期费用。"))
    if reported is not None and reported != expense:
        alerts.append(dict(id=ident, level="CRITICAL", code="EXPENSE_CONFLICT",
                           message=f"填报费用 {reported} 与测算费用 {expense} 不符。"))
    return dict(id=ident, fixed_overhead=str(total), normal_capacity=quantity(normal),
                actual_output=quantity(actual), sold_units=quantity(sold),
                unsold_units=quantity(unsold), allocation_base=quantity(base),
                unit_rate=str(rounded(overhead / base, D("0.000001"))),
                sold_cost=str(sold_cost), inventory_cost=str(inventory),
                unabsorbed_expense=str(expense),
                reported_unabsorbed=None if reported is None else str(reported),
                rounding_adjustment=str(adjustment), reconciled_total=str(subtotal + adjustment))


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"records"}:
        raise ValueError("顶层仅接受 records")
    records = data["records"]
    if not isinstance(records, list) or not records:
        raise ValueError("records 须为非空数组")
    seen = set()
    results, alerts = [], []
    with localcontext() as ctx:
        # 单个输入最多 42 位有效数字，为乘积及除法舍入留足余量。
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        for row in records:
            if not isinstance(row, dict) or set(row) - {"reported_unabsorbed"} != REQUIRED:
                raise ValueError("记录字段缺失或多余")
            ident = row["id"]
            if not isinstance(ident, str) or not re.fullmatch(r"[\w.-]{1,64}", ident):
                raise ValueError("id 仅允许 1 至 64 个字母、数字、下划线、点或短横线")
            if ident in seen:
                raise ValueError("id 重复")
            seen.add(ident)
            results.append(allocate(row, alerts))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, records=results, alerts=alerts)


def build_demo_data():
    return {"records": [
        dict(id="A", fixed_overhead=48000, normal_capacity=8000, actual_output=9600,
             sold_units=7200),
        dict(id="B", fixed_overhead=48000, normal_capacity=8000, actual_output=6000,
             sold_units=4000, reported_unabsorbed=0),
    ]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"正常产能参数为{POLICY}。金额单位为元。", "",
             "## 复核提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** `{a['id']}` {a['code']}　{a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    for r in report["records"]:
        lines.extend(["", f"## 记录 `{r['id']}`", "",
                      f"固定制造费用 {r['fixed_overhead']}，正常产能 {r['normal_capacity']}，"
                      f"实际产量 {r['actual_output']}，分摊基数 {r['allocation_base']}，"
                      f"单位费率 {r['unit_rate']}。", "",
                      "|项目|数量|金额|", "|---|---:|---:|",
                      f"|已售成本|{r['sold_units']}|{r['sold_cost']}|",
                      f"|未售存货|{r['unsold_units']}|{r['inventory_cost']}|",
                      f"|未分摊当期费用|—|{r['unabsorbed_expense']}|",
                      f"|舍入尾差|—|{r['rounding_adjustment']}|",
                      f"|核对合计|—|{r['reconciled_total']}|", "",
                      f"填报未分摊费用为 {r['reported_unabsorbed'] or '未提供'}。"])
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
    parser.add_argument("--strict-exit", action="store_true", help="费用冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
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
