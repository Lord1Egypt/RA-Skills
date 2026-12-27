#!/usr/bin/env python3
"""招投标代理服务费累进计算、分期回款现金流与保函占资成本核算器。"""

import argparse
import json
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "招投标代理服务费累进计算、分期回款现金流与保函占资成本核算器"
SKILL_ID = "07_agency_fee_cashflow_calc"
ZERO = D("0.00")
HUNDRED = D("100")
CATEGORIES = {"goods": "货物", "services": "服务", "engineering": "工程"}
COSTS = {"hardware": "硬件 BOM", "lines": "专线", "staff": "驻场", "warranty": "质保", "other": "其他"}
# 计价格〔2002〕1980号历史附表，分界单位万元，费率单位 %。
BANDS = (
    (100, "1.5", "1.5", "1"),
    (500, "1.1", "0.8", "0.7"),
    (1000, "0.8", "0.45", "0.55"),
    (5000, "0.5", "0.25", "0.35"),
    (10000, "0.25", "0.1", "0.2"),
    (100000, "0.05", "0.05", "0.05"),
    (None, "0.01", "0.01", "0.01"),
)


def money(value):
    return value.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def number(value, key, percent=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    try:
        n = D(value)
    except DecimalException as exc:
        raise ValueError(f"{key} 数值无效") from exc
    limit = HUNDRED if percent else D("1e15")
    places = 6 if percent else 2
    if not n.is_finite() or not ZERO <= n <= limit or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 须在 0 至 {limit}，最多 {places} 位小数")
    return abs(n) if percent else money(abs(n))


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def integer(n, key, low=0, high=600):
    if type(n) is not int or not low <= n <= high:
        raise ValueError(f"{key} 须为 {low} 至 {high} 的整数")
    return n


def period(row):
    start = integer(row["month"], "month")
    count = integer(row.get("count", 1), "count", 1, 601 - start)
    return range(start, start + count)


def agency(price, category, discount, floor, platform):
    column = list(CATEGORIES).index(category)
    lower = total = ZERO
    bands = []
    for upper, *rates in BANDS:
        end = min(price, D(upper) * 10000) if upper else price
        base = end - lower
        rate = D(rates[column])
        total += base * rate / HUNDRED
        bands.append(dict(base=base, rate_pct=rate, exact_fee=format(base * rate / HUNDRED, "f")))
        if end == price:
            break
        lower = end
    discounted = money(total * discount / HUNDRED)
    payable = max(discounted, floor)
    return dict(bands=bands, standard=money(total), discount_pct=discount,
                discounted=discounted, floor=floor, payable=payable,
                platform=platform, total=payable + platform)


def schedule(receipts, expenses, principal, term, fee, upfront):
    balance = peak = ZERO
    worst = None
    rows = []
    last = max(term, max(receipts), max(expenses, default=0))
    for month in range(last + 1):
        incoming = receipts.get(month, ZERO)
        direct = expenses.get(month, ZERO)
        fees = (fee if month == 0 else ZERO) + (upfront if month == 0 else ZERO)
        deposit = principal if month == 0 else ZERO
        refund = principal if month == term else ZERO
        net = incoming + refund - direct - fees - deposit
        balance += net
        if balance < -peak:
            peak, worst = -balance, month
        rows.append(dict(month=month, receipt=incoming, cost=direct, fees=fees,
                         deposit=deposit, refund=refund, net=net, balance=balance))
    return dict(peak=peak, worst_month=worst, closing=balance, months=rows)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 50
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "price category costs payments", "discount_pct floor platform guarantee")
    price = number(data["price"], "price")
    category = data["category"]
    if not price or category not in tuple(CATEGORIES):
        raise ValueError("price 必须为正，category 限 goods/services/engineering")
    for key in ("costs", "payments"):
        if not isinstance(data[key], list) or not 1 <= len(data[key]) <= 1000:
            raise ValueError(f"{key} 需要 1 至 1000 条记录")
    fee = agency(price, category, number(data.get("discount_pct", 100), "discount_pct", True),
                 number(data.get("floor", 0), "floor"), number(data.get("platform", 0), "platform"))
    totals = dict.fromkeys(COSTS, ZERO)
    expenses = {}
    for row in data["costs"]:
        fields(row, "kind month amount", "count")
        if row["kind"] not in tuple(COSTS):
            raise ValueError("成本 kind 无效")
        amount = number(row["amount"], "amount")
        for m in period(row):
            expenses[m] = expenses.get(m, ZERO) + amount
            totals[row["kind"]] += amount

    guarantee = data.get("guarantee", dict(kind="performance", pct=0, months=1,
                                            cash_pct=0, bond_pct=0))
    fields(guarantee, "kind pct months cash_pct bond_pct")
    if guarantee["kind"] not in ("performance", "advance"):
        raise ValueError("保证类型须为 performance 或 advance")
    term = integer(guarantee["months"], "months", 1)
    principal = money(price * number(guarantee["pct"], "pct", True) / HUNDRED)
    cash = money(principal * number(guarantee["cash_pct"], "cash_pct", True) * term / 1200)
    bond = money(principal * number(guarantee["bond_pct"], "bond_pct", True) * term / 1200)
    alerts = []
    report = dict(skill_id=SKILL_ID, policy="拟议 / PENDING_POLICY_PARAM", price=price,
                  category=category, agency=fee, costs=totals, alerts=alerts,
                  guarantee=dict(kind=guarantee["kind"], principal=principal, months=term,
                                 cash_cost=cash, bond_cost=bond, savings=cash - bond))

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    # 累计比例划分节点金额。常规等额付款尾期结清，极小金额改用累计分摊。
    receipts = {}
    pct = allocated = ZERO
    for i, row in enumerate(data["payments"]):
        fields(row, "month pct", "count deductions")
        months = period(row)
        deductions = row.get("deductions", [0] * len(months))
        if not isinstance(deductions, list) or len(deductions) != len(months):
            raise ValueError("deductions 长度应等于 count")
        share = number(row["pct"], "pct", True)
        if not share:
            raise ValueError("付款 pct 必须为正")
        pct += share
        target = money(price * pct / HUNDRED)
        tranche = target - allocated
        allocated = target
        installment = money(tranche / len(months))
        previous = ZERO
        for j, m in enumerate(months, 1):
            if installment * (len(months) - 1) > tranche:
                cumulative = money(tranche * j / len(months))
            else:
                cumulative = tranche if j == len(months) else installment * j
            due = cumulative - previous
            previous = cumulative
            deduction = number(deductions[j - 1], "deductions")
            if deduction > due:
                alert("CRITICAL", "DEDUCTION_CONFLICT", f"节点 {i+1} 第 {m} 月扣减超过应付额")
            receipts[m] = receipts.get(m, ZERO) + due - deduction
    report["payment_pct"] = pct
    if pct != HUNDRED:
        alert("CRITICAL", "PAYMENT_CONFLICT", f"付款合计 {pct}% 与 100% 冲突")
    if alerts:
        return report

    revenue = sum(receipts.values(), ZERO)
    direct = sum(totals.values(), ZERO)
    gross = revenue - direct
    report.update(revenue=revenue, deductions=price - revenue, direct=direct, gross=gross,
                  gross_pct=money(gross * HUNDRED / revenue) if revenue else None)
    for key, label, charge in (("cash", "现金保证金", cash), ("bond", "电子保函", bond)):
        is_cash = key == "cash"
        flow = schedule(receipts, expenses, principal if is_cash else ZERO,
                        term, fee["total"], ZERO if is_cash else charge)
        profit = gross - fee["total"] - charge
        flow.update(profit=profit, margin_pct=money(profit * HUNDRED / revenue) if revenue else None,
                    break_even_revenue=direct + fee["total"] + charge)
        report[key] = flow
        if flow["peak"]:
            alert("WARNING", "FUNDING_GAP", f"{label}第 {flow['worst_month']} 月末缺口达 {flow['peak']} 元")
        if profit <= ZERO:
            code = "BREAK_EVEN" if not profit else "NEGATIVE_MARGIN"
            alert("CRITICAL", code, f"{label}方案{'恰好保本' if not profit else '亏损'}，净利润 {profit} 元")
    return report


