#!/usr/bin/env python3
"""商业地产年度承销模型。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "商业地产/产业园 NOI 净营运收入、资本化率（Cap Rate）、DSCR 偿债覆盖与投资承销核算器"
NOTICE = "仅作辅助测算，不构成投资建议或最终审计结论。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO, ONE, HUNDRED = D(0), D(1), D(100)
MIN_DSCR, MAX_LTV = D("1.25"), D("75")
COSTS = "tax insurance management cam reserves"


def fields(obj, keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys.split()):
        raise ValueError(f"字段缺失或多余，应为 {keys}")


def number(obj, key, rate=False, low=ZERO):
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    raw = str(value)
    if len(raw) > 32 or not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", raw):
        raise ValueError(f"{key} 格式错误")
    n = D(raw)
    if not low <= n <= (HUNDRED if rate else D("1e15")) or n.as_tuple().exponent < (-6 if rate else -2):
        raise ValueError(f"{key} 超出范围或精度")
    return n or ZERO


def fixed(n, unit="0.01"):
    if n is None:
        return None
    rounded = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(rounded.copy_abs() if not rounded else rounded, "f")


def ratio(n):
    return fixed(n, "0.000001")


def irr_pct(flows):
    """仅解负投入、一次变号的现金流，令 x = 1 + IRR，按降幂求终值。"""
    seen_income = False
    for flow in flows:
        if seen_income and flow < ZERO:
            return None
        seen_income |= flow > ZERO
    if not seen_income:
        return None

    def future(x):
        total = flows[0]
        for flow in flows[1:]:
            total = total * x + flow
        return total

    with localcontext() as ctx:
        ctx.prec = 90
        lo, hi = ZERO, ONE
        while future(hi) > ZERO:
            hi *= D(2)
        for _ in range(240):
            mid = (lo + hi) / D(2)
            value = future(mid)
            if not value:
                return ratio((mid - ONE) * HUNDRED)
            if value > ZERO:
                lo = mid
            else:
                hi = mid
        left = D(ratio((lo - ONE) * HUNDRED))
        right = D(ratio((hi - ONE) * HUNDRED))
        if left == right:
            return ratio(left)
        # 根正好在舍入分界附近时，在该点用原现金流高精度判号。
        ctx.prec = 3000
        boundary = (left + right) / D(2)
        sign = future(ONE + boundary / HUNDRED)
        return ratio(boundary if not sign else right if sign > ZERO else left)


def income(data):
    leases = data["leases"]
    if not isinstance(leases, list) or not 1 <= len(leases) <= 1000:
        raise ValueError("leases 需要 1 至 1000 条记录")
    ids = set()
    gpr = reimbursements = ZERO
    for row in leases:
        fields(row, "id annual_rent reimbursement")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", key) or key in ids:
            raise ValueError("租约 id 无效或重复")
        ids.add(key)
        gpr += number(row, "annual_rent")
        reimbursements += number(row, "reimbursement")
    loss = number(data, "vacancy_credit_loss")
    egi = gpr + reimbursements - loss
    if egi < ZERO:
        raise ValueError("空置与坏账损失超过潜在总收入")
    fields(data["expenses"], COSTS)
    costs = sum((number(data["expenses"], k) for k in COSTS.split()), ZERO)
    noi = egi - costs
    return noi, dict(gpr=fixed(gpr), reimbursements=fixed(reimbursements),
                     vacancy_credit_loss=fixed(loss), egi=fixed(egi), opex=fixed(costs),
                     expense_ratio_pct=ratio(costs * HUNDRED / egi) if egi else None,
                     noi=fixed(noi))


def scenario(bps, cap, forward, balance_num, asset, equity_num, denominator):
    stressed = cap + D(bps) / HUNDRED
    sale_num = forward * HUNDRED
    sale = sale_num / stressed if forward > ZERO else None
    row = dict(shock_bps=bps, exit_cap_pct=ratio(stressed), sale_price=fixed(sale),
               net_sale_equity=None, equity_multiple=None, unlevered_irr_pct=None,
               levered_irr_pct=None)
    if sale is None:
        return row
    # 各现金流同乘正公分母，防止循环小数抵消后残值引发虚假变号。
    proceeds_num = sale_num * denominator - balance_num * stressed
    proceeds = proceeds_num / (denominator * stressed)
    unlevered = [x * stressed for x in asset]
    unlevered[-1] += sale_num
    levered = [x * stressed for x in equity_num]
    levered[-1] += proceeds_num
    distributions = sum((x for x in levered if x > ZERO), ZERO)
    invested = -sum((x for x in levered if x < ZERO), ZERO)
    row.update(net_sale_equity=fixed(proceeds), equity_multiple=ratio(distributions / invested),
               unlevered_irr_pct=irr_pct(unlevered), levered_irr_pct=irr_pct(levered))
    return row


def calculate(data):
    with localcontext() as ctx:
        # 50 年、八位小数利率的幂和契约交叉乘积均可精确容纳。
        ctx.prec = 550
        ctx.rounding = ROUND_HALF_UP
        return underwrite(data)


def underwrite(data):
    fields(data, "leases vacancy_credit_loss expenses price cap_pct loan interest_pct "
                 "term_years hold_years noi_growth_pct exit_cap_pct")
    noi, operating = income(data)
    price, loan = number(data, "price"), number(data, "loan")
    cap, exit_cap = number(data, "cap_pct", True), number(data, "exit_cap_pct", True)
    interest = number(data, "interest_pct", True) / HUNDRED
    growth = number(data, "noi_growth_pct", True, -HUNDRED) / HUNDRED
    term, hold = data["term_years"], data["hold_years"]
    if type(term) is not int or type(hold) is not int or not 1 <= hold <= term <= 50:
        raise ValueError("年限须为整数，1 ≤ 持有期 ≤ 贷款期 ≤ 50")
    if not ZERO <= loan < price or not cap or not exit_cap:
        raise ValueError("须有正权益、正资本化率及正退出资本化率")

    power = (ONE + interest) ** term
    numerator, denominator = (interest * power, power - ONE) if interest else (ONE, D(term))
    service = loan * numerator / denominator
    alerts = []

    def alert(level, code, message):
        alerts.append(dict(level=level, code=code, message=message))

    if loan and noi * denominator < MIN_DSCR * loan * numerator:
        alert("CRITICAL", "DSCR_LOW", "首年 DSCR 低于 1.25 倍")
    if loan * HUNDRED > MAX_LTV * price:
        alert("CRITICAL", "LTV_HIGH", "收购 LTV 超过 75%")
    if noi <= ZERO:
        alert("WARNING", "NOI_NONPOSITIVE", "首年 NOI 非正，无法资本化估值")

    # 先求两项约束的最小上限，若四舍五入越界则回退一分。
    limit = min(price * MAX_LTV / HUNDRED, max(noi, ZERO) * denominator / (MIN_DSCR * numerator))
    ceiling = limit.quantize(D("0.01"), rounding=ROUND_HALF_UP)
    if ceiling * HUNDRED > price * MAX_LTV or ceiling * MIN_DSCR * numerator > max(noi, ZERO) * denominator:
        ceiling -= D("0.01")
    operating.update(cap_pct=ratio(cap), entry_cap_pct=ratio(noi * HUNDRED / price),
                     implied_value=fixed(noi * HUNDRED / cap) if noi > ZERO else None)
    debt = dict(price=fixed(price), loan=fixed(loan), equity=fixed(price - loan),
                annual_service=fixed(service), ltv_pct=ratio(loan * HUNDRED / price),
                debt_yield_pct=ratio(noi * HUNDRED / loan) if loan else None,
                dscr=ratio(noi * denominator / (loan * numerator)) if loan else None,
                max_loan=fixed(ceiling))
    asset, equity_num = [-price], [(loan - price) * denominator]
    years = []
    current = noi
    for year in range(1, hold + 1):
        cash_num = current * denominator - loan * numerator
        remaining = power - (ONE + interest) ** year if interest else D(term - year)
        balance_num = loan * remaining
        asset.append(current)
        equity_num.append(cash_num)
        years.append(dict(year=year, noi=fixed(current), equity_cash=fixed(cash_num / denominator),
                          balance=fixed(balance_num / denominator)))
        current = (current * (ONE + growth)).quantize(D("0.01"), rounding=ROUND_HALF_UP)
    scenarios = [scenario(b, exit_cap, current, balance_num, asset, equity_num, denominator)
                 for b in (0, 50, 100)]
    if current <= ZERO:
        alert("WARNING", "NO_EXIT_VALUE", "退出次年 NOI 非正，退出指标不可用")
    elif any(s["levered_irr_pct"] is None for s in scenarios):
        alert("WARNING", "IRR_UNDEFINED", "部分情景权益现金流无正回款或多次变号")
    return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, min_dscr=ratio(MIN_DSCR),
                max_ltv_pct=ratio(MAX_LTV), operating=operating, debt=debt,
                year1_coc_pct=ratio(equity_num[1] * HUNDRED / -equity_num[0]), years=years,
                forward_noi=fixed(current), scenarios=scenarios, alerts=alerts)


def build_demo_data():
    return dict(leases=[dict(id="A", annual_rent=600000, reimbursement=40000),
                        dict(id="B", annual_rent=300000, reimbursement=20000)],
                vacancy_credit_loss=60000, expenses=dict(tax=80000, insurance=20000,
                management=40000, cam=40000, reserves=20000), price=10000000,
                cap_pct=7, loan=8000000, interest_pct=5, term_years=20,
                hold_years=5, noi_growth_pct=2, exit_cap_pct=7)


def render_markdown(r):
    o, d = r["operating"], r["debt"]

    def show(value, suffix=""):
        return "不适用" if value is None else str(value) + suffix

    lines = [f"# {TITLE}", "", NOTICE, "", f"拟议阈值（{POLICY}）首年 DSCR ≥ {r['min_dscr']} 倍，"
             f"LTV ≤ {r['max_ltv_pct']}%。金额单位为元。", "", "## 承销提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 首年经营与融资", "",
              f"GPR {o['gpr']} + 费用补偿 {o['reimbursements']} − 空置坏账 {o['vacancy_credit_loss']} "
              f"= EGI {o['egi']}，减营运费用 {o['opex']}，得 NOI {o['noi']}。",
              "", f"费用率 {show(o['expense_ratio_pct'], '%')}，买入资本化率 {o['entry_cap_pct']}%，"
              f"按 {o['cap_pct']}% 估值 {show(o['implied_value'])}。",
              "", f"买价 {d['price']}，贷款 {d['loan']}，权益 {d['equity']}，贷款上限 {d['max_loan']}。",
              "", f"年还本付息 {d['annual_service']}，LTV {d['ltv_pct']}%，"
              f"债务收益率 {show(d['debt_yield_pct'], '%')}，DSCR {show(d['dscr'], '倍')}，"
              f"首年现金回报率 {r['year1_coc_pct']}%。", "", "## 持有期现金流（不含出售）", "",
              "|年|NOI|权益现金流|年末贷款余额|", "|---:|---:|---:|---:|"]
    lines.extend("|" + "|".join(map(str, row.values())) + "|" for row in r["years"])
    lines += ["", f"## 退出压力测试（次年 NOI {r['forward_noi']}）", "",
              "|加点 bps|退出率 %|售价|偿债后净售款|权益倍数|无杠杆 IRR %|杠杆 IRR %|",
              "|---:|---:|---:|---:|---:|---:|---:|"]
    lines.extend("|" + "|".join(show(v) for v in row.values()) + "|" for row in r["scenarios"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 存在重复字段")
    return obj


def parse_decimal(token):
    if "e" in token.lower() or len(token) > 32 or not D(token).is_finite():
        raise ValueError("请使用普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏演示")
    source.add_argument("--input", type=Path, help="读取 UTF-8 JSON")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="触发红线时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=parse_decimal,
            parse_constant=parse_decimal, object_pairs_hook=unique_object)
        report = calculate(data)
        output = json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else render_markdown(report)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(output)
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
