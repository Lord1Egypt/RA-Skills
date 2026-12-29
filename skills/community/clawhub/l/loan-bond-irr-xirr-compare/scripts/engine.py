#!/usr/bin/env python3
"""融资方现金流与实际成本比选。"""
import argparse
import calendar
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "贷款/债券/设备融资租赁 IRR/XIRR/NPV 与等额本金/等额本息/气球贷精确比选器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作融资测算辅助工具，不构成最终审计、法律或投资意见。"
ZERO, ONE, HUNDRED = D(0), D(1), D(100)
CENT = D("0.01")
MODES = {"annuity": "等额本息", "equal_principal": "等额本金",
         "bullet": "先息后本", "custom": "自定义"}


def money(x):
    return x.quantize(CENT, rounding=ROUND_HALF_UP) or ZERO.quantize(CENT)


def pct(x):
    with localcontext() as ctx:
        ctx.prec = max(ctx.prec, x.adjusted() + 16)
        return (x * HUNDRED).quantize(D("0.0000000001"), rounding=ROUND_HALF_UP)


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(obj, key):
    v = obj.get(key, 0)
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(v, str) and not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", v):
        raise ValueError(f"{key} 格式无效")
    x = D(v)
    rate = key.endswith("_pct")
    limit = D(1000) if rate else D("1000000000000000")
    if not x.is_finite() or not ZERO <= x <= limit or x.as_tuple().exponent < (-8 if rate else -2):
        raise ValueError(f"{key} 超出范围或精度")
    return (x or ZERO) / HUNDRED if rate else money(x or ZERO)


def integer(v, low, high):
    if type(v) is not int or not low <= v <= high:
        raise ValueError(f"需要 {low} 至 {high} 的整数")
    return v


def read_date(v):
    if not isinstance(v, str) or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", v):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(v)


