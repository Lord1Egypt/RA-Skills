#!/usr/bin/env python3
"""并购商誉与廉价购买差额复核。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "并购商誉与廉价购买差额复核"
POLICY = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "仅作辅助复核，不构成最终审计意见或入账依据。"
ZERO = Decimal("0")
CENT = Decimal("0.01")
COMPONENTS = ("consideration", "minority_interest", "prior_stake")
LABELS = {
    "assets_total": "可辨认资产合计",
    "liabilities_total": "承担负债合计",
    "net_assets": "可辨认净资产",
    "consideration": "转移对价",
    "minority_interest": "少数股东权益公允价值",
    "prior_stake": "原持有股权公允价值",
    "combined_value": "对价与两项权益合计",
    "residual": "合计减可辨认净资产",
    "goodwill": "商誉",
    "bargain_difference": "待复核廉价购买差额",
}


def parse_number(token):
    if "e" in token.lower() or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法及非有限数")
    return Decimal(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(text):
    return json.loads(text, parse_float=parse_number, parse_int=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def fields(obj, keys, path):
    if not isinstance(obj, dict) or obj.keys() != set(keys):
        raise ValueError(f"{path} 必须为对象且字段恰为 {', '.join(keys)}")


def amount(value, path):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{path} 金额类型无效")
    if isinstance(value, str) and not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]{1,2})?", value):
        raise ValueError(f"{path} 金额格式无效")
    n = Decimal(value)
    if (not n.is_finite() or n < ZERO or n.adjusted() >= 40
            or n.as_tuple().exponent < -2):
        raise ValueError(f"{path} 金额须非负，整数最多 40 位，小数最多 2 位")
    return ZERO if not n else n.quantize(CENT, rounding=ROUND_HALF_UP)


def mark(row, day, path, seen=None):
    keys = ("amount", "valuation_date") if seen is None else ("id", "amount", "valuation_date")
    fields(row, keys, path)
    if row["valuation_date"] != day:
        raise ValueError(f"{path} 估值日不一致")
    if seen is not None:
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff.-]{1,64}", key):
            raise ValueError(f"{path} 编号无效")
        if key in seen:
            raise ValueError(f"{path} 编号重复")
        seen.add(key)
    return amount(row["amount"], path)


def calculate(data):
    fields(data, ("valuation_date", *COMPONENTS, "assets", "liabilities"), "根节点")
    day = data["valuation_date"]
    if not isinstance(day, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
        raise ValueError("估值日须为 YYYY-MM-DD")
    date.fromisoformat(day)
    with localcontext() as ctx:
        # 40 位整数加两位小数，另留足列表求和与差额运算的进位空间。
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        values = {key: mark(data[key], day, key) for key in COMPONENTS}
        combined = sum(values.values(), ZERO)
        seen = set()
        for group in ("assets", "liabilities"):
            items = data[group]
            if not isinstance(items, list) or (group == "assets" and not items):
                raise ValueError(f"{group} 须为数组，资产不可为空")
            values[group + "_total"] = sum(
                (mark(row, day, f"{group}[{i}]", seen) for i, row in enumerate(items)), ZERO)
        net = values["assets_total"] - values["liabilities_total"]
        residual = combined - net
        values.update(net_assets=net, combined_value=combined, residual=residual,
                      goodwill=max(ZERO, residual), bargain_difference=max(ZERO, -residual))
        alerts = []
        if residual < ZERO:
            alerts.append(dict(level="CRITICAL", code="BARGAIN_REVIEW",
                               message="差额为负，请复核资产负债的完整性、对价及各项公允价值。"))
        return dict(valuation_date=day, policy=POLICY, disclaimer=DISCLAIMER,
                    amounts={k: format(values[k], ".2f") if values[k] else "0" for k in LABELS},
                    alerts=alerts)


def build_demo_data():
    day = "2026-03-31"

    def item(value, **extra):
        return dict(amount=value, valuation_date=day, **extra)

    return dict(valuation_date=day, consideration=item(720000), minority_interest=item(90000),
                prior_stake=item(50000), assets=[item(760000, id="设备"), item(340000, id="存货")],
                liabilities=[item(200000, id="应付款")])


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"估值日 {report['valuation_date']}　金额单位为元。",
             "", "## 差额计算", "", "|项目|金额|", "|---|---:|"]
    lines.extend(f"|{label}|{report['amounts'][key]}|" for key, label in LABELS.items())
    lines.extend(["", "## 复核提示", "", f"预警规则为{report['policy']}。", ""])
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']}　{alert['message']}")
    if not report["alerts"]:
        lines.append("未触发廉价购买复核。")
    return "\n".join([*lines, "", report["disclaimer"]])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="读取 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="触发严重预警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
