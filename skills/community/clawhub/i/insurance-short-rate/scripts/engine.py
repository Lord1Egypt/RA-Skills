#!/usr/bin/env python3
"""保单短期退保费率结算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "保单短期退保费率结算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审核或结算依据，请核对保单条款与实收记录。"
ZERO = D("0")
CENT = D("0.01")


def decimal_token(token):
    if not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,30})?", token):
        raise ValueError("仅接受普通十进制数，整数最多40位，小数最多30位")
    return D(token)


def number(row, key, *, days=False):
    value = row[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为数值")
    if isinstance(value, D):
        if not value.is_finite() or value.adjusted() >= 40 or not -30 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 数值无效")
        n = value
    else:
        n = decimal_token(str(value))
    if n < ZERO or (days and n != n.to_integral_value(rounding=ROUND_HALF_UP)):
        raise ValueError(f"{key} 须非负，天数须为整数")
    return n if n else ZERO


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象字段须恰为 {keys}")


def rows(obj, key):
    items = obj[key]
    if not isinstance(items, list) or not items:
        raise ValueError(f"{key} 须为非空数组")
    return items


def plain(n):
    return format(n.normalize(), "f")


def money(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def settle(row, seen):
    fields(row, "id written_premium elapsed_days bands minimum_earned paid_amount")
    ident = row["id"]
    if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]{1,64}", ident):
        raise ValueError("id 须为1至64位汉字、英文字母、数字、下划线或短横线")
    if ident in seen:
        raise ValueError("保单 id 重复")
    seen.add(ident)
    premium = number(row, "written_premium")
    days = number(row, "elapsed_days", days=True)
    minimum = number(row, "minimum_earned")
    paid = number(row, "paid_amount")
    alerts = []
    result = dict(id=ident, elapsed_days=plain(days), alerts=alerts, settlement=None)
    previous = match = None
    for index, band in enumerate(rows(row, "bands"), 1):
        fields(band, "upper_days earned_fraction")
        upper = number(band, "upper_days", days=True)
        rate = number(band, "earned_fraction")
        if rate > D("1"):
            raise ValueError("earned_fraction 不能超过1")
        if previous and (upper <= previous[0] or rate < previous[1]):
            alerts.append(dict(level="CRITICAL", code="NONMONOTONE_BANDS",
                               message=f"第{index}档上限未严格递增或比例下降"))
        previous = (upper, rate)
        if match is None and days <= upper:
            match = previous
    if match is None:
        alerts.append(dict(level="CRITICAL", code="UNCOVERED_DAYS", message="已过天数超出全部档位"))
    if alerts:
        return result

    upper, rate = match
    if minimum > premium:
        alerts.append(dict(level="WARNING", code="MINIMUM_CAPPED", message="最低已赚保费超过签单保费，已封顶"))
    earned = min(premium, max(minimum, premium * rate))
    balance = paid - earned
    result["settlement"] = dict(upper_days=plain(upper), earned_fraction=plain(rate),
                                earned=money(earned), refund=money(max(ZERO, balance)),
                                receivable=money(max(ZERO, -balance)))
    return result


def calculate(data):
    fields(data, "policies")
    seen = set()
    with localcontext() as ctx:
        # 40 integer places plus up to 60 fractional places after multiplication.
        ctx.prec = 110
        ctx.rounding = ROUND_HALF_UP
        results = [settle(row, seen) for row in rows(data, "policies")]
    return dict(skill_id="461_insurance_short_rate", policy=POLICY, disclaimer=NOTICE, results=results)


def build_demo_data():
    bands = [dict(upper_days=30, earned_fraction="0.15"),
             dict(upper_days=60, earned_fraction="0.25")]
    base = dict(written_premium=1200, minimum_earned=200, paid_amount=900,
                elapsed_days=30, bands=bands)
    return dict(policies=[dict(base, id="示例甲"),
                          dict(base, id="示例乙", elapsed_days=31, paid_amount=100),
                          dict(base, id="示例丙", minimum_earned=1300),
                          dict(base, id="示例丁", elapsed_days=61)])


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"档位、比例与最低已赚保费均为{report['policy']}。",
             report["disclaimer"], "", "## 结算明细（元）", "",
             "|保单|已过天数|含当日上限|已赚比例|已赚保费|应退|应收|",
             "|---|---:|---:|---:|---:|---:|---:|"]
    alerts = []
    for item in report["results"]:
        label = "`" + item["id"] + "`"
        s = item["settlement"]
        cells = [s[k] for k in ("upper_days", "earned_fraction", "earned", "refund", "receivable")] if s else ["暂停"] * 5
        lines.append("|" + "|".join([label, item["elapsed_days"], *cells]) + "|")
        alerts.extend(f"- {label} **{a['level']}** {a['code']}　{a['message']}" for a in item["alerts"])
    return "\n".join(lines + ["", "## 风险提示", ""] + (alerts or ["无预警。"]))


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_token,
            parse_int=decimal_token, parse_constant=decimal_token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for r in report["results"] for a in r["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