def build_demo_data():
    return dict(price=1240000, category="goods", discount_pct=70, floor=5000, platform=1000,
                costs=[dict(kind="hardware", month=0, amount=850000),
                       dict(kind="lines", month=1, amount=7000, count=12),
                       dict(kind="staff", month=1, amount=20000, count=12),
                       dict(kind="warranty", month=12, amount=40000)],
                payments=[dict(month=1, pct=70), dict(month=2, pct=30, count=12,
                          deductions=[500] + [0] * 11)],
                guarantee=dict(kind="performance", pct=10, months=36, cash_pct=5, bond_pct=1))


def render_markdown(r):
    f, g = r["agency"], r["guarantee"]
    lines = [f"# {TITLE}", "", f"项目参数均为{r['policy']}。金额单位为元，月份从 0 起算。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']}　{a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 代理费与担保", "",
              f"{CATEGORIES[r['category']]}报价 {r['price']}，按计价格〔2002〕1980号历史表模拟。",
              "", "|分段计费额|费率|未舍入费用|", "|---:|---:|---:|"]
    for b in f["bands"]:
        lines.append(f"|{b['base']}|{b['rate_pct']}%|{b['exact_fee']}|")
    lines += ["", f"基准 {f['standard']}，按 {f['discount_pct']}% 计取 {f['discounted']}，"
              f"保底 {f['floor']}，实计 {f['payable']}，另加平台费 {f['platform']}，共 {f['total']}。",
              "", f"{'履约' if g['kind']=='performance' else '预付款'}担保 {g['principal']}，"
              f"期限 {g['months']} 个月。现金占资成本 {g['cash_cost']}，电子保函费 {g['bond_cost']}，"
              f"改用保函节省 {g['savings']}。"]
    if "gross" not in r:
        return "\n".join(lines + ["", "回款数据冲突，暂停利润与现金流测算。"])

    def rate(n):
        return f"{n}%" if n is not None else "无净收入，无法计算"

    lines += ["", "## 成本与利润", "", "，".join(f"{v} {r['costs'][k]}" for k, v in COSTS.items()),
              "", f"扣减 {r['deductions']}，净回款 {r['revenue']}，成本 {r['direct']}，"
              f"毛利 {r['gross']}，毛利率 {rate(r['gross_pct'])}。",
              "", "现金占资按机会成本扣减利润，电子保函费在第 0 月支付。"]
    for key, label in (("cash", "现金保证金"), ("bond", "电子保函")):
        s = r[key]
        worst = s["worst_month"] if s["worst_month"] is not None else "无"
        lines += ["", f"## {label}", "", f"保本净回款 {s['break_even_revenue']}，净利润 {s['profit']}，"
                  f"净利率 {rate(s['margin_pct'])}。垫资峰值 {s['peak']}，最大缺口月份 {worst}。",
                  "", "|月|净回款|成本|费用|缴存|退还|当月净流量|累计余额|",
                  "|---:|---:|---:|---:|---:|---:|---:|---:|"]
        lines.extend("|" + "|".join(map(str, row.values())) + "|" for row in s["months"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=D, parse_constant=D,
            object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=str, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
