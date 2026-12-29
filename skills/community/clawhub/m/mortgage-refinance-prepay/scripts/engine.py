#!/usr/bin/env python3
"""房贷提前还款与转贷回本测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from math import gcd
from pathlib import Path

TITLE = "房贷提前还款与转贷回本测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计或贷款建议，须由专业人员复核。"
ZERO = D("0.00")
CENT = D("0.01")


def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP) or ZERO


def ratio_money(numerator, denominator):
    # Decimal // truncates toward zero. The third decimal alone decides HALF_UP.
    mills = (numerator * 1000) // denominator
    return money(mills.scaleb(-3))


def growth_ratio(pct):
    """Exact reduced numerator and denominator of 1 + pct / 1200."""
    n, d = pct.as_integer_ratio()
    d *= 1200
    common = gcd(n, d)
    return D((d + n) // common), D(d // common)


def ratio_precision(months):
    # Six rate decimals imply both growth terms are <= 1.3e9 (10 digits).
    # Reserve another 64 digits for cash totals, an extra rate factor and mills.
    return 64 + 10 * months


def numeric_token(raw):
    if len(raw) > 64 or "e" in raw.lower() or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", raw):
        raise ValueError("只接受普通十进制数")
    return D(raw)


def number(value, key, upper, places, low=0):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为数值")
    n = value if isinstance(value, D) else numeric_token(str(value))
    if not n.is_finite() or not low <= n <= upper or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 超出范围或精度")
    return n or D(0)


def amount(value, key):
    return money(number(value, key, D("1000000000000000"), 2))


def rate(obj, key):
    return number(obj[key], key, 100, 6).normalize()


def month(obj, key, low=1):
    n = number(obj[key], key, 600, 6, low)
    if n != n.to_integral_value():
        raise ValueError(f"{key} 必须为整数")
    return int(n)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象必须且只能含 {keys}")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    data = json.loads(raw, parse_float=numeric_token, parse_int=numeric_token,
                      parse_constant=numeric_token, object_pairs_hook=unique_object)
    # Check decoded strings so JSON escapes cannot hide control characters.
    pending = [data]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            pending.extend(item.keys())
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
        elif isinstance(item, str) and re.search(r"[\x00-\x1f\x7f-\x9f]", item):
            raise ValueError("JSON 字段名与字符串值禁止控制字符")
    return data


def events_for(rows, term):
    if not isinstance(rows, list):
        raise ValueError("prepayments 必须为数组")
    events = {}
    previous = -1
    for item in rows:
        fields(item, "month amount mode")
        m = month(item, "month", 0)
        extra = amount(item["amount"], "amount")
        mode = item["mode"]
        if not previous < m < term or not extra or mode not in ("term", "payment"):
            raise ValueError("提前还款月份须严格递增且早于到期月，金额须为正，模式须为 term 或 payment")
        events[m] = (extra, mode)
        previous = m
    return events


def installment(balance, pct, count):
    if not pct:
        return ratio_money(balance, count)
    a, b = growth_ratio(pct)
    with localcontext() as ctx:
        ctx.prec = ratio_precision(count)
        power = a ** count
        return ratio_money(balance * (a - b) * power, b * (power - b ** count))


def schedule(balance, pct, term, events, horizon):
    due = installment(balance, pct, term)
    maturity = term
    result = []
    for m in range(max(term, horizon) + 1):
        interest = principal = extra = ZERO
        if m and balance:
            interest = ratio_money(balance * pct, 1200)
            principal = balance if m == maturity else min(balance, max(ZERO, due - interest))
            balance -= principal
        if m in events:
            extra, mode = events[m]
            if extra > balance:
                raise ValueError(f"第 {m} 月提前还款超过当期可偿本金")
            balance -= extra
            if balance and mode == "payment":
                due = installment(balance, pct, maturity - m)
            elif balance:
                # Preserve the resulting shorter maturity for a later payment recast.
                remaining = balance
                for end in range(m + 1, maturity):
                    remaining -= max(ZERO, due - ratio_money(remaining * pct, 1200))
                    if remaining <= 0:
                        maturity = end
                        break
        result.append(dict(month=m, principal=principal, interest=interest,
                           prepayment=extra, balance=balance))
    return result


def cost(row):
    return row["principal"] + row["interest"] + row["prepayment"]


def compare(base, plan, fee, horizon, opportunity):
    a, b = growth_ratio(opportunity)
    denominator = weight = D(1)
    cash_numerator = -fee
    last_loss = 0
    with localcontext() as ctx:
        ctx.prec = ratio_precision(horizon)
        for m in range(horizon + 1):
            # Carry cash flows over a**m. Only this month's snapshot includes equity.
            if m:
                denominator *= a
                weight *= b
                cash_numerator *= a
            old, new = base[m], plan[m]
            cash_numerator += (cost(old) - cost(new)) * weight
            net = cash_numerator + (old["balance"] - new["balance"]) * weight
            savings = ratio_money(net, denominator)
            new["discounted_savings"] = savings
            if savings < 0:
                last_loss = m
    return savings, None if last_loss == horizon else last_loss + 1


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        fields(data, "principal annual_rate_pct term_months horizon_months opportunity_pct plans")
        opening = amount(data["principal"], "principal")
        plans = data["plans"]
        if not opening or not isinstance(plans, list) or not 1 <= len(plans) <= 20:
            raise ValueError("本金须为正且 plans 须含 1 至 20 个方案")
        horizon = month(data, "horizon_months")
        opportunity = rate(data, "opportunity_pct")
        base = schedule(opening, rate(data, "annual_rate_pct"),
                        month(data, "term_months"), {}, horizon)
        results, alerts, seen = [], [], set()
        for p in plans:
            fields(p, "id annual_rate_pct term_months switching_fee prepayments")
            key = p["id"]
            if (not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_一-龥-]{1,40}", key)
                    or key in seen):
                raise ValueError("方案 ID 无效或重复")
            seen.add(key)
            term = month(p, "term_months")
            fee = amount(p["switching_fee"], "switching_fee")
            rows = schedule(opening, rate(p, "annual_rate_pct"), term,
                            events_for(p["prepayments"], term), horizon)
            savings, first = compare(base, rows, fee, horizon, opportunity)
            results.append(dict(id=key, switching_fee=fee, schedule=rows,
                                horizon_balance=rows[horizon]["balance"],
                                discounted_savings=savings, break_even_month=first))
            if savings <= 0:
                loss = savings < 0
                alerts.append(dict(id=key, level="CRITICAL" if loss else "WARNING",
                                   code="NET_LOSS" if loss else "EVEN",
                                   message="观察期末折现净损失" if loss else "观察期末恰好持平"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, horizon_months=horizon,
                    opportunity_pct=format(opportunity, "f"), baseline=base,
                    baseline_horizon_balance=base[horizon]["balance"], plans=results, alerts=alerts)


def build_demo_data():
    return dict(principal=360000, annual_rate_pct="4.2", term_months=24,
                horizon_months=12, opportunity_pct=2, plans=[
                    dict(id="缩期", annual_rate_pct="4.2", term_months=24, switching_fee=0,
                         prepayments=[dict(month=1, amount=60000, mode="term")]),
                    dict(id="转贷", annual_rate_pct="3.6", term_months=36, switching_fee=5000,
                         prepayments=[dict(month=0, amount=30000, mode="payment")])])


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"规则与阈值均为{r['policy']}。",
             f"观察期 {r['horizon_months']} 个月，年机会成本率 {r['opportunity_pct']}%，金额单位为元。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** `{a['id']}` {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 同期比较", "", "|方案|切换费|期末本金|折现节省|持续回本月|",
              "|---|---:|---:|---:|---:|", f"|原贷|0.00|{r['baseline_horizon_balance']}|—|—|"]
    for p in r["plans"]:
        lines.append(f"|`{p['id']}`|{p['switching_fee']}|{p['horizon_balance']}|"
                     f"{p['discounted_savings']}|{p['break_even_month'] or '期内未回本'}|")
    tables = [("原贷", r["baseline"])] + [(f"方案 `{p['id']}`", p["schedule"]) for p in r["plans"]]
    for label, rows in tables:
        lines += ["", f"## {label}逐月明细", "", "|月|常规本金|利息|提前还款|剩余本金|累计折现节省|",
                  "|---:|---:|---:|---:|---:|---:|"]
        lines.extend(f"|{x['month']}|{x['principal']}|{x['interest']}|{x['prepayment']}|"
                     f"{x['balance']}|{x.get('discounted_savings', '—')}|" for x in rows)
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
        data = build_demo_data() if args.demo else parse_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=str, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
