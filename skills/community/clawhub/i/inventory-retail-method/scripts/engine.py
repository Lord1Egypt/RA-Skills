#!/usr/bin/env python3
"""零售存货成本率还原。"""

import argparse
import json
import re
import sys
from decimal import Context, Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "零售存货成本率还原"
POLICY = "未经确认的政策阈值均为拟议 / PENDING_POLICY_PARAM，本工具未设业务阈值。"
NOTICE = "仅供辅助测算，不构成最终审计结论。"
AMOUNTS = ("opening_cost", "opening_retail", "purchased_cost", "purchased_retail",
           "net_markups", "markdowns", "sales")
ZERO = Decimal("0")
CENT = Decimal("0.01")
RATE = Decimal("0.000001")


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,6})?", token):
        raise ValueError("金额须为普通十进制数，整数最多 30 位，小数最多 6 位")
    return Decimal(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def loads(source):
    return json.loads(source, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


def amount(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, Decimal):
        if not value.is_finite() or not -6 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 30:
            raise ValueError(f"{key} 金额格式或位数无效")
        number = value
    else:
        number = decimal_token(str(value))
    if key != "net_markups" and number < ZERO:
        raise ValueError(f"{key} 不得为负")
    return number or ZERO


def display(value, unit):
    rounded = value.quantize(unit, rounding=ROUND_HALF_UP)
    return format(rounded, "f") if rounded else "0"


def exact(value):
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def estimate(row):
    oc, orp, pc, pr, markup, markdown, sales = (amount(row[k], k) for k in AMOUNTS)
    cost = oc + pc
    base = orp + pr + markup
    remaining = base - markdown - sales
    alerts = []
    ratio = ending = None
    if base <= ZERO:
        alerts.append(dict(level="CRITICAL", code="NONPOSITIVE_DENOMINATOR",
                           message="降价前零售额非正，无法计算成本率。"))
    else:
        ratio = display(cost / base, RATE)
    if remaining < ZERO:
        alerts.append(dict(level="CRITICAL", code="NEGATIVE_REMAINDER",
                           message="期末零售余额为负，请复核降价和销售额。"))
    if not alerts:
        # 先乘后除，避免循环小数在半分边界造成二次舍入。
        ending = display(cost * remaining / base, CENT)
    return dict(id=row["id"], available_cost=exact(cost), retail_denominator=exact(base),
                cost_ratio=ratio, remaining_retail=exact(remaining), ending_cost=ending,
                alerts=alerts)


def calculate(data):
    if not isinstance(data, dict) or data.keys() != {"items"} or not isinstance(
            data["items"], list) or not data["items"]:
        raise ValueError("根对象仅允许非空数组 items")
    seen = set()
    results = []
    # 每项金额最多 36 位有效数字，乘积最多 74 位，除法预留舍入保护位。
    with localcontext(Context(prec=120, rounding=ROUND_HALF_UP)):
        for index, row in enumerate(data["items"], 1):
            if not isinstance(row, dict) or row.keys() != {"id", *AMOUNTS}:
                raise ValueError(f"第 {index} 项字段缺失或多余")
            key = row["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
                raise ValueError(f"第 {index} 项 id 无效")
            if key in seen:
                raise ValueError(f"第 {index} 项 id 重复")
            seen.add(key)
            results.append(estimate(row))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, items=results)


def demo():
    normal = dict(id="A", opening_cost=600, opening_retail=1000, purchased_cost=900,
                  purchased_retail=1400, net_markups=100, markdowns=200, sales=1500)
    return {"items": [normal, dict(normal, id="B", sales=2400),
                      dict(normal, id="C", net_markups=-2400, markdowns=0, sales=0)]}


def markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", POLICY, "", "## 分批测算", "",
             "金额单位与输入一致，成本率为小数。— 表示无法测算。", "",
             "|批次|可供销售成本|降价前零售额|成本率|期末零售余额|期末成本|",
             "|---|---:|---:|---:|---:|---:|"]
    risks = []
    for item in report["items"]:
        fields = ("available_cost", "retail_denominator", "cost_ratio", "remaining_retail", "ending_cost")
        lines.append(f"|`{item['id']}`|" + "|".join(item[k] or "—" for k in fields) + "|")
        for alert in item["alerts"]:
            risks.append(f"- `{item['id']}` **{alert['level']}** `{alert['code']}` {alert['message']}")
    return "\n".join(lines + ["", "## 风险提示", ""] + (risks or ["无预警。"]))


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
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and any(item["alerts"] for item in report["items"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