def due_date(start, months):
    year, month = divmod(start.month - 1 + months, 12)
    year += start.year
    month += 1
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def schedule(q, amount, start, freq):
    mode = q["mode"]
    if mode not in tuple(MODES):
        raise ValueError("mode 无效")
    balance = amount
    fee, deposit = number(q, "upfront_fee"), number(q, "deposit")
    if fee + deposit >= amount:
        raise ValueError("初始净到账须为正")
    rows = []

    def add(day, principal, interest, handling, balloon, upfront=ZERO, paid=ZERO, refund=ZERO):
        nonlocal balance
        balance -= principal
        if balance < ZERO or balloon > principal:
            raise ValueError("还本超额或尾款大于当期本金")
        net = (amount if not rows else ZERO) + refund - principal - interest - handling - upfront - paid
        rows.append(dict(period=len(rows), date=day.isoformat(), principal=money(principal),
                         interest=money(interest), upfront_fee=money(upfront),
                         handling_fee=money(handling), balloon=money(balloon), deposit=money(paid),
                         refund=money(refund), net=money(net), balance=money(balance)))

    add(start, ZERO, ZERO, ZERO, ZERO, fee, deposit)
    if mode == "custom":
        flows = q.get("payments")
        if not isinstance(flows, list) or not 1 <= len(flows) <= 600:
            raise ValueError("payments 需要 1 至 600 行")
        previous = start
        for i, flow in enumerate(flows, 1):
            fields(flow, "date principal interest", "handling_fee balloon")
            day = read_date(flow["date"])
            if day <= previous or (day - start).days > 220000:
                raise ValueError("日期须严格递增且跨度不超过 220000 天")
            previous = day
            last = i == len(flows)
            if not last and "balloon" in flow:
                raise ValueError("尾款只能出现在末期")
            add(day, number(flow, "principal"), number(flow, "interest"),
                number(flow, "handling_fee"), number(flow, "balloon"),
                refund=deposit if last else ZERO)
        if balance:
            raise ValueError("自定义还本合计与融资额冲突")
    else:
        n = integer(q["periods"], 1, 600)
        rate = number(q, "annual_rate_pct") / D(freq)
        basis = q.get("basis", "declining")
        if basis not in ("flat", "declining"):
            raise ValueError("basis 无效")
        flat = basis == "flat"
        handling = number(q, "handling_fee")
        balloon = amount if mode == "bullet" else number(q, "balloon")
        if balloon > amount:
            raise ValueError("尾款超过融资额")
        base = amount - balloon
        regular = money(base / D(n))
        annuity = mode == "annuity" and rate and not flat
        if annuity:
            regular = money(base * rate / (ONE - (ONE + rate) ** -n) + balloon * rate)
        for i in range(1, n + 1):
            last = i == n
            interest = money((amount if flat else balance) * rate)
            principal = regular - interest if annuity else regular
            principal = balance if last else min(balance - balloon, max(ZERO, principal))
            add(due_date(start, i * (12 // freq)), principal, interest, handling,
                balloon if last else ZERO, refund=deposit if last else ZERO)
    return rows


def pv(payments, times, rate, units):
    """按整期或实际天数折现，末笔已扣除保证金返还。"""
    if not rate:
        return sum(payments, ZERO)
    base = ONE + rate
    daily = None
    total = ZERO
    for payment, t in zip(payments, times):
        if not payment:
            continue
        years, extra = divmod(t, units)
        # 整年直接除以复利因子，避免先开 365 次方再乘回造成半分偏移。
        divisor = base ** years
        if extra:
            if daily is None:
                daily = base ** (ONE / D(units))
            divisor *= daily ** extra
        total += payment / divisor
    return total


def solve(proceeds, payments, times, units):
    # Only the last payment can be negative. With positive net cost the
    # discount polynomial crosses zero exactly once on (0, 1).
    if sum(payments, ZERO) == proceeds:
        if payments[-1] < ZERO:
            raise ValueError("零成本且末期净流入，收益率可能多解")
        return ZERO
    low, high = ZERO, ONE

    def residual(rate):
        return pv(payments, times, rate, units) - proceeds

    while residual(high) > ZERO:
        high *= 2
        if high > D("1e30"):
            raise ValueError("年化或周期收益率超出求解范围")
    for _ in range(170):
        mid = (low + high) / 2
        diff = residual(mid)
        if not diff:
            return mid
        if diff > ZERO:
            low = mid
        else:
            high = mid
    return (low + high) / 2


def quote(q, amount, start, discount, cap, prepay):
    if not isinstance(q, dict):
        raise ValueError("报价必须为对象")
    required = "id mode frequency"
    optional = "upfront_fee deposit penalty_pct"
    if q.get("mode") == "custom":
        required += " payments"
    else:
        required += " periods annual_rate_pct"
        optional += " handling_fee basis"
        if q.get("mode") != "bullet":
            optional += " balloon"
    fields(q, required, optional)
    ident = q["id"]
    if not isinstance(ident, str) or not re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,31}", ident):
        raise ValueError("报价编号无效")
    freq = integer(q["frequency"], 1, 12)
    if 12 % freq:
        raise ValueError("frequency 必须整除 12")
    rows = schedule(q, amount, start, freq)
    proceeds = rows[0]["net"]
    payments = [-r["net"] for r in rows[1:]]
    days = [(read_date(r["date"]) - start).days for r in rows[1:]]
    irr = solve(proceeds, payments, range(1, len(rows)), 1)
    xirr = solve(proceeds, payments, days, 365)
    npv = money(proceeds - pv(payments, days, discount, 365))
    outflow = sum(payments, ZERO) + rows[0]["upfront_fee"] + rows[0]["deposit"]
    alerts = []
    if xirr > cap + D("1e-40"):
        alerts.append(dict(level="CRITICAL", code="XIRR_CAP", id=ident,
                           message=f"XIRR 超过上限（{POLICY}）"))
    if q.get("basis") == "flat":
        alerts.append(dict(level="WARNING", code="FLAT", id=ident,
                           message="按初始本金计息，请核对实际年化成本"))
    if payments[-1] < ZERO:
        alerts.append(dict(level="WARNING", code="REFUND", id=ident,
                           message="末期净流入，仅比较非负收益率"))
    if prepay >= len(payments) or not rows[prepay]["balance"]:
        raise ValueError("提前结清节点须早于末期且仍有本金")
    remaining = rows[prepay]["balance"]
    penalty = money(remaining * number(q, "penalty_pct"))
    offsets = [day - (days[prepay - 1] if prepay else 0) for day in days[prepay:]]
    threshold = money(pv(payments[prepay:], offsets, discount, 365) - remaining + rows[0]["deposit"])
    return dict(id=ident, mode=q["mode"], frequency=freq, proceeds=proceeds,
                total_principal=sum((r["principal"] for r in rows), ZERO),
                total_outflow=outflow, gross_outflow=outflow + rows[0]["deposit"],
                npv=npv, irr_pct=pct(irr), apr_pct=pct(irr * freq),
                ear_pct=pct((ONE + irr) ** freq - ONE), xirr_pct=pct(xirr),
                penalty=penalty, breakeven_penalty=threshold, prepay_saving=threshold - penalty,
                schedule=rows), alerts, xirr

def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        fields(data, "loan_amount start_date discount_pct cap_pct quotes", "prepay_period")
        amount = number(data, "loan_amount")
        if not amount:
            raise ValueError("loan_amount 须为正")
        start = read_date(data["start_date"])
        discount, cap = number(data, "discount_pct"), number(data, "cap_pct")
        period = integer(data.get("prepay_period", 0), 0, 599)
        quotes = data["quotes"]
        if not isinstance(quotes, list) or not 1 <= len(quotes) <= 50:
            raise ValueError("quotes 需要 1 至 50 项")
        results, alerts, rates = [], [], {}
        for item in quotes:
            result, warnings, rate = quote(item, amount, start, discount, cap, period)
            key = result["id"]
            if key in rates:
                raise ValueError("报价编号重复")
            rates[key] = rate
            alerts.extend(warnings)
            results.append(result)

        def rank(metric, sign):
            def ordering(r):
                value = rates[r["id"]] if metric == "xirr_pct" else r[metric]
                return sign * value, r["id"]
            return [r["id"] for r in sorted(results, key=ordering)]

        rankings = {k: rank(k, 1 if k in ("total_outflow", "xirr_pct") else -1)
                    for k in ("total_outflow", "npv", "xirr_pct", "breakeven_penalty", "prepay_saving")}
        return dict(policy=POLICY, disclaimer=NOTICE, loan_amount=amount,
                    start_date=start.isoformat(), discount_pct=pct(discount), cap_pct=pct(cap),
                    prepay_period=period, quotes=results, rankings=rankings, alerts=alerts)


def build_demo_data():
    return dict(loan_amount=100000, start_date="2026-01-31", discount_pct=4, cap_pct=8,
                prepay_period=2, quotes=[
                    dict(id="Loan", mode="annuity", annual_rate_pct=5, frequency=4,
                         periods=4, upfront_fee=300, penalty_pct=1),
                    dict(id="Bond", mode="bullet", annual_rate_pct=6, frequency=4, periods=4),
                    dict(id="Lease", mode="equal_principal", annual_rate_pct=6, basis="flat",
                         frequency=4, periods=4, deposit=5000, balloon=10000,
                         handling_fee=100, upfront_fee=2000, penalty_pct=2)])


def fixed(x):
    return format(x, "f") if isinstance(x, D) else str(x)


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"融资额 {fixed(r['loan_amount'])} 元，起始日 {r['start_date']}，"
             f"年折现率 {fixed(r['discount_pct'])}%，XIRR 上限 {fixed(r['cap_pct'])}%（{POLICY}）。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['id']} {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines.extend(["", "## 融资方比选（元，利率为 %）", "",
                  f"第 {r['prepay_period']} 期后结清，假设立即退还保证金。净支出已扣除返还。",
                  "", "|编号|结构|净到账|毛支出|净支出|NPV|期 IRR|APR|EAR|XIRR|罚金|保本罚金|结清节省|",
                  "|---|---|" + "---:|" * 11])
    for q in r["quotes"]:
        values = [q["id"], MODES[q["mode"]]] + [q[k] for k in (
            "proceeds", "gross_outflow", "total_outflow", "npv", "irr_pct", "apr_pct", "ear_pct",
            "xirr_pct", "penalty", "breakeven_penalty", "prepay_saving")]
        lines.append("|" + "|".join(map(fixed, values)) + "|")
    lines.append("")
    for title, key in zip(("净支出低至高", "NPV 高至低", "XIRR 低至高", "保本罚金高至低", "节省高至低"),
                          r["rankings"]):
        lines.append(f"- {title}　" + " → ".join(r["rankings"][key]))
    for q in r["quotes"]:
        lines.extend(["", f"## {q['id']}（每年 {q['frequency']} 期，还本 {fixed(q['total_principal'])} 元）",
                      "", "|期|日期|本金|利息|前置费|手续费|其中尾款|保证金|返还|净流量|剩余本金|",
                      "|---:|---|" + "---:|" * 9])
        lines.extend("|" + "|".join(map(fixed, row.values())) + "|" for row in q["schedule"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def reject_constant(_):
    raise ValueError("JSON 非有限数字")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令行参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=D,
            parse_constant=reject_constant, object_pairs_hook=unique_object)
        report = calculate(data)
        print(json.dumps(report, default=fixed, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, ArithmeticError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
