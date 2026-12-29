#!/usr/bin/env python3
"""固定利率债券组合核算。"""

import argparse
import calendar
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, getcontext, localcontext
from fractions import Fraction
from math import lcm
from pathlib import Path

TITLE = "公司债/国债到期收益率（YTM）、麦考利/修正久期、凸度（Convexity）与利率冲击核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供资金管理辅助测算，不构成投资建议或最终审计结论。"
SHOCKS = (-200, -100, -50, 50, 100, 200)
BP = D("0.0001")
ZERO = D(0)
HALF_STEP = D("5e-13")
# More than 33 digits per period for up to 101 years of monthly payments.
MAX_PRECISION = 40960


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"必填字段 {required}，可选字段 {optional or '无'}")


def number(value, key="数值", *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError(f"{key} 精度或格式错误")
        raw = format(value, "f")
    else:
        raw = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,12})?", raw):
        raise ValueError(f"{key} 格式或位数错误")
    n = D(raw)
    if n < 0 or (positive and not n):
        raise ValueError(f"{key} 超出允许范围")
    return n or ZERO


def token(raw):
    if "e" in raw.lower():
        raise ValueError("不接受科学计数法")
    return number(raw)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    data = json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)
    pending = [data]
    while pending:
        value = pending.pop()
        if isinstance(value, dict):
            pending.extend(value)
            pending.extend(value.values())
        elif isinstance(value, list):
            pending.extend(value)
        elif isinstance(value, str) and re.search(r"[\x00-\x1f\x7f-\x9f]", value):
            raise ValueError("键名与字符串值禁止控制字符")
    return data


def rounded(n):
    with localcontext() as ctx:
        ctx.prec = max(70, n.adjusted() + 16)
        return n.quantize(D("0.000000000001"), rounding=ROUND_HALF_UP) or ZERO


def fmt(n):
    value = rounded(n)
    return format(value, "f").rstrip("0").rstrip(".") if value else "0"


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def schedule(settle, maturity, freq):
    if settle >= maturity or maturity.year - settle.year > 100:
        raise ValueError("到期须晚于结算，年份差最多 100")
    end_month = maturity.day == calendar.monthrange(maturity.year, maturity.month)[1]
    month = maturity.year * 12 + maturity.month - 1
    dates = [maturity]
    while dates[-1] > settle:
        month -= 12 // freq
        y, m = divmod(month, 12)
        last = calendar.monthrange(y, m + 1)[1]
        dates.append(date(y, m + 1, last if end_month else min(last, maturity.day)))
    return dates[-1], dates[-2::-1]


def year_fraction(start, end, basis, period_days, freq):
    if basis == "ACT/ACT":
        return Fraction((end - start).days, period_days * freq)
    if basis == "ACT/365":
        return Fraction((end - start).days, 365)
    if basis == "30/360":
        days = ((end.year - start.year) * 360 + (end.month - start.month) * 30
                + min(end.day, 30) - min(start.day, 30))
        return Fraction(days, 360)
    raise ValueError("未知 day_count")


def price(flows, q):
    if q <= 0:
        raise ValueError("冲击后复利因子须为正")
    return sum((cash / q ** periods for periods, cash in flows), ZERO)


def solve(flows, target):
    # Positive cash flows and times guarantee a strictly decreasing price in q.
    lo, hi = ZERO, D(1)
    if price(flows, hi) == target:
        return hi
    while price(flows, hi) > target:
        hi *= 2
        if hi > D("1e32"):
            raise ValueError("收益率超出求解范围")
    if len(flows) == 1:
        t, cash = flows[0]
        return (cash / target) ** (1 / t)
    # Keep a bracket for Newton steps that would leave the positive domain.
    tol = D(1).scaleb(8 - getcontext().prec)
    q = hi
    for _ in range(360):
        pv = moment = ZERO
        for t, cash in flows:
            discounted = cash / q**t
            pv += discounted
            moment += t * discounted
        if abs(pv - target) <= target * tol:
            return q
        if pv > target:
            lo = q
        else:
            hi = q
        candidate = q + q * (pv - target) / moment
        q = candidate if pv <= 2 * target and lo < candidate < hi else (lo + hi) / 2
    raise ValueError("收益率未收敛")


