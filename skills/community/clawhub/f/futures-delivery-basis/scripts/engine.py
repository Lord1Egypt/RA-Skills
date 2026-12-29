#!/usr/bin/env python3
"""国债期货最廉交割券筛选。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "国债期货最廉交割券筛选"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助筛选，须人工复核，不构成最终审计结论或交易建议。"
ZERO = Decimal("0")
UNIT = Decimal("0.0001")


def parse_token(token):
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", token):
        raise ValueError("仅支持普通十进制数，整数部分最多30位，小数部分最多18位")
    value = Decimal(token)
    return ZERO if value.is_zero() else value


def unique_object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def load_data(raw):
    return json.loads(raw, parse_int=parse_token, parse_float=parse_token,
                      parse_constant=parse_token, object_pairs_hook=unique_object)


def fields(obj, required):
    if not isinstance(obj, dict) or set(obj) != set(required.split()):
        raise ValueError(f"对象字段须完整且仅包含 {required}")


def number(obj, key):
    raw = obj[key]
    if isinstance(raw, bool) or not isinstance(raw, (str, int, Decimal)):
        raise ValueError(f"{key} 必须是十进制数")
    if isinstance(raw, Decimal):
        if not raw.is_finite() or raw.adjusted() >= 30 or raw.as_tuple().exponent < -18:
            raise ValueError(f"{key} 数值超出格式范围")
        return ZERO if raw.is_zero() else raw
    return parse_token(str(raw))


def quote_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("报价日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def display(value):
    rounded = value.quantize(UNIT, rounding=ROUND_HALF_UP)
    return format(rounded, "f") if rounded else "0.0000"


def calculate(data):
    fields(data, "futures_date futures_quote bonds")
    benchmark = quote_date(data["futures_date"])
    quote = number(data, "futures_quote")
    if quote <= ZERO:
        raise ValueError("期货报价必须为正")
    if not isinstance(data["bonds"], list) or not data["bonds"]:
        raise ValueError("bonds 必须为非空数组")

    seen = set()
    alerts = []
    candidates = []
    # 两个最多48位的输入相乘，另留进位空间，排序前保持精确。
    with localcontext() as ctx:
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        for bond in data["bonds"]:
            fields(bond, "id quote_date clean_price conversion_factor carry_cost coupon_income")
            ident = bond["id"]
            if not isinstance(ident, str) or not re.fullmatch(
                    r"[A-Za-z0-9一-鿿][A-Za-z0-9一-鿿._-]{0,63}", ident):
                raise ValueError("券 ID 格式无效")
            if ident in seen:
                raise ValueError("券 ID 重复")
            seen.add(ident)
            day = quote_date(bond["quote_date"])
            clean = number(bond, "clean_price")
            factor = number(bond, "conversion_factor")
            carry = number(bond, "carry_cost")
            income = number(bond, "coupon_income")
            if clean <= ZERO or min(carry, income) < ZERO:
                raise ValueError("净价须为正，融资成本和票息收入须非负")

            if factor <= ZERO:
                alerts.append(dict(level="CRITICAL", id=ident, code="NONPOSITIVE_FACTOR",
                                   message="转换因子非正，已排除"))
            if day != benchmark:
                alerts.append(dict(level="CRITICAL", id=ident, code="MIXED_DATES",
                                   message=f"现券报价日 {day} 与期货报价日不一致，已排除"))
            if factor <= ZERO or day != benchmark:
                continue

            converted = quote * factor
            basis = clean - converted
            financing = carry - income
            net = basis + financing
            candidates.append((net, dict(id=ident, converted_quote=display(converted),
                                         gross_basis=display(basis), net_financing=display(financing),
                                         net_basis=display(net))))

    ranking = []
    previous = None
    for position, (net, row) in enumerate(sorted(candidates, key=lambda item: item[0]), 1):
        if net != previous:
            rank = position
            previous = net
        ranking.append(dict(rank=rank, **row))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, futures_date=str(benchmark),
                futures_quote=format(quote, "f"), ranking=ranking,
                cheapest_ids=[row["id"] for row in ranking if row["rank"] == 1],
                alerts=alerts)


def render_markdown(report):
    lines = [f"# {report['title']}", "", report["disclaimer"], "",
             f"参数状态为 {report['policy']}。期货报价日 {report['futures_date']}，"
             f"期货报价 {report['futures_quote']}。", "", "## 异常与排除", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {alert['code']} 代码 "
                     f"`{alert['id']}` {alert['message']}")
    if not report["alerts"]:
        lines.append("无异常。")
    lines += ["", "## 每百元面值净基差排名", "",
              "最廉候选为 " + "、".join(report["cheapest_ids"]) if report["ranking"]
              else "无可排名候选。", "", "按未舍入净基差升序排列。", "",
              "|名次|券 ID|折算期价|毛基差|净融资成本|净基差|", "|---:|---|---:|---:|---:|---:|"]
    for row in report["ranking"]:
        lines.append("|{rank}|`{id}`|{converted_quote}|{gross_basis}|{net_financing}|{net_basis}|"
                     .format(**row))
    return "\n".join(lines)


def build_demo_data():
    def bond(ident, clean, factor, day="2026-06-10"):
        return dict(id=ident, quote_date=day, clean_price=clean, conversion_factor=factor,
                    carry_cost="0.20", coupon_income="0.35")

    return dict(futures_date="2026-06-10", futures_quote="100.50",
                bonds=[bond("A", "99.595", "0.99"), bond("B", "100.60", "1"),
                       bond("C", "101.80", "1.01"), bond("D", "98", "0"),
                       bond("E", "99", "0.98", "2026-06-09")])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="存在严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_data(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(render_markdown(report) if args.format == "md" else
          json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
