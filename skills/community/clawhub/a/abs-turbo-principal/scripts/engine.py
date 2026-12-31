#!/usr/bin/env python3
"""资产证券化加速还本排程。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "资产证券化加速还本排程"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或划款指令。"
ZERO = D("0.00")
ONE = D("1")
CENT = D("0.01")


def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def number(value, key, fraction=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    raw = str(value) if not isinstance(value, D) else format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,40}(?:\.[0-9]{1,18})?", raw):
        raise ValueError(f"{key} 格式或精度无效")
    n = D(raw)
    if n < ZERO or (fraction and n > ONE):
        raise ValueError(f"{key} 须在 [0,1]" if fraction else f"{key} 不得为负")
    if fraction:
        return n.normalize() if n else D(0)
    if n.as_tuple().exponent < -2:
        raise ValueError(f"{key} 金额最多两位小数")
    return money(n.copy_abs())


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"对象须且仅须包含 {names}")


def parse_input(data):
    fields(data, "notes periods turbo_fraction")
    fraction = number(data["turbo_fraction"], "turbo_fraction", True)
    for key in ("notes", "periods"):
        if not isinstance(data[key], list) or not data[key]:
            raise ValueError(f"{key} 须为非空数组")
    notes = {}
    for item in data["notes"]:
        fields(item, "id balance coupon_factor")
        key = item["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]{1,64}", key):
            raise ValueError("票据 id 无效")
        if key in notes:
            raise ValueError("票据 id 重复")
        notes[key] = (number(item["balance"], "balance"),
                      number(item["coupon_factor"], "coupon_factor", True))
    periods = []
    previous = ZERO
    for item in data["periods"]:
        fields(item, "period interest principal servicing_fee")
        p = number(item["period"], "period")
        if p <= previous or p != p.to_integral_value():
            raise ValueError("period 须为严格递增的正整数")
        previous = p
        periods.append((int(p), number(item["interest"], "interest"),
                        number(item["principal"], "principal"),
                        number(item["servicing_fee"], "servicing_fee")))
    return notes, periods, fraction


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        notes, periods, fraction = parse_input(data)
        return schedule(notes, periods, fraction)


def schedule(notes, periods, fraction):
    balances = {key: item[0] for key, item in notes.items()}
    arrears = dict.fromkeys(notes, ZERO)
    fee_unpaid = ZERO
    rows, alerts = [], []
    for p, interest, principal, fee in periods:
        fee_due = fee + fee_unpaid
        fee_paid = min(fee_due, interest)
        fee_unpaid = fee_due - fee_paid
        available = interest - fee_paid
        if fee_unpaid:
            alerts.append(dict(level="CRITICAL", code="FEE_SHORTFALL", period=p,
                               note_id=None, amount=fee_unpaid))

        details = []
        for key, (_, factor) in notes.items():
            opening = balances[key]
            accrued = money(opening * factor)
            due = accrued + arrears[key]
            paid = min(due, available)
            available -= paid
            arrears[key] = due - paid
            if arrears[key]:
                alerts.append(dict(level="CRITICAL", code="COUPON_SHORTFALL", period=p,
                                   note_id=key, amount=arrears[key]))
            details.append(dict(id=key, opening=opening, coupon_factor=format(factor, "f"),
                                accrued=accrued, coupon_due=due, coupon_paid=paid,
                                coupon_unpaid=arrears[key]))

        opening_total = sum(balances.values(), ZERO)
        target = money(available * fraction)
        turbo = min(target, max(ZERO, opening_total - principal))
        pool = principal + turbo
        for note in details:
            paid = min(pool, note["opening"])
            pool -= paid
            balances[note["id"]] -= paid
            note.update(principal_paid=paid, closing=balances[note["id"]])

        coupons = sum((n["coupon_paid"] for n in details), ZERO)
        repaid = sum((n["principal_paid"] for n in details), ZERO)
        closing = sum(balances.values(), ZERO)
        residual = available - turbo + pool
        cash_gap = interest + principal - fee_paid - coupons - repaid - residual
        balance_gap = opening_total - repaid - closing
        if cash_gap or balance_gap:
            raise ArithmeticError("现金或本金核对失败")
        rows.append(dict(period=p, interest=interest, principal=principal, servicing_fee=fee,
                         fee_due=fee_due, fee_paid=fee_paid, fee_unpaid=fee_unpaid,
                         coupon_paid=coupons, excess_spread=available, turbo_target=target,
                         turbo_paid=turbo, principal_paid=repaid, residual_cash=residual,
                         opening_balance=opening_total, closing_balance=closing,
                         cash_gap=cash_gap, balance_gap=balance_gap, notes=details))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                turbo_fraction=format(fraction, "f"), periods=rows, alerts=alerts)


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"{POLICY}。{NOTICE}",
             f"金额单位为元，加速比例为 {report['turbo_fraction']}。", "", "## 风险提示", ""]
    for alert in report["alerts"]:
        subject = "服务费" if alert["note_id"] is None else f"票据 `{alert['note_id']}` 票息"
        lines.append(f"- **CRITICAL** 第 {alert['period']} 期{subject}未付 {alert['amount']} 元。")
    if not report["alerts"]:
        lines.append("无欠付。")
    for r in report["periods"]:
        lines += ["", f"## 第 {r['period']} 期", "",
                  f"利息回款 {r['interest']}，本金回款 {r['principal']}。"
                  f"当期服务费 {r['servicing_fee']}，含结转应付 {r['fee_due']}，"
                  f"实付 {r['fee_paid']}，未付 {r['fee_unpaid']}。",
                  f"票息实付 {r['coupon_paid']}，超额利差 {r['excess_spread']}，"
                  f"拟加速 {r['turbo_target']}，实际加速 {r['turbo_paid']}，"
                  f"合计还本 {r['principal_paid']}，剩余现金 {r['residual_cash']}。", "",
                  "|档位|期初本金|票息因子|新计息|含结转应付|实付息|欠息|还本|期末本金|",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for n in r["notes"]:
            lines.append(f"|`{n['id']}`|{n['opening']}|{n['coupon_factor']}|{n['accrued']}|"
                         f"{n['coupon_due']}|{n['coupon_paid']}|{n['coupon_unpaid']}|"
                         f"{n['principal_paid']}|{n['closing']}|")
        lines += ["", f"期初本金 {r['opening_balance']}，期末本金 {r['closing_balance']}，"
                  f"现金差额 {r['cash_gap']}，本金差额 {r['balance_gap']}。"]
    return "\n".join(lines)


def build_demo_data():
    return dict(turbo_fraction="0.5",
                notes=[dict(id="A", balance=800000, coupon_factor="0.004"),
                       dict(id="B", balance=200000, coupon_factor="0.006")],
                periods=[dict(period=1, interest=9000, principal=78000, servicing_fee=600),
                         dict(period=2, interest=3600, principal=80000, servicing_fee=600),
                         dict(period=3, interest=8000, principal=85000, servicing_fee=600)])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(raw):
    if "e" in raw.lower() or len(raw) > 60:
        raise ValueError("数字过长或包含指数")
    value = D(raw)
    if not value.is_finite():
        raise ValueError("禁止非有限数")
    return value


def loads(raw):
    return json.loads(raw, parse_int=decimal_token, parse_float=decimal_token,
                      parse_constant=decimal_token, object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="出现严重欠付时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, ArithmeticError, RecursionError) as exc:
        print(f"[ERROR] 输入或核对失败，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, default=str, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