def polynomial(grid, root, moments=False):
    """Sum scaled cash flows over a common denominator a^n for x = a/b."""
    m, terms = grid
    a, b = D(root.numerator), D(root.denominator)
    with localcontext() as ctx:
        # Reserve every digit of the powers, plus cash and moment coefficients.
        ctx.prec += terms[-1][0] * (max(a.adjusted(), b.adjusted()) + 1)
        total = first = second = ZERO
        den = power = D(1)
        previous = 0
        for j, cash in terms:
            gap = j - previous
            factor = a**gap
            den *= factor
            power *= b**gap
            term = cash * power
            total = total * factor + term
            if moments:
                first = first * factor + j * term
                second = second * factor + j * (j + m) * term
            previous = j
        return total, den, first, second


def verified_factor(q, grid, target_num, target_den):
    """Certify a rational root on the exact payment grid, including fractional periods."""
    m, terms = grid
    scale = 10**12
    leading = int(target_num * scale)
    constant = int(terms[-1][1] * target_den * scale)
    x = q if m == 1 else q ** (D(1) / m)
    candidate = Fraction(x).limit_denominator(leading)
    a, b = candidate.numerator, candidate.denominator
    if not a or leading % b or constant % a:
        return None
    total, den, _, _ = polynomial(grid, candidate)
    with localcontext() as ctx:
        ctx.prec += max(total.adjusted(), den.adjusted())
        return candidate if total * target_den == target_num * den else None


