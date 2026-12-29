#!/usr/bin/env python3
"""抵押贷款池提前偿付推演。"""
import argparse
import json
import re
import sys
from decimal import Context, Decimal as D, DecimalException, Inexact, ROUND_HALF_UP, localcontext
from math import prod
from pathlib import Path

TITLE = "抵押贷款池提前偿付推演"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助推演，须人工复核，不构成最终审计结论或投资建议。"
ZERO, ONE = D("0"), D("1")
CENT, HALF_CENT = D("0.01"), D("0.005")
CALC_CONTEXT = Context(prec=96, rounding=ROUND_HALF_UP)
with localcontext(CALC_CONTEXT):
    EXACT_SURVIVAL = {(D(i) / 10) ** 12: D(i) / 10 for i in range(11)}
FIELDS = ("balance", "age", "remaining_months", "monthly_coupon", "ramp", "cap")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值类型无效")
    token = str(value) if not isinstance(value, D) else format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", token):
        raise ValueError("须为普通十进制数，整数最多30位，小数最多18位")
    result = D(token)
    return result if result else ZERO


def raw_number(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=raw_number,
                      parse_int=raw_number, parse_constant=raw_number,
                      object_pairs_hook=unique_object)


def money(value):
    return format(value.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def rate(value):
    return format(value.quantize(D("0.000000000000000001"), rounding=ROUND_HALF_UP), "f")


def amortization(term, coupon, elapsed):
    """Common denominator and numerators before applying prepayment survival."""
    if not coupon:
        return term, dict(payment=ONE, interest=ZERO, scheduled_principal=ONE,
                          closing=term - elapsed - ONE)
    q = ONE + coupon
    end, current = q ** term, q ** elapsed
    return end - ONE, dict(payment=coupon * end, interest=coupon * (end - current),
                           scheduled_principal=coupon * current, closing=end - q ** (elapsed + 1))


def monthly_survival(annual):
    # With at most 18 decimal places in annual, a rational twelfth root
    # has denominator dividing 10. Preserve it exactly for tie comparisons.
    if annual in EXACT_SURVIVAL:
        return EXACT_SURVIVAL[annual]
    return annual ** (ONE / 12)


def reaches_midpoint(midpoint, field, balance, term, coupon, factors):
    """Compare against a half cent without dividing or taking a cumulative root."""
    with localcontext() as ctx:
        while True:
            ctx.clear_flags()
            denominator, weights = amortization(term, coupon, len(factors) - 1)
            if field == "prepayment":
                weights[field] = weights["closing"] * (ONE - monthly_survival(factors[-1]))
            # Only closing includes this month's survival. Raising both sides
            # to power 12 turns the prior monthly roots into an exact product.
            left, right = balance * weights[field], midpoint * denominator
            # CPR is nondecreasing. A zero CPR means no earlier prepayments.
            if factors[-1] != ONE:
                annual = prod(factors if field == "closing" else factors[:-1], start=ONE)
                left, right = left ** 12 * annual, right ** 12
            # Allow for cancellation in the coupon and SMM differences.
            # An exact equality is resolved only with no inexact operations.
            if not ctx.flags[Inexact] or abs(left - right) > right.scaleb(48 - ctx.prec):
                return left >= right
            ctx.prec *= 2


def projected_money(value, field, balance, term, coupon, factors):
    # Even a minimum positive coupon costs at most 18 digits in q^N - 1.
    # With 96 digits and < 10^30 principal, this guard leaves ample margin.
    midpoint = value - value % CENT + HALF_CENT
    if abs(value - midpoint) < D("1e-36"):
        up = reaches_midpoint(midpoint, field, balance, term, coupon, factors)
        value = midpoint + HALF_CENT if up else midpoint - HALF_CENT
    return money(value)


def schedule(balance, age, term, coupon, ramp, cap):
    rows, factors = [], []
    opening, surviving = money(balance), balance
    for elapsed in range(int(term)):
        age += ONE
        cpr = min(cap, ramp * age)
        factors.append(ONE - cpr)
        retention = monthly_survival(factors[-1])
        smm = ONE - retention
        denominator, weights = amortization(term, coupon, elapsed)
        weights["prepayment"] = weights["closing"] * smm
        amounts = {}
        next_surviving = surviving * retention
        for field, weight in weights.items():
            base = next_surviving if field == "closing" else surviving
            value = base * weight / denominator
            amounts[field] = projected_money(value, field, balance, term, coupon, factors)
        rows.append(dict(month=elapsed + 1, age=int(age), opening=opening,
                         payment=amounts["payment"], interest=amounts["interest"],
                         scheduled_principal=amounts["scheduled_principal"], cpr=rate(cpr),
                         smm=rate(smm), prepayment=amounts["prepayment"], closing=amounts["closing"]))
        if not retention:
            break
        surviving, opening = next_surviving, amounts["closing"]
    return rows


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"pools"}:
        raise ValueError("顶层仅允许 pools")
    pools = data["pools"]
    if not isinstance(pools, list) or not 1 <= len(pools) <= 100:
        raise ValueError("pools 须为含 1 至 100 个池的数组")
    report = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, pools=[], alerts=[])
    seen = set()
    with localcontext(CALC_CONTEXT):
        for pool in pools:
            if not isinstance(pool, dict) or set(pool) != {"id", *FIELDS}:
                raise ValueError("贷款池字段缺失或多余")
            key = pool["id"]
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
                raise ValueError("池 ID 无效")
            if key in seen:
                raise ValueError("池 ID 重复")
            seen.add(key)
            values = [number(pool[k]) for k in FIELDS]
            balance, age, term, coupon, ramp, cap = values
            if balance < ZERO or balance != balance.quantize(CENT):
                raise ValueError("余额须非负且精确到分")
            for count in (age, term):
                if count != count.to_integral_value() or not ZERO <= count <= D("1200"):
                    raise ValueError("月数须为 0 至 1200 的整数")
            if not ZERO <= coupon <= ONE:
                raise ValueError("月票息须在 0 至 1 之间")
            result = dict(id=key, months=[])
            report["pools"].append(result)
            alerts = report["alerts"]
            before = len(alerts)
            for field, value in (("ramp", ramp), ("cap", cap)):
                if not ZERO <= value <= ONE:
                    alerts.append(dict(id=key, level="CRITICAL", code="INVALID_PROBABILITY",
                                       message=f"{field} 超出 [0,1]"))
            if not term and balance:
                alerts.append(dict(id=key, level="CRITICAL", code="TERM_EXHAUSTED",
                                   message="剩余期限为零但仍有本金"))
            if len(alerts) != before:
                continue
            if not balance:
                alerts.append(dict(id=key, level="WARNING", code="ZERO_BALANCE",
                                   message="余额为零，无待偿本金"))
                continue
            result["months"] = schedule(*values)
    return report


def demo():
    pool = dict(id="POOL-A", balance="250000.00", age=28, remaining_months=4,
                monthly_coupon="0.004", ramp="0.002", cap="0.06")
    return {"pools": [pool, dict(pool, id="POOL-B", remaining_months=0),
                      dict(pool, id="POOL-C", balance=0)]}


def markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"情景参数均为{POLICY}。金额单位为元，概率为小数。",
             "", "## 风险提示", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** `{alert['id']}` {alert['code']} {alert['message']}")
    if not report["alerts"]:
        lines.append("无预警。")
    for pool in report["pools"]:
        lines.extend(["", f"## 贷款池 `{pool['id']}`", ""])
        if not pool["months"]:
            lines.append("无推演明细，见风险提示。")
            continue
        lines.extend(["|期次|月龄|期初余额|计划月供|利息|计划本金|CPR|SMM|提前偿付|期末余额|",
                      "|" + "---:|" * 10])
        lines.extend("|" + "|".join(map(str, row.values())) + "|" for row in pool["months"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(demo() if args.demo else read_data(args.input))
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        reason = str(exc) if type(exc) is ValueError else "文件、编码或 JSON 内容无效"
        print(f"[ERROR] 输入无效，{reason}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
