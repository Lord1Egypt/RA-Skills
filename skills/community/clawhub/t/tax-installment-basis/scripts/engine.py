#!/usr/bin/env python3
"""分期销售毛利递延结转。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "分期销售毛利递延结转"
POLICY = "未确认政策参数均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成纳税申报依据或最终审计结论。"
ZERO = Decimal("0")
CENT = Decimal("0.01")
RATIO = Decimal("0.00000001")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,36}(?:\.[0-9]{1,2})?", token):
        raise ValueError("金额须为普通十进制，整数最多36位，小数最多2位")
    return Decimal(token)


def loads(text):
    return json.loads(text, object_pairs_hook=unique_object, parse_int=decimal_token,
                      parse_float=decimal_token, parse_constant=decimal_token)


def amount(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{field} 必须是金额")
    number = decimal_token(str(value))
    if number < ZERO:
        raise ValueError(f"{field} 不可为负")
    return number or ZERO


def money(value):
    return format(value.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def fields(obj, required):
    if not isinstance(obj, dict) or set(obj) != set(required.split()):
        raise ValueError(f"字段必须恰为 {required}")


def validate_receipts(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("receipts 必须是非空数组")
    seen = set()
    last = date.min
    result = []
    for row in rows:
        fields(row, "id date principal interest")
        key, day = row["id"], row["date"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
            raise ValueError("id 仅允许1至64位英文字母、数字、下划线或短横线")
        if key in seen:
            raise ValueError("收款 id 重复")
        seen.add(key)
        if not isinstance(day, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
            raise ValueError("date 应为 YYYY-MM-DD")
        current = date.fromisoformat(day)
        if current < last:
            raise ValueError("收款日期不可倒序")
        last = current
        principal = amount(row["principal"], "principal")
        interest = amount(row["interest"], "interest")
        if not principal and not interest:
            raise ValueError("单笔本金和利息不可同时为零")
        result.append((key, day, principal, interest))
    return result


def calculate(data):
    fields(data, "sale_price adjusted_basis selling_costs receipts")
    price = amount(data["sale_price"], "sale_price")
    basis = amount(data["adjusted_basis"], "adjusted_basis")
    costs = amount(data["selling_costs"], "selling_costs")
    if not price:
        raise ValueError("sale_price 必须大于零")
    receipts = validate_receipts(data["receipts"])
    with localcontext() as ctx:
        # 输入最多38位有效数字，乘积最多76位，保留充分除法保护位。
        ctx.prec = 100
        ctx.rounding = ROUND_HALF_UP
        gross = price - basis - costs
        report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, alerts=[],
                      sale_price=money(price), adjusted_basis=money(basis),
                      selling_costs=money(costs), gross_profit=money(gross),
                      gross_profit_fraction=None, schedule=[], summary=None)
        if gross < ZERO:
            report["alerts"].append(dict(level="CRITICAL", code="LOSS_SALE",
                                         message="调整后基础与销售费用之和超过售价，拒绝结转。"))
            return report

        report["gross_profit_fraction"] = format((gross / price).quantize(RATIO), "f")
        collected = interest_total = recognized = ZERO
        for key, day, principal, interest in receipts:
            if collected + principal > price:
                excess = money(collected + principal - price)
                report["alerts"].append(dict(
                    level="CRITICAL", code="OVERCOLLECTION",
                    message=f"收款 {key} 使本金超收 {excess} 元，拒绝该笔及后续记录。"))
                return report
            collected += principal
            interest_total += interest
            # 先乘后除，避免将展示比例回代。只对累计结转金额按分舍入。
            target = (collected * gross / price).quantize(CENT, rounding=ROUND_HALF_UP)
            report["schedule"].append(dict(
                id=key, date=day, principal=money(principal), interest=money(interest),
                cumulative_principal=money(collected), period_profit=money(target - recognized),
                cumulative_profit=money(target), deferred_profit=money(gross - target)))
            recognized = target
        report["summary"] = dict(
            total_principal=money(collected), total_interest=money(interest_total),
            outstanding_principal=money(price - collected), recognized_profit=money(recognized),
            deferred_profit=money(gross - recognized), paid_off=collected == price)
        return report


def build_demo_data():
    return dict(sale_price=90000, adjusted_basis=57000, selling_costs=3000, receipts=[
        dict(id="A1", date="2025-01-10", principal=25000, interest=900),
        dict(id="A2", date="2025-04-10", principal=25000, interest=650),
        dict(id="A3", date="2025-07-10", principal=40000, interest=400),
        dict(id="A4", date="2025-07-11", principal="0.01", interest=0),
    ])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", POLICY, "", "## 销售参数（元）", "",
             f"售价 {r['sale_price']}，调整后基础 {r['adjusted_basis']}，销售费用 {r['selling_costs']}。",
             f"销售毛利 {r['gross_profit']}，毛利比例 {r['gross_profit_fraction'] or '不适用'}。"]
    if r["alerts"]:
        lines += ["", "## 拒绝结转", ""]
        for a in r["alerts"]:
            lines.append(f"- **{a['level']}** {a['code']}　{a['message']}")
        lines.append("本次无有效汇总，已列明细仅供核对。")
    if r["schedule"]:
        lines += ["", "## 收款与结转（元）", "",
                  "|编号|日期|本金|利息|累计本金|本期毛利|累计毛利|递延余额|",
                  "|---|---|---:|---:|---:|---:|---:|---:|"]
        for row in r["schedule"]:
            lines.append("|" + "|".join(row.values()) + "|")
    s = r["summary"]
    if s:
        state = "已结清" if s["paid_off"] else "未结清"
        lines += ["", f"## 本金{state}", "",
                  f"已收本金 {s['total_principal']} 元，未收本金 {s['outstanding_principal']} 元，"
                  f"利息合计 {s['total_interest']} 元。",
                  f"累计结转 {s['recognized_profit']} 元，递延毛利余额 {s['deferred_profit']} 元。"]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="发生严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