def exact_root(value, degree):
    """Return the positive integer root only for a perfect power."""
    if degree == 1 or value == 1:
        return value
    if degree >= value.bit_length():  # Even 2**degree exceeds value.
        return None
    lo, hi = 1, 1 << ((value.bit_length() + degree - 1) // degree)
    while lo <= hi:
        mid = (lo + hi) // 2
        power = mid**degree
        if power == value:
            return mid
        if power < value:
            lo = mid + 1
        else:
            hi = mid - 1
    return None


def grid_root(factor, m):
    # A reduced positive fraction has a rational m-th root exactly when
    # its numerator and denominator are both perfect m-th powers.
    if factor <= 0:
        raise ValueError("冲击后复利因子须为正")
    if m == 1:
        return factor
    a = exact_root(factor.numerator, m)
    b = exact_root(factor.denominator, m)
    return Fraction(a, b) if a and b else None


def sum_ratios(terms):
    # Combine long coupon polynomials in a balanced tree, sharing equal denominators.
    if len(terms) == 1:
        return terms[0]
    mid = len(terms) // 2
    a, b = sum_ratios(terms[:mid])
    c, d = sum_ratios(terms[mid:])
    if b == d:
        return a + c, b
    return a * d + c * b, b * d


def quotient(num, den, precision):
    # Avoid expanding a quotient to the size of a whole portfolio's denominator.
    # If division lands exactly on a display midpoint, resolve any residual
    # with enough digits to distinguish it from a true tie.
    with localcontext() as ctx:
        ctx.prec = precision
        value = num / den
        if abs(value - rounded(value)) == HALF_STEP:
            # The denominator can itself contain decimal places (coupon weights).
            ctx.prec += len(den.as_tuple().digits) + max(
                0, den.as_tuple().exponent - num.as_tuple().exponent)
            value = num / den
        return value


class RoundingGuard:
    """Track numerical dependencies separately from exact rational ties."""

    def __init__(self, precision):
        self.precision = precision
        self.retry = False
        self.risks = set()
        self.shifts = set()

    def check(self, value, scale=0):
        # Allow for the solver's eight residual digits, accumulated powers
        # and cancellation when a shocked factor is close to zero.
        magnitude = max(0, scale, value.adjusted())
        margin = D(1).scaleb(magnitude + 48 - self.precision)
        if HALF_STEP - abs(value - rounded(value)) <= margin:
            self.retry = True


def bond(row, settle, stressed, guard):
    fields(row, "id face_value clean_price coupon_pct frequency maturity day_count", "call")
    face = number(row["face_value"], "face_value", positive=True)
    clean = number(row["clean_price"], "clean_price", positive=True)
    rate = number(row["coupon_pct"], "coupon_pct")
    freq = number(row["frequency"], "frequency")
    if freq not in (1, 2, 4, 12) or rate > 100:
        raise ValueError("付息频率或票息超出范围")
    maturity = day(row["maturity"])
    frequency = int(freq)
    prev, dates = schedule(settle, maturity, frequency)
    basis = row["day_count"]
    days = (dates[0] - prev).days
    elapsed = year_fraction(prev, settle, basis, days, frequency)
    accrued = rate * elapsed.numerator / elapsed.denominator
    dirty_num = clean * elapsed.denominator + rate * elapsed.numerator
    dirty = dirty_num / elapsed.denominator
    # Scale both sides by f to keep even monthly coupon amounts exact.
    target = dirty * freq
    times = []
    for i, payment in enumerate(dates):
        if basis == "ACT/ACT":
            periods = i + Fraction((dates[0] - settle).days, days)
        else:
            periods = year_fraction(settle, payment, basis, days, frequency) * frequency
        if periods <= 0:
            raise ValueError("剩余折现期须为正")
        times.append(periods)

    def cashflows(index, redemption):
        # Write t = j/m before Decimal conversion, separately for maturity and call.
        periods = times[:index + 1] if rate else [times[index]]
        m = lcm(*(t.denominator for t in periods))
        terms = [(int(t * m), rate) for t in periods[:-1]]
        terms.append((int(periods[-1] * m), rate + redemption * freq))
        return [(D(j) / m, cash) for j, cash in terms], (m, terms)

    def yield_and_factor(flows, grid, redemption):
        if len(flows) == 1 and flows[0][0] == 1:
            root = Fraction(flows[0][1] * elapsed.denominator) / Fraction(dirty_num * freq)
        elif dirty == redemption and all(t == i for i, (t, _) in enumerate(flows, 1)):
            # Regular full periods at par, for maturity and call alike.
            root = 1 + Fraction(rate) / Fraction(redemption * freq)
        else:
            q = solve(flows, target)
            root = verified_factor(q, grid, dirty_num * freq, elapsed.denominator)
            if root is None:
                annual = (q - 1) * freq
                guard.check(annual)
                return annual, q, None
        factor = root ** grid[0]
        a, b = factor.numerator, factor.denominator
        return (a - b) * freq / b, D(a) / b, root

    flows, grid = cashflows(len(times) - 1, D(100))
    # At the q giving a zero shocked factor, 1/q is exactly 50*f.
    inverse_cutoff = -freq / (BP * min(SHOCKS))
    boundary = sum(cash * inverse_cutoff ** t for t, cash in flows)
    if target >= boundary:
        raise ValueError("冲击后复利因子须为正")

    ytc = None
    if "call" in row:
        call = row["call"]
        fields(call, "date price")
        when = day(call["date"])
        redemption = number(call["price"], "call.price", positive=True)
        if when not in dates[:-1]:
            raise ValueError("赎回须为结算后、到期前的付息日")
        index = dates.index(when)
        call_flows, call_grid = cashflows(index, redemption)
        ytc = yield_and_factor(call_flows, call_grid, redemption)[0]

    ytm, q, root = yield_and_factor(flows, grid, D(100))
    mv_num, mv_den = dirty_num * face, D(100 * elapsed.denominator)
    mv = mv_num / mv_den
    m = grid[0]
    factor = root**m if root is not None else None
    numerical = set()
    if factor is not None:
        # Both moments and price have the same denominator, which cancels.
        pv, _, first, second = polynomial(grid, root, moments=True)
        a, b = D(factor.numerator), D(factor.denominator)
        with localcontext() as ctx:
            ctx.prec += pv.adjusted() + 2 * max(a.adjusted(), b.adjusted())
            risk = dict(macaulay_duration=(first, m * freq * pv),
                        modified_duration=(first * b, m * freq * a * pv),
                        convexity=(second * b**2, (m * freq * a)**2 * pv))
    elif len(flows) == 1:
        # Keep the exact period through weighting even without a certified root.
        numerical.add("modified_duration")
        u, v = times[-1].numerator, times[-1].denominator
        cash = flows[0][1]
        inverse = (target / cash) ** (D(v) / u)
        # 1/q² can be rational even when 1/q is irrational. Reduce the
        # exponent first and keep the exact ratio through portfolio weighting.
        ratio = Fraction(dirty_num * freq) / Fraction(cash * elapsed.denominator)
        exponent = Fraction(2 * v, u)
        base = grid_root(ratio, exponent.denominator)
        if base is not None:
            square = base ** exponent.numerator
            convexity = (D(u * (u + v) * square.numerator),
                         D((v * frequency)**2 * square.denominator))
        else:
            numerical.add("convexity")
            square = (target / cash) ** (D(2 * v) / u)
            convexity = (u * (u + v) * square, (v * freq)**2)
        risk = dict(macaulay_duration=(D(u), v * freq),
                    modified_duration=(u * inverse, v * freq),
                    convexity=convexity)
    else:
        first = second = ZERO
        for t, cash in flows:
            pv = cash / q ** t
            first += t * pv
            second += t * (t + 1) * pv
        mac = first / (freq * target)
        mod = mac / q
        convexity = second / (target * (freq * q) ** 2)
        risk = dict(macaulay_duration=(mac, D(1)), modified_duration=(mod, D(1)),
                    convexity=(convexity, D(1)))
        numerical.update(risk)
    for shift in SHOCKS:
        shifted = factor + Fraction(shift, 10000 * frequency) if factor is not None else None
        shifted_root = grid_root(shifted, m) if shifted is not None else None
        if shifted_root is not None:
            total, den, _, _ = polynomial(grid, shifted_root)
        else:
            guard.shifts.add(shift)
            shifted_q = (D(shifted.numerator) / shifted.denominator if shifted is not None
                         else q + BP * shift / freq)
            total, den = price(flows, shifted_q), D(1)
        # Keep face scaling exact even when the per-unit price is numerical.
        with localcontext() as ctx:
            ctx.prec += max(len(total.as_tuple().digits), len(den.as_tuple().digits))
            stressed[shift].append((total * face, den * freq * 100))
    precision = getcontext().prec
    metrics = {k: quotient(n, d, precision) for k, (n, d) in risk.items()}
    with localcontext() as ctx:
        ctx.prec += max(x.adjusted() for pair in risk.values() for x in pair)
        weighted = {k: (n * mv_num, d * mv_den) for k, (n, d) in risk.items()}
        n, d = weighted["modified_duration"]
        dv01 = quotient(n * BP, d, precision)
    if numerical:
        guard.risks.update(numerical)
        guard.risks.add("dv01")
        for field in numerical:
            guard.check(metrics[field])
        guard.check(dv01)
    return dict(id=row["id"], frequency=frequency, previous_coupon=prev.isoformat(),
                next_coupon=dates[0].isoformat(), clean_price=clean, accrued_interest=accrued,
                dirty_price=dirty, ytm=ytm, ytc=ytc, market_value=mv,
                dv01=dv01, **metrics), weighted, (mv_num, mv_den)


def calculate(data):
    # A barely positive shocked factor can turn a small input into a market
    # value with hundreds of integer digits. Re-solve before rounding it.
    precision = 100
    while True:
        guard = RoundingGuard(precision)
        report = _calculate(data, guard)
        required = report["shocks"][0]["market_value"].adjusted() + 64
        if guard.retry:
            # Rebuild from the inputs. Re-dividing a rounded price cannot
            # recover a deeply discounted final payment lost in the solve.
            if precision >= MAX_PRECISION:
                raise ValueError("数值精度不足以确定舍入方向")
            required = max(required, min(2 * precision, MAX_PRECISION))
        if required <= precision:
            return report
        precision = required


def _calculate(data, guard):
    precision = guard.precision
    with localcontext() as ctx:
        ctx.prec = precision
        ctx.rounding = ROUND_HALF_UP
        fields(data, "settlement bonds", "limits")
        settle = day(data["settlement"])
        limits = data.get("limits", {})
        fields(limits, "", "max_modified_duration max_loss_pct")
        duration = number(limits.get("max_modified_duration", 5), "max_modified_duration")
        loss = number(limits.get("max_loss_pct", 8), "max_loss_pct")
        if loss > 100:
            raise ValueError("损失上限不能超过 100%")
        rows = data["bonds"]
        if not isinstance(rows, list) or not 1 <= len(rows) <= 100:
            raise ValueError("须提供 1 至 100 只债券")
        ids = set()
        stressed = {shift: [] for shift in SHOCKS}
        weighted = {k: [] for k in ("macaulay_duration", "modified_duration", "convexity")}
        values = []
        bonds = []
        for row in rows:
            key = row.get("id") if isinstance(row, dict) else None
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", key):
                raise ValueError("债券 ID 无效")
            if key in ids:
                raise ValueError("债券 ID 重复")
            ids.add(key)
            holding, contributions, value = bond(row, settle, stressed, guard)
            bonds.append(holding)
            values.append(value)
            for field, pair in contributions.items():
                weighted[field].append(pair)
        # Reserve the full denominator product plus room for the numerator,
        # total market value and subtraction, through the final division.
        ctx.prec = 3 * precision + sum(len(d.as_tuple().digits) for _, d in values) + max(
            sum(len(d.as_tuple().digits) for _, d in terms)
            for terms in (*weighted.values(), *stressed.values()))
        ctx.Emax = max(ctx.Emax, ctx.prec)
        total_num, total_den = sum_ratios(values)
        portfolio = dict(market_value=quotient(total_num, total_den, precision))
        for field, terms in weighted.items():
            n, d = sum_ratios(terms)
            portfolio[field] = quotient(n * total_den, d * total_num, precision)
            if field == "modified_duration":
                portfolio["dv01"] = quotient(n * BP, d, precision)
        for field in guard.risks:
            guard.check(portfolio[field])
        alerts = []
        if rounded(portfolio["modified_duration"]) > duration:
            alerts.append(dict(level="CRITICAL", code="DURATION_LIMIT", shock_bps=None))
        shocks = []
        for shift, terms in stressed.items():
            n, d = sum_ratios(terms)
            value = quotient(n, d, precision)
            delta = n * total_den - d * total_num
            pnl = quotient(delta, d * total_den, precision)
            loss_pct = max(ZERO, quotient(-delta * 100, d * total_num, precision))
            if shift in guard.shifts:
                guard.check(value)
                guard.check(pnl, portfolio["market_value"].adjusted())
                guard.check(loss_pct)
            shocks.append(dict(shock_bps=shift, market_value=value, pnl=pnl, loss_pct=loss_pct))
            if rounded(loss_pct) > loss:
                alerts.append(dict(level="CRITICAL", code="LOSS_LIMIT", shock_bps=shift))
        return dict(title=TITLE, disclaimer=NOTICE, policy=POLICY, settlement=data["settlement"],
                    limits=dict(max_modified_duration=duration, max_loss_pct=loss),
                    bonds=bonds, portfolio=portfolio, shocks=shocks, alerts=alerts)


def render_markdown(report):
    r = json.loads(json.dumps(report, default=fmt))
    for b in r["bonds"]:
        if "_" in b["id"]:
            b["id"] = f"`{b['id']}`"
    p, limits = r["portfolio"], r["limits"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"结算日 {r['settlement']}，金额单位为元，价格按百元面值。",
             f"限额（{POLICY}）组合修正久期 {limits['max_modified_duration']} 年，"
             f"损失率 {limits['max_loss_pct']}%。", "", "## 持仓与收益率", "",
             "|编号|年频次|上次付息|下次付息|净价|应计利息|全价|YTM（小数）|YTC（小数）|",
             "|---|---:|---|---|---:|---:|---:|---:|---:|"]
    for b in r["bonds"]:
        lines.append("|{id}|{frequency}|{previous_coupon}|{next_coupon}|{clean_price}|"
                     "{accrued_interest}|{dirty_price}|{ytm}|".format(**b) + (b["ytc"] or "—") + "|")
    lines += ["", "## 到期口径风险", "", "|编号|市值|麦考利久期（年）|修正久期（年）|DV01|凸度（年²）|",
              "|---|---:|---:|---:|---:|---:|"]
    for b in r["bonds"] + [dict(id="【组合合计】", **p)]:
        lines.append("|{id}|{market_value}|{macaulay_duration}|{modified_duration}|"
                     "{dv01}|{convexity}|".format(**b))
    lines += ["", "## 平行冲击", "", "|基点|市值|损益|损失率（%）|", "|---:|---:|---:|---:|"]
    lines.extend("|{shock_bps}|{market_value}|{pnl}|{loss_pct}|".format(**s) for s in r["shocks"])
    lines += ["", "## 风险提示", ""]
    for a in r["alerts"]:
        reason = "组合修正久期超限" if a["shock_bps"] is None else f"{a['shock_bps']} 基点损失超限"
        lines.append(f"- **CRITICAL** {a['code']} {reason}")
    return "\n".join(lines if r["alerts"] else lines + ["未超限。"])


def build_demo_data():
    return dict(settlement="2026-04-15", bonds=[
        dict(id="债甲", face_value=8000000, clean_price="98.6", coupon_pct="3.2",
             frequency=2, maturity="2036-01-31", day_count="ACT/ACT",
             call=dict(date="2031-01-31", price=101)),
        dict(id="债乙", face_value=2000000, clean_price=100, coupon_pct=2,
             frequency=1, maturity="2028-04-15", day_count="ACT/365")])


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
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, default=fmt, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
