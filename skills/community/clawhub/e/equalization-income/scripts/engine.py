#!/usr/bin/env python3
"""基金申购收益平准核算，单次分配辅助复核。"""

import argparse
import json
import re
import sys
from collections import Counter
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "基金申购收益平准核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论。合计仅含通过校验的批次。"
ZERO = Decimal("0")
CENT = Decimal("0.01")
KINDS = {"original": "原持有", "incoming": "新申购"}
AMOUNTS = ("payout", "capital_return", "earned_income")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须为十进制数")
    raw = format(value, "f") if isinstance(value, Decimal) else str(value)
    if not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,24})?", raw):
        raise ValueError(f"{key} 仅允许普通十进制，整数最多 40 位，小数最多 24 位")
    return Decimal(raw) or ZERO


def parse_number(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return number(token, "JSON 数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_json(raw):
    return json.loads(raw, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象字段必须恰为 {keys}")


def validate_lot(row):
    fields(row, "lot_id kind units accrued_per_unit")
    key = row["lot_id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_.\-一-鿿]{1,64}", key):
        raise ValueError("lot_id 格式无效")
    kind = row["kind"]
    if not isinstance(kind, str) or kind not in KINDS:
        raise ValueError("kind 须为 original 或 incoming")
    units = number(row["units"], "units")
    if units <= ZERO:
        raise ValueError("units 必须大于零")
    return key, kind, units, number(row["accrued_per_unit"], "accrued_per_unit")


def plain(value):
    raw = format(value, "f")
    return raw.rstrip("0").rstrip(".") if "." in raw else raw


def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def calculate(data):
    fields(data, "distribution_per_unit lots")
    dist = number(data["distribution_per_unit"], "distribution_per_unit")
    if dist < ZERO:
        raise ValueError("distribution_per_unit 不得为负")
    if not isinstance(data["lots"], list) or not data["lots"]:
        raise ValueError("lots 必须为非空数组")
    lots = [validate_lot(row) for row in data["lots"]]
    counts = Counter(row[0] for row in lots)
    rows, alerts = [], []
    totals = {group: dict.fromkeys(AMOUNTS, Decimal("0.00")) for group in (*KINDS, "all")}

    with localcontext() as ctx:
        # 两个最多 64 位的系数相乘，再为累加留出进位空间。
        ctx.prec = 128 + len(str(len(lots)))
        ctx.rounding = ROUND_HALF_UP
        for index, (key, kind, units, accrued) in enumerate(lots, 1):
            def alert(level, code, message):
                alerts.append(dict(index=index, lot_id=key, level=level, code=code, message=message))

            if counts[key] > 1:
                alert("CRITICAL", "DUPLICATE_LOT", "编号重复，同号批次全部排除")
            if accrued < ZERO:
                alert("CRITICAL", "NEGATIVE_ACCRUAL", "申购应计为负，排除此批")
            elif kind == "original" and accrued > ZERO:
                alert("CRITICAL", "ORIGINAL_CONFLICT", "原持有批次申购应计应为零，排除此批")
            if counts[key] > 1 or accrued < ZERO or (kind == "original" and accrued > ZERO):
                continue
            if accrued > dist:
                alert("WARNING", "CAPPED", "每份返还已按每份分配额封顶")
            returned = min(accrued, dist)
            payout = money(units * dist)
            capital = money(units * returned)
            amounts = dict(payout=payout, capital_return=capital, earned_income=payout - capital)
            rows.append(dict(index=index, lot_id=key, kind=kind, units=plain(units),
                             accrued_per_unit=plain(accrued), returned_per_unit=plain(returned),
                             **{name: str(value) for name, value in amounts.items()}))
            for group in (kind, "all"):
                for name, value in amounts.items():
                    totals[group][name] += value

    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, distribution_per_unit=plain(dist),
                lots=rows, totals={k: {n: str(v) for n, v in t.items()} for k, t in totals.items()},
                alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"核算口径为{POLICY}。每份分配 {report['distribution_per_unit']} 元。",
             "", "## 复核提示", ""]
    for a in report["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} 第 {a['index']} 条 `{a['lot_id']}` {a['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 有效批次（金额单位为元）", "",
              "|序号|编号|类别|份额|每份应计|每份返还|派发额|本金返还|实得收益|",
              "|---:|---|---|---:|---:|---:|---:|---:|---:|"]
    for row in report["lots"]:
        lines.append(f"|{row['index']}|`{row['lot_id']}`|{KINDS[row['kind']]}|{row['units']}|"
                     f"{row['accrued_per_unit']}|{row['returned_per_unit']}|{row['payout']}|"
                     f"{row['capital_return']}|{row['earned_income']}|")
    lines += ["", "## 汇总（元）", "", "|类别|派发额|本金返还|实得收益|", "|---|---:|---:|---:|"]
    for group, amounts in report["totals"].items():
        lines.append("|" + KINDS.get(group, "合计") + "|" + "|".join(amounts[k] for k in AMOUNTS) + "|")
    return "\n".join(lines)


def build_demo_data():
    return dict(distribution_per_unit="0.08", lots=[
        dict(lot_id="A", kind="original", units=1000, accrued_per_unit=0),
        dict(lot_id="B", kind="incoming", units="250.5", accrued_per_unit="0.03"),
        dict(lot_id="C", kind="incoming", units=300, accrued_per_unit="0.09"),
        dict(lot_id="D", kind="incoming", units=100, accrued_per_unit="-0.01"),
        dict(lot_id="D", kind="incoming", units=200, accrued_per_unit=0),
    ])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
