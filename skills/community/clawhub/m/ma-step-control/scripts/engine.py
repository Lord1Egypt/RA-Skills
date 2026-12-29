#!/usr/bin/env python3
"""分步收购原持股重估核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "分步收购原持股重估核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成控制权认定或最终审计意见。"
MONEY = ("prior_carrying_value", "control_date_fair_value", "recyclable_reserve")
RATIOS = ("prior_stake", "post_stake", "control_cutoff")
ZERO = Decimal("0")
ONE = Decimal("1")
CENT = Decimal("0.01")


def parse_number(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,40}(?:\.[0-9]{1,30})?", token):
        raise ValueError("仅接受普通十进制数，整数最多40位，小数最多30位")
    value = Decimal(token)
    return value if value else ZERO


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, Decimal):
        if not value.is_finite() or not -30 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 精度或格式无效")
        return parse_number(format(value, "f"))
    return parse_number(str(value))


def plain(value):
    return format(value.normalize(), "f") if value else "0"


def cents(value):
    rounded = value.quantize(CENT, rounding=ROUND_HALF_UP)
    return rounded if rounded else ZERO.quantize(CENT)


def reconcile(values):
    # 先计算原持股的差额，再将两项独立的入账金额分别舍入到分。
    gain = cents(values["control_date_fair_value"] - values["prior_carrying_value"])
    transfer = cents(values["recyclable_reserve"])
    earnings = gain + transfer
    reserve_change = cents(-transfer)
    equity = earnings + reserve_change
    return dict(remeasurement_gain=str(gain), reserve_to_earnings=str(transfer),
                earnings_change=str(earnings), reserve_change=str(reserve_change),
                equity_change=str(equity), reconciliation_difference=str(equity - gain))


def evaluate(row, seen):
    if not isinstance(row, dict) or row.keys() != {"id", *MONEY, *RATIOS}:
        raise ValueError("记录字段缺失或多余")
    key = row["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
        raise ValueError("id 仅限1至64位英文字母、数字、下划线或短横线")
    if key in seen:
        raise ValueError("id 重复")
    seen.add(key)
    values = {k: number(row[k], k) for k in MONEY + RATIOS}
    if any(values[k] < ZERO for k in MONEY[:2]):
        raise ValueError("账面价值及公允价值不得为负")
    before, after, cutoff = (values[k] for k in RATIOS)
    alerts = []

    def block(code, message):
        alerts.append(dict(level="CRITICAL", code=code, message=message))

    if not (ZERO <= before <= ONE and ZERO <= after <= ONE and ZERO < cutoff <= ONE):
        block("INVALID_FRACTION", "持股须在[0,1]内，控制门槛须在(0,1]内。")
    elif not before:
        block("NO_PRIOR_STAKE", "无原持股，不适用分步重估。")
    elif after <= before:
        block("NO_INCREASE", "持股未增加。")
    elif before >= cutoff or after < cutoff:
        block("NO_CONTROL_EVENT", "未从门槛以下增持至门槛或以上。")
    return dict(id=key, inputs={k: plain(v) for k, v in values.items()},
                alerts=alerts, result=None if alerts else reconcile(values))


def calculate(data):
    if not isinstance(data, dict) or data.keys() != {"cases"}:
        raise ValueError("顶层仅允许 cases 字段")
    cases = data["cases"]
    if not isinstance(cases, list) or not cases:
        raise ValueError("cases 必须为非空数组")
    seen = set()
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    cases=[evaluate(row, seen) for row in cases])


def build_demo_data():
    base = dict(prior_carrying_value="820000", control_date_fair_value="905000",
                recyclable_reserve="-12500", prior_stake="0.3", control_cutoff="0.51")
    return dict(cases=[dict(base, id="A", post_stake="0.6"),
                       dict(base, id="B", post_stake="0.49")])


def render_markdown(report):
    lines = [f"# {report['title']}", "", f"控制门槛为{report['policy']}。金额单位为元。",
             report["disclaimer"]]
    for row in report["cases"]:
        v, r = row["inputs"], row["result"]
        lines.extend(["", f"## 记录 `{row['id']}`", "",
                      f"持股比例 {v['prior_stake']} → {v['post_stake']}，控制门槛 {v['control_cutoff']}。",
                      f"原账面价值 {v['prior_carrying_value']}，控制日公允价值 "
                      f"{v['control_date_fair_value']}，可转储备 {v['recyclable_reserve']}。", ""])
        if r is None:
            for a in row["alerts"]:
                lines.append(f"- **{a['level']}** {a['code']}　{a['message']}暂停核算。")
            continue
        lines.extend(["| 项目 | 金额（元） |", "|---|---:|",
                      f"| 原持股重估损益 | {r['remeasurement_gain']} |",
                      f"| 储备转入损益 | {r['reserve_to_earnings']} |",
                      f"| 损益合计变动 | {r['earnings_change']} |",
                      f"| 储备变动 | {r['reserve_change']} |",
                      f"| 权益净变动 | {r['equity_change']} |",
                      f"| 权益勾稽差额 | {r['reconciliation_difference']} |"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=parse_number,
                      parse_int=parse_number, parse_constant=parse_number,
                      object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="出现严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_input(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(row["alerts"] for row in report["cases"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
