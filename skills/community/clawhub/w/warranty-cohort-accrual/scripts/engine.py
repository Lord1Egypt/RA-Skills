#!/usr/bin/env python3
"""质保批次预计负债滚算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "质保批次预计负债滚算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或入账依据。"
ZERO = D("0")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def token(raw):
    if "e" in raw.lower() or not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,40})?", raw):
        raise ValueError("须用普通十进制，整数和小数部分各最多 40 位")
    return D(raw)


def parse_json(text):
    return json.loads(text, parse_int=token, parse_float=token,
                      parse_constant=token, object_pairs_hook=unique_object)


def number(obj, key, *, count=False, positive=False):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    n = token(str(value)) if not isinstance(value, D) else value
    if (not n.is_finite() or n.adjusted() >= 40 or
            not -40 <= n.as_tuple().exponent <= 0 or n < ZERO):
        raise ValueError(f"{key} 须为有效非负数")
    if count and n != n.to_integral_value():
        raise ValueError(f"{key} 须为整数")
    if positive and not n:
        raise ValueError(f"{key} 须大于零")
    return n if n else ZERO


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def money(value):
    rounded = value.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    return format(rounded.copy_abs() if not rounded else rounded, "f")


def cohort(row, seen):
    fields(row, "id units elapsed_age warranty_ages ages")
    name = row["id"]
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", name):
        raise ValueError("批次 ID 须为 1 至 64 个汉字、英文字母、数字、下划线或短横线")
    if name in seen:
        raise ValueError("批次 ID 重复")
    seen.add(name)
    units = number(row, "units", count=True, positive=True)
    elapsed = number(row, "elapsed_age", count=True)
    term = number(row, "warranty_ages", count=True, positive=True)
    ages = row["ages"]
    if elapsed > term or not isinstance(ages, list) or D(len(ages)) != term:
        raise ValueError(f"{name} 已过期数不得超过质保期数，须提供全期龄数据")
    closing = ZERO
    future = []
    for index, item in enumerate(ages, 1):
        fields(item, "age claims_per_unit repair_cost")
        age = number(item, "age", count=True, positive=True)
        if age != D(index):
            raise ValueError(f"{name} 期龄须从 1 连续递增")
        frequency = number(item, "claims_per_unit")
        cost = number(item, "repair_cost")
        if age > elapsed:
            amount = units * frequency * cost
            closing += amount
            future.append(dict(age=int(age), provision=money(amount)))
    detail = dict(id=name, units=int(units), elapsed_age=int(elapsed),
                  warranty_ages=int(term), future=future, closing_provision=money(closing))
    return closing, detail


def calculate(data):
    # Three factors with up to 40 digits on either side, plus summation headroom.
    with localcontext() as ctx:
        ctx.prec = 280
        ctx.rounding = ROUND_HALF_UP
        fields(data, "cohorts opening_provision paid_claims", "reported_closing")
        opening = number(data, "opening_provision")
        paid = number(data, "paid_claims")
        if not isinstance(data["cohorts"], list) or not data["cohorts"]:
            raise ValueError("cohorts 须为非空数组")
        seen = set()
        rows = []
        closing = ZERO
        for row in data["cohorts"]:
            amount, detail = cohort(row, seen)
            closing += amount
            rows.append(detail)
        expense = closing + paid - opening
        alerts = []
        reported = None
        if "reported_closing" in data:
            reported = money(number(data, "reported_closing"))
            if reported != money(closing):
                alerts.append(dict(level="CRITICAL", code="CLOSING_CONFLICT",
                                   message="账面期末与测算期末按分核对不符。"))
        if expense < ZERO:
            alerts.append(dict(level="WARNING", code="RELEASE",
                               message="未舍入费用为负，请复核转回。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, cohorts=rows,
                    opening_provision=money(opening), paid_claims=money(paid),
                    closing_provision=money(closing), reported_closing=reported,
                    current_expense=money(expense), accrual=money(max(expense, ZERO)),
                    release=money(max(-expense, ZERO)), alerts=alerts)


def build_demo_data():
    return parse_json("""{
      "opening_provision": 900, "paid_claims": 200, "reported_closing": 600,
      "cohorts": [
        {"id":"A", "units":100, "elapsed_age":1, "warranty_ages":2,
         "ages":[{"age":1,"claims_per_unit":0.08,"repair_cost":100},
                 {"age":2,"claims_per_unit":0.03,"repair_cost":120}]},
        {"id":"B", "units":50, "elapsed_age":0, "warranty_ages":1,
         "ages":[{"age":1,"claims_per_unit":0.04,"repair_cost":90}]}
      ]
    }""")


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"参数与核对口径均为{POLICY}。金额单位为元。",
             "", "## 批次明细", "", "|批次|销量|已过期数|质保期数|未来各期预计负债（期龄 → 元）|期末|",
             "|---|---:|---:|---:|---|---:|"]
    for row in r["cohorts"]:
        future = "、".join(f"{a['age']} → {a['provision']}" for a in row["future"])
        lines.append(f"|`{row['id']}`|{row['units']}|{row['elapsed_age']}|{row['warranty_ages']}|"
                     f"{future or '已到期'}|{row['closing_provision']}|")
    lines += ["", "## 预计负债滚算", "",
              f"- 期初 {r['opening_provision']}，本期已赔 {r['paid_claims']}。",
              f"- 测算期末 {r['closing_provision']}，账面期末 {r['reported_closing'] or '未提供'}。",
              f"- 本期净费用 {r['current_expense']}，计提 {r['accrual']}，转回 {r['release']}。",
              "", "各项独立舍入，明细之和可能有尾差。", "", "## 复核提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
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
    parser.add_argument("--strict-exit", action="store_true", help="账面冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
