#!/usr/bin/env python3
"""医疗双重保障次级赔付核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "医疗双重保障次级赔付核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "仅供辅助核算，不作为最终审核、理赔决定或收费依据。"
ZERO = Decimal("0.00")
CENT = Decimal("0.01")
INPUTS = ("billed_charges", "primary_payment", "standalone_benefit", "combined_ceiling")
COLUMNS = INPUTS + ("unpaid_charges", "remaining_ceiling", "secondary_payment",
                    "patient_balance", "excess_primary")


def amount(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{field} 必须为十进制金额")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", value):
        raise ValueError(f"{field} 金额格式无效")
    number = Decimal(value)
    if not number.is_finite() or number < ZERO:
        raise ValueError(f"{field} 须为非负有限金额")
    return number if number else ZERO


def cents(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP) or ZERO


def settle(row, seen):
    if not isinstance(row, dict) or row.keys() != {"claim_id", *INPUTS}:
        raise ValueError("理赔记录字段缺失或多余")
    key = row["claim_id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
        raise ValueError("claim_id 格式无效")
    if key in seen:
        raise ValueError("claim_id 重复")
    seen.add(key)

    raw = [amount(row[field], field) for field in INPUTS]
    if raw[1] > raw[0]:
        raise ValueError("主赔不得超过账单金额")

    with localcontext() as ctx:
        # 精度须容纳分位，指数上限还须容纳舍入进位。
        largest = max(v.adjusted() for v in raw)
        ctx.prec = max(34, largest + 5)
        ctx.Emax = max(ctx.Emax, largest + 1)
        ctx.rounding = ROUND_HALF_UP
        billed, primary, benefit, ceiling = map(cents, raw)
        unpaid = billed - primary
        remaining = max(ZERO, ceiling - primary)
        secondary = min(unpaid, benefit, remaining)
        balance = unpaid - secondary
        excess = max(ZERO, primary - ceiling)
        values = (billed, primary, benefit, ceiling, unpaid, remaining, secondary,
                  balance, excess)
        return {"claim_id": key, **dict(zip(COLUMNS, values))}


def calculate(data):
    if not isinstance(data, dict) or data.keys() != {"claims"}:
        raise ValueError("根对象须仅包含 claims")
    if not isinstance(data["claims"], list) or not data["claims"]:
        raise ValueError("claims 须为非空数组")
    claims, alerts, seen = [], [], set()
    for index, row in enumerate(data["claims"]):
        try:
            result = settle(row, seen)
        except ValueError as exc:
            raise ValueError(f"claims[{index}] {exc}") from exc
        claims.append(result)
        if result["excess_primary"] > ZERO:
            alerts.append(dict(claim_id=result["claim_id"], level="CRITICAL",
                               code="PRIMARY_ABOVE_CEILING", message="主赔超过合并限额，请复核。"))
    return dict(title=TITLE, policy=POLICY, disclaimer=DISCLAIMER, claims=claims, alerts=alerts)


def build_demo_data():
    return {"claims": [
        dict(claim_id="A", billed_charges=1200, primary_payment=750,
             standalone_benefit=350, combined_ceiling=1000),
        dict(claim_id="B", billed_charges=800, primary_payment=650,
             standalone_benefit=180, combined_ceiling=600),
    ]}


def render_markdown(report):
    lines = [f"# {report['title']}", "", report["disclaimer"], "",
             f"独立待遇与合并限额均为{report['policy']}。金额单位为元。", "",
             "## 逐笔核算", "",
             "|编号|账单|主赔|次级独立待遇|合并限额|主赔后未付|剩余限额|次赔|患者余额|主赔超限额|",
             "|---|" + "---:|" * len(COLUMNS)]
    for row in report["claims"]:
        lines.append(f"|`{row['claim_id']}`|" + "|".join(str(row[k]) for k in COLUMNS) + "|")
    lines += ["", "## 复核提示", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']} "
                     f"`{alert['claim_id']}` {alert['message']}")
    if not report["alerts"]:
        lines.append("无超限记录。")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_number(token):
    if "e" in token.lower() or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法及非有限数")
    return Decimal(token)


def load_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=parse_number,
                      parse_float=parse_number, parse_constant=parse_number,
                      object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="主赔超限返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_input(args.input))
    except (ValueError, DecimalException, OSError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=str, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
