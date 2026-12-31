#!/usr/bin/env python3
"""单批大宗商品暂定价尾款清算。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "大宗商品暂定价尾款清算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助核算，不构成最终审计结论或付款指令。"
ZERO = D("0")
CENT = D("0.01")


def raw_number(token):
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,36}(?:\.[0-9]{1,18})?", token):
        raise ValueError("仅接受普通十进制数，整数最多36位，小数最多18位")
    return D(token)


def number(value, field, *, signed=False, positive=False, cash=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须是十进制数")
    if isinstance(value, D):
        if not value.is_finite() or value.as_tuple().exponent > 0 or value.as_tuple().exponent < -18:
            raise ValueError(f"{field} 十进制数无效")
        value = format(value, "f")
    n = raw_number(str(value))
    if cash and n.as_tuple().exponent < -2:
        raise ValueError(f"{field} 最多两位小数")
    if positive and n <= ZERO:
        raise ValueError(f"{field} 必须大于零")
    if not signed and n < ZERO:
        raise ValueError(f"{field} 不能为负")
    return n or ZERO


def plain(n):
    s = format(n or ZERO, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded.copy_abs() if not rounded else rounded, "f")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象字段须恰为 {names}")


def parse_fix(row, premium):
    fields(row, "id date quantity price")
    key = row["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]+", key):
        raise ValueError("点价 id 仅可用中英文、数字、下划线和短横线")
    day = row["date"]
    if not isinstance(day, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
        raise ValueError("点价日期须为 YYYY-MM-DD")
    date.fromisoformat(day)
    qty = number(row["quantity"], "quantity", positive=True)
    price = number(row["price"], "price")
    if price + premium < ZERO:
        raise ValueError("含升贴水单价不能为负")
    return key, day, qty, price


def calculate(data):
    with localcontext() as ctx:
        # 两个最多54位有效数字的操作数相乘，再为加法和列表累加留位。
        ctx.prec = 140
        ctx.rounding = ROUND_HALF_UP
        return settle(data)


def settle(data):
    fields(data, "shipment_units provisional_price premium provisional_invoice prior_adjustments fixes")
    units = number(data["shipment_units"], "shipment_units", positive=True)
    provisional = number(data["provisional_price"], "provisional_price")
    premium = number(data["premium"], "premium", signed=True)
    invoice = number(data["provisional_invoice"], "provisional_invoice", cash=True)
    if not isinstance(data["prior_adjustments"], list) or not isinstance(data["fixes"], list):
        raise ValueError("prior_adjustments 和 fixes 须为数组")
    prior = sum((number(v, "prior_adjustments", signed=True, cash=True)
                 for v in data["prior_adjustments"]), ZERO)
    alerts = []
    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, alerts=alerts,
                  shipment_units=plain(units), provisional_price=plain(provisional),
                  premium=plain(premium), provisional_invoice=money(invoice),
                  prior_total=money(prior), matches=[], settlement=None)
    seen = set()
    last_day = ""
    remaining = units
    fixed = ZERO
    for index, row in enumerate(data["fixes"], 1):
        key, day, qty, price = parse_fix(row, premium)
        if day < last_day:
            raise ValueError("点价日期不能倒序")
        last_day = day
        if key in seen:
            alerts.append(dict(level="CRITICAL", code="DUPLICATE_FIX",
                               message=f"第{index}笔 {key} 点价编号重复"))
        elif qty > remaining:
            alerts.append(dict(level="CRITICAL", code="EXCESS_QUANTITY",
                               message=f"第{index}笔 {key} 数量 {plain(qty)} 超过余量 {plain(remaining)}"))
        else:
            remaining -= qty
            amount = qty * (price + premium)
            fixed += amount
            report["matches"].append(dict(id=key, date=day, quantity=plain(qty),
                                          price=plain(price), amount=plain(amount),
                                          remaining=plain(remaining)))
        seen.add(key)
    if alerts:
        report["matches"] = []
        return report
    if remaining:
        alerts.append(dict(level="WARNING", code="UNPRICED",
                           message=f"尚有 {plain(remaining)} 单位沿用暂定价"))
    retained = remaining * provisional
    gross = fixed + retained
    report["settlement"] = dict(fixed_units=plain(units - remaining), remaining=plain(remaining),
                                fixed_value=plain(fixed), provisional_value=plain(retained),
                                gross=plain(gross), true_up=money(gross - invoice - prior))
    return report


def demo():
    return dict(shipment_units=100, provisional_price=4200, premium=15,
                provisional_invoice=420000, prior_adjustments=[500, -100],
                fixes=[dict(id="F-A", date="2026-04-01", quantity=60, price=4250),
                       dict(id="F-A", date="2026-04-02", quantity=10, price=4240),
                       dict(id="F-B", date="2026-04-03", quantity=41, price=4230)])


def markdown(r):
    lines = [f"# {TITLE}", "", f"{POLICY}。{NOTICE}", "",
             "发运量 {shipment_units}，暂定单价 {provisional_price}，单位升贴水 {premium}。".format(**r),
             "暂定发票 {provisional_invoice}，历史调整合计 {prior_total}。".format(**r),
             "", "## 核对提示", ""]
    lines.extend("- **{level}** {code}　{message}".format(**a) for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    s = r["settlement"]
    if s is None:
        return "\n".join(lines + ["", "整批拒绝清算，请核对点价记录。"])
    if r["matches"]:
        lines += ["", "## 点价明细", "", "|编号|日期|数量|点价|含升贴水金额|剩余量|",
                  "|---|---|---:|---:|---:|---:|"]
        lines.extend("|`{id}`|{date}|{quantity}|{price}|{amount}|{remaining}|".format(**m)
                     for m in r["matches"])
    lines += ["", "## 清算结果", "",
              "已点价 {fixed_units}，计 {fixed_value}。余量 {remaining}，暂估 {provisional_value}。".format(**s),
              "", "合计 {gross}，**尾款 {true_up}**（正补付，负退回，零结平）。".format(**s)]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=raw_number,
            parse_float=raw_number, parse_constant=raw_number, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and report["settlement"] is None else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
