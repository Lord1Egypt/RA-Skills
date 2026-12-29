#!/usr/bin/env python3
"""混合业务进项分摊清算，单年度辅助测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "混合业务进项分摊清算"
ZERO = D("0")
CENT = D("0.01")
TAX_KEYS = ("shared_input_tax", "direct_eligible_tax", "provisional_claims")
CLASSES = ("eligible", "exempt", "out_of_scope")
LABELS = {
    "eligible_turnover": "可抵扣业务营业额",
    "exempt_turnover": "免税业务营业额",
    "pooled_turnover": "年度营业额合计",
    "shared_input_tax": "共用进项税额",
    "direct_eligible_tax": "直接可抵扣进项税额",
    "provisional_claims": "暂抵额",
    "eligible_share": "年度可抵扣业务占比（小数）",
    "allocated_tax": "分摊可抵扣额",
    "eligible_tax": "测算可抵扣总额",
    "adjustment": "差额（测算额减暂抵额）",
}


def raw_number(token):
    if "e" in token.lower() or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止指数或非有限数值")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=raw_number,
                      parse_float=raw_number, parse_constant=raw_number,
                      object_pairs_hook=unique_object)


def amount(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制金额")
    token = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:[.][0-9]{1,2})?", token):
        raise ValueError(f"{key} 整数最多 30 位，小数最多 2 位，禁止前导零")
    number = D(token)
    if number < ZERO:
        raise ValueError(f"{key} 不得为负数")
    return number or ZERO


def money(value):
    return format(value.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"rows"}:
        raise ValueError("顶层必须且只能包含 rows")
    rows = data["rows"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10000:
        raise ValueError("rows 必须是含 1 至 10000 行的数组")
    # 汇总金额最多 34 位整数，两个汇总值相乘后仍留足除法保护位。
    with localcontext() as ctx:
        ctx.prec = 120
        ctx.rounding = ROUND_HALF_UP
        return reconcile(rows)


def reconcile(rows):
    seen = set()
    excluded = []
    alerts = []
    turnover = dict.fromkeys(("eligible", "exempt"), ZERO)
    taxes = dict.fromkeys(TAX_KEYS, ZERO)
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != {"id", "classes", "turnover", *TAX_KEYS}:
            raise ValueError(f"第 {index} 行字段缺失或多余")
        name = row["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name):
            raise ValueError(f"第 {index} 行 id 无效")
        if name in seen:
            raise ValueError(f"第 {index} 行 id 重复")
        seen.add(name)
        classes = row["classes"]
        if (not isinstance(classes, list) or not classes
                or any(c not in CLASSES for c in classes) or len(set(classes)) != len(classes)):
            raise ValueError(f"第 {index} 行 classes 无效或重复")
        values = {k: amount(row[k], f"第 {index} 行 {k}") for k in ("turnover", *TAX_KEYS)}
        if len(classes) > 1:
            alerts.append(dict(level="CRITICAL", code="OVERLAPPING_CLASSES",
                               message=f"行 {name} 同时属于多个类别，请核对后重新清算。"))
        elif classes[0] == "out_of_scope":
            excluded.append(name)
        else:
            turnover[classes[0]] += values["turnover"]
            for key in TAX_KEYS:
                taxes[key] += values[key]

    report = dict(title=TITLE, policy="拟议 / PENDING_POLICY_PARAM",
                  disclaimer="仅供辅助测算，不构成最终审计结论或申报依据。",
                  excluded_ids=excluded, alerts=alerts, **dict.fromkeys(LABELS))
    if alerts:
        return report
    eligible = turnover["eligible"]
    total = eligible + turnover["exempt"]
    report.update(eligible_turnover=money(eligible), exempt_turnover=money(turnover["exempt"]),
                  pooled_turnover=money(total), **{k: money(v) for k, v in taxes.items()})
    if not total:
        alerts.append(dict(level="CRITICAL", code="ZERO_TURNOVER",
                           message="范围内年度营业额为零，无法确定分摊比例。"))
        return report

    # 展示比例不回代。按分确定分摊额，保证总额和差额逐项勾稽。
    share = (eligible / total).quantize(D("0.000001"), rounding=ROUND_HALF_UP)
    allocated = (taxes["shared_input_tax"] * eligible / total).quantize(CENT, rounding=ROUND_HALF_UP)
    allowed = taxes["direct_eligible_tax"] + allocated
    delta = allowed - taxes["provisional_claims"]
    report.update(eligible_share=format(share, "f"), allocated_tax=money(allocated),
                  eligible_tax=money(allowed), adjustment=money(delta))
    if delta < ZERO:
        alerts.append(dict(level="CRITICAL", code="OVER_CLAIM", message="暂抵额超过测算额，请复核。"))
    elif delta > ZERO:
        alerts.append(dict(level="WARNING", code="UNDER_CLAIM", message="暂抵额低于测算额，请核对差额。"))
    return report


def demo():
    return {"rows": [
        dict(id="A", classes=["eligible"], turnover=750000, shared_input_tax=9000,
             direct_eligible_tax=2400, provisional_claims=9500),
        dict(id="B", classes=["exempt"], turnover=250000, shared_input_tax=1000,
             direct_eligible_tax=0, provisional_claims=600),
        dict(id="C", classes=["out_of_scope"], turnover=50000, shared_input_tax=500,
             direct_eligible_tax=200, provisional_claims=300),
    ]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "", f"差额预警规则为{report['policy']}。",
             "", "排除行 " + ("、".join(report["excluded_ids"]) or "无"),
             "", "## 年度清算", "", "|项目|数值（金额单位为元）|", "|---|---:|"]
    for key, label in LABELS.items():
        value = report[key] if report[key] is not None else "暂停计算"
        lines.append(f"|{label}|{value}|")
    lines.extend(["", "## 复核提示", ""])
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']}　{alert['message']}")
    if not report["alerts"]:
        lines.append("暂抵额与测算额一致。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏样例")
    source.add_argument("--input", type=Path, help="单年度 UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(demo() if args.demo else load_data(args.input))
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
