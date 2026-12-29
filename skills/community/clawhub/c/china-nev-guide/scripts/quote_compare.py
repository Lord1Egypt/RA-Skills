"""Compare two itemized offers from an explicit cash-flow schedule."""

import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re

from facts import parse_date, q2


def amount(value):
    result = Decimal(str(value))
    if not result.is_finite() or result < 0 or result != q2(result):
        raise ValueError("金额须为非负、精确到分")
    return result


def _delivery_conflict(rows, buckets, monthly):
    """Ordered repayments must agree on the single day the car is delivered."""
    positions = {"paid_before": 0, "today": 1, "future": 2}
    last = -1
    delivery = None
    month = 0
    known = {}
    for (_, count, day, separate, due_month), bucket in zip(rows, buckets):
        if monthly:
            if not separate:
                month += count
            when = due_month if separate else month
            if type(when) is not int:
                when = None  # The separate balloon check reports its missing month.
        else:
            when = parse_date(day) if day else None
        if bucket == "delivery_timing_unknown":
            continue
        position = positions[bucket]
        if position < last:
            return True
        last = position
        if when is not None and known.setdefault(when, bucket) != bucket:
            return True
        if bucket == "today":
            if count > 1 or (delivery is not None and when is not None and delivery != when):
                return True
            if when is not None:
                delivery = when
    return False


def _dated_conflicts(lines, invalid_schedule):
    """A delivery can happen on just one day. Compare dated outflows, not line order."""
    order = {"paid_before": 0, "today": 1, "future": 2}
    dated = []
    for index, row in enumerate(lines):
        if row["bucket"] in order and row.get("date"):
            dated.append((index, parse_date(row["date"]), order[row["bucket"]],
                          row.get("loan_repayment", False)))
    # Validate dated non-loan entries first. A contradictory pair is not an
    # anchor for moving any other, unrelated scheduled payments.
    anchors = [(i, d, b) for i, d, b, loan in dated if not loan]
    def bounds(events):
        ranges = {}
        for i, day, bucket in events:
            lo, hi = ranges.get(bucket, (day, day))
            ranges[bucket] = min(lo, day), max(hi, day)
        return ranges

    def clashes(day, bucket, ranges):
        return any((other < bucket and high >= day) or (other > bucket and low <= day)
                   or (other == bucket == 1 and (low != day or high != day))
                   for other, (low, high) in ranges.items())

    all_bounds = bounds(anchors)
    inconsistent = {i for i, d, b in anchors if clashes(d, b, all_bounds)}
    fixed = bounds(row for row in anchors if row[0] not in inconsistent)
    if invalid_schedule:
        loans = {i for i, line in enumerate(lines) if line.get("loan_repayment")}
    else:
        loans = {i for i, d, b, loan in dated if loan and clashes(d, b, fixed)}
    return inconsistent, loans


def summarize(quote):
    unquoted = quote["unquoted"]
    if not isinstance(unquoted, list) or any(not isinstance(item, str) or not item.strip() for item in unquoted):
        raise ValueError("待报价须列为项目名称清单，确认无待报价项目时填空清单")
    totals = dict.fromkeys(("paid_before", "today", "future", "delivery_timing_unknown", "received_rebate",
                            "pending_rebate", "received_trade_in", "pending_trade_in"), Decimal(0))
    lines = quote["lines"]
    if not isinstance(lines, list):
        raise ValueError("付款及补贴须以清单提供")
    line_ids = set()
    marked_repayments = None
    balloon_total = Decimal(0)
    repayments = []
    repayment_buckets = []
    roles = set()
    paid_buckets = set()
    for item in lines:
        if "id" in item:
            line_id = item["id"]
            if not isinstance(line_id, str) or not line_id.strip():
                raise ValueError("流水编号须为非空文本")
            line_id = line_id.strip()
            if line_id in line_ids:
                raise ValueError(f"重复流水编号：{line_id}，请核对该笔是否已计入")
            line_ids.add(line_id)
        bucket = item["bucket"]
        if bucket not in totals:
            raise ValueError(f"未定义的现金流类别：{bucket}")
        count = item.get("count", 1)
        if type(count) is not int or count < 1:
            raise ValueError("笔数须为正整数")
        line_total = amount(item["amount"]) * count
        is_repayment = item.get("loan_repayment", False)
        balloon = item.get("balloon", False)
        if type(is_repayment) is not bool or type(balloon) is not bool:
            raise ValueError("贷款还款与独立尾款标记必须为 true 或 false")
        if balloon and not is_repayment:
            raise ValueError("独立贷款尾款须同时标记 loan_repayment")
        role = item.get("role")
        if role in ("purchase", "down_payment"):
            if is_repayment or bucket not in ("paid_before", "today", "delivery_timing_unknown"):
                raise ValueError("车款或首付须标记在实际支付的非还款行")
            if role == "down_payment" or line_total:
                roles.add(role)
        paid_buckets.add(bucket)
        if is_repayment:
            if bucket not in (
                "paid_before", "today", "future", "delivery_timing_unknown"
            ):
                raise ValueError("贷款还款标记仅适用于付款行")
            marked_repayments = (marked_repayments or Decimal(0)) + line_total
            if balloon:
                balloon_total += line_total
            repayments.append((amount(item["amount"]), count, item.get("date"), balloon, item.get("due_month")))
            repayment_buckets.append(bucket)
        totals[bucket] += line_total
    internal = _delivery_conflict(repayments, repayment_buckets, quote.get("repayment_timing") == "monthly")
    inconsistent, loans = _dated_conflicts(lines, internal)
    moved = inconsistent | loans
    conflict = bool(moved)
    if conflict:
        paid_buckets = {row["bucket"] for i, row in enumerate(lines) if i not in moved}
        for i in moved:
            line = lines[i]
            total = amount(line["amount"]) * line.get("count", 1)
            totals[line["bucket"]] -= total
            totals["delivery_timing_unknown"] += total
        paid_buckets.add("delivery_timing_unknown")
    gross = sum(totals[key] for key in ("paid_before", "today", "future", "delivery_timing_unknown"))
    if gross == 0 and not unquoted:
        raise ValueError("缺少购车付款金额，未确认的费用请列为待报价")
    net_received = gross - totals["received_rebate"] - totals["received_trade_in"]
    return {
        **totals,
        "gross": gross,
        "marked_repayments": marked_repayments,
        "repayments": repayments,
        "delivery_conflict": conflict,
        "payment_conflicts": sorted(i + 1 for i in inconsistent),
        "loan_conflicts": sorted(i + 1 for i in loans),
        "balloon_total": balloon_total,
        "roles": roles,
        "paid_buckets": paid_buckets,
        "net_received": net_received,
        "net_if_pending_arrives": net_received - totals["pending_rebate"] - totals["pending_trade_in"],
        "unquoted": unquoted,
    }


def conditional_difference(cash, credit):
    """Compare both offers under the same all-pending-rebates-arrive assumption."""
    return credit["net_if_pending_arrives"] - cash["net_if_pending_arrives"]


def effective_annual_rate(net_proceeds, monthly_payments=None, *, disbursement_date=None,
                          dated_payments=None):
    """Estimate a compounded annual rate from one complete payment schedule."""
    principal = amount(net_proceeds)
    if principal <= 0:
        raise ValueError("年化试算需要正数净放款额")
    if dated_payments is not None or disbursement_date is not None:
        if monthly_payments is not None or not isinstance(dated_payments, list) or not dated_payments:
            raise ValueError("实际日期试算需要放款日和完整付款清单，请只选一种还款表")
        if any(not isinstance(row, dict) or type(row.get("balloon", False)) is not bool
               or type(row.get("count", 1)) is not int or row.get("count", 1) != 1 for row in dated_payments):
            raise ValueError("实际日期还款表须逐笔列出，独立尾款标记必须为布尔值")
        start = parse_date(disbursement_date)
        schedule = [
            ((parse_date(item["date"]) - start).days, amount(item["amount"]))
            for item in dated_payments
        ]
        if any(days <= 0 for days, _ in schedule):
            raise ValueError("还款须晚于放款日，放款日贷款费用应从净放款额扣除")
        periods_per_year = 365
    else:
        if not isinstance(monthly_payments, list) or not monthly_payments:
            raise ValueError("年化试算需要按月排列的完整还款表")
        schedule = [(month, amount(payment)) for month, payment in enumerate(monthly_payments, 1)]
        periods_per_year = 12

    total = sum(payment for _, payment in schedule)
    if total == 0:
        raise ValueError("年化试算至少需要一笔正数还款")
    if total == principal:
        return Decimal(0)

    def discounted_value(discount):
        return sum(payment * discount ** period for period, payment in schedule)

    low, high = Decimal(0), Decimal(1)
    while discounted_value(high) < principal:
        high *= 2
    for _ in range(100):
        midpoint = (low + high) / 2
        if discounted_value(midpoint) < principal:
            low = midpoint
        else:
            high = midpoint
    discount = (low + high) / 2
    if not discount:
        raise ValueError("现金流超出年化试算范围")
    return discount ** -periods_per_year - 1


def _repayment_check(credit, summary, estimate):
    """Match payments in contract order; a total alone does not specify a schedule."""
    rows = summary["repayments"]
    if not rows:
        return "分期逐期还款尚未标记"
    if credit.get("balloon") is None:
        return "独立尾款是否另付待核"
    if amount(credit["balloon"]) != summary["balloon_total"]:
        return "独立尾款与单列还款不一致"
    monthly = credit.get("repayment_timing") == "monthly"
    if credit.get("repayment_timing") not in (None, "dated", "monthly"):
        raise ValueError("repayment_timing 须为 monthly 或 dated")
    if monthly:
        for index, (_, count, day, separate, month) in enumerate(rows):
            if day is not None or (not separate and month is not None):
                return "指定还款日须按实际日期逐笔核对"
            if separate:
                if estimate:
                    return "单列尾款与年化表须按实际日期逐笔核对"
                if (type(month) is not int or month < 1 or count != 1 or index != len(rows) - 1
                        or month != sum(row[1] for row in rows[:-1])):
                    return "独立尾款与最后一期的付款时间待核"
    else:
        if any(not day or count != 1 or month is not None for _, count, day, _, month in rows):
            return "还款日期待核，逐笔填写日期或确认放款后每满一个月还款"
        dates = [parse_date(row[2]) for row in rows]
        if dates != sorted(dates):
            return "报价的还款日期顺序有误"
        if credit.get("disbursement_date") and dates[0] <= parse_date(credit["disbursement_date"]):
            return "报价还款日期未晚于放款日"
    if not estimate:
        return None
    if (credit.get("disbursement_date") and estimate.get("disbursement_date")
            and credit["disbursement_date"] != estimate["disbursement_date"]):
        return "两份放款日不一致"
    dated = estimate.get("dated_payments")
    if monthly != (dated is None):
        return "报价和还款表的还款日期口径不同"
    plan = estimate["monthly_payments"] if monthly else dated
    if sum(row[1] for row in rows) != len(plan):
        return "贷款还款笔数与报价不一致"
    index = 0
    for value, count, day, separate, _ in rows:
        for _ in range(count):
            payment = plan[index]
            index += 1
            if value != amount(payment if monthly else payment["amount"]):
                return f"第{index}笔还款金额与报价不一致"
            if not monthly:
                if day != payment["date"]:
                    return f"第{index}笔还款日期与报价不一致"
                if separate != payment.get("balloon", False):
                    return f"第{index}笔独立尾款标记与报价不一致"
    return None


def _audit(credit, summary, estimate):
    """Keep the loan's own annual estimate separate from reconciliation with the quote."""
    reasons = []
    if summary["loan_conflicts"]:
        lines = "、".join(map(str, summary["loan_conflicts"]))
        reasons.append(f"还款与提车日的先后矛盾，分期清单第{lines}行还款时间待核，核对提车日和扣款日后再分配")
    # Count contractual installments on each side, even for exact dates and
    # when both tables omit the same payment but still cover the net proceeds.
    term = credit.get("term_months")
    if "term_months" in credit:
        if type(term) is not int or term < 1:
            raise ValueError("合同月供期数须为正整数")
        count = sum(row[1] for row in summary["repayments"] if not row[3])
        if term != count:
            reasons.append(f"已列月供笔数与合同期数不一致（报价 {count} 期，合同 {term} 期），独立尾款另计")
    else:
        reasons.append("合同期数待核，请独立核实约定的正常还款期数，不能用已列笔数或免息期代替")
    proceeds = credit.get("net_proceeds")
    if proceeds is not None and amount(proceeds) <= 0:
        raise ValueError("分期净放款须为正数")
    loan_total = rate = basis = None
    if estimate is not None:
        if not isinstance(estimate, dict):
            raise ValueError("贷款年化试算须为对象")
        if proceeds is None:
            proceeds = estimate.get("net_proceeds")
        elif estimate.get("net_proceeds") is not None and amount(proceeds) != amount(estimate["net_proceeds"]):
            reasons.append("净放款与报价不一致")
        dated = estimate.get("dated_payments")
        monthly = estimate.get("monthly_payments")
        if dated is not None and monthly is not None:
            raise ValueError("请只选一种还款表")
        if dated is not None and (not isinstance(dated, list) or any(not isinstance(row, dict) for row in dated)):
            raise ValueError("实际日期还款表须逐笔列出日期和金额")
        if (estimate.get("net_proceeds") is None or not (dated or monthly)
                or (dated and (not estimate.get("disbursement_date")
                               or any(not row.get("date") or row.get("amount") is None for row in dated)))
                or (monthly and any(payment is None for payment in monthly))):
            reasons.append("还款表缺净放款、放款日或逐期金额与日期，年化待核")
            estimate = None
        else:
            rate = effective_annual_rate(**estimate)
            if dated is not None:
                basis = "实际日期，按 365 天折算"
                loan_total = sum(amount(row["amount"]) for row in dated)
                installments = sum(not row.get("balloon", False) for row in dated)
            else:
                basis = "放款后每满一个月还款"
                loan_total = sum(amount(payment) for payment in monthly)
                installments = len(monthly)
            if term is not None and installments != term:
                rate = None
                reasons.append(f"还款表月供笔数与合同期数不一致（表内 {installments} 期，合同 {term} 期），年化待核")
    if proceeds is None:
        reasons.append("净放款待核")
    schedule_issue = _repayment_check(credit, summary, estimate)
    if schedule_issue:
        reasons.append(schedule_issue)
    # An unmarked future subtotal can reveal a gap but cannot prove a match.
    marked = summary["marked_repayments"]
    quoted = summary["future"] if marked is None else marked
    # Even identical schedules can omit an installment. A rebate or an unrelated
    # payment is not evidence that the lender waived part of the principal.
    quote_gap = amount(proceeds) - marked if proceeds is not None and marked is not None else 0
    plan_gap = amount(estimate["net_proceeds"]) - loan_total if loan_total is not None else 0
    if quote_gap > 0:
        reasons.append(f"报价已标记还款合计比净放款少 ￥{quote_gap:,.2f}")
    if plan_gap > 0:
        if plan_gap != quote_gap or loan_total != marked:
            reasons.append(f"还款表合计比净放款少 ￥{plan_gap:,.2f}")
        rate = None
        reasons.append("还款表的缺口未解释，年化待核")
    if quote_gap > 0 or plan_gap > 0:
        reasons.append("请核对是否漏期、漏列独立尾款或有贷款方书面确认的本金减免，核实前仅比较已知小计")
    if loan_total is not None and loan_total != quoted:
        reasons.insert(0, "贷款还款与报价不一致，仅比较已知小计")
    return dict(rate=rate, basis=basis, loan_total=loan_total, quoted=quoted, reasons=reasons)


def _evaluate(cash, credit, same_configuration=False, loan_rate_estimate=None):
    if type(same_configuration) is not bool:
        raise ValueError("same_configuration 须为 true 或 false")
    a, b = summarize(cash), summarize(credit)
    difference = b["net_received"] - a["net_received"]
    audit = _audit(credit, b, loan_rate_estimate)
    issues = list(audit["reasons"])
    for name, result in (("全款", a), ("分期", b)):
        if result["payment_conflicts"]:
            indexes = "、".join(map(str, result["payment_conflicts"]))
            issues.append(f"{name}实付日期与提车日分栏矛盾，第{indexes}行付款时点待核，不能据此确定当天应备金额")
    if a["unquoted"] or b["unquoted"]:
        issues.append("存在待报价金额，仅比较已知小计")
    if not same_configuration:
        issues.append("配置不同或尚未确认一致，不能判断付款方式哪个更省")
    if "purchase" not in a["roles"]:
        issues.append("全款车款待核")
    if "down_payment" not in b["roles"]:
        issues.append("首付余款待核，确认零首付请明确填零")
    if a["repayments"] or "down_payment" in a["roles"] or "purchase" in b["roles"]:
        issues.append("全款与分期的车款或还款归属待核")
    if issues:
        verdict = "。".join(issues)
    else:
        verdict = ("现金已核净支出较低" if difference > 0 else
                   "分期已核净支出较低" if difference < 0 else "已核净支出相同")
    audit["comparable"] = not issues
    return (a, b, difference, verdict), audit


def compare(cash, credit, *, same_configuration=False, loan_rate_estimate=None):
    """Use the same guards for the Python API and CLI."""
    return _evaluate(cash, credit, same_configuration, loan_rate_estimate)[0]


PLAIN_YUAN = r"(?:0|[1-9][0-9]*)(?:\.[0-9]{1,2})?"
SUBTOTAL_ONLY = "表内笔数不能证明合同期数。约定未核清前只报已列小计，全期支出和实际节省待核。"
CONTEXT_RULE = "定金、费用、补贴按买家最新说明逐项保留，明确没有的记零，已含款不重复计，未说才待核。"
BALLOON_RULE = "独立尾款按已知条件另计一次，明确无另付则计零，未说明才待核。"


def check_installments(term, listed, repayments, net):
    """Screen a single schedule without assigning a value to any unlisted payment."""
    if not re.fullmatch(r"\?|[1-9][0-9]*", term) or not re.fullmatch(r"0|[1-9][0-9]*", listed):
        raise ValueError("合同期数须为正整数，未核实填 ?，已列正常期数须为非负整数")
    if not all(re.fullmatch(PLAIN_YUAN, x) for x in (repayments, net)):
        raise ValueError("请用元填写非负金额，最多两位小数，不加千分位或单位")
    total, proceeds = amount(repayments), amount(net)
    if not proceeds:
        raise ValueError("净放款须为正数")
    if term == "?":
        counts = f"正常还款已列{listed}期，合同期数待核，无法判断是否漏期或缺几期"
    else:
        count_gap = int(listed) - int(term)
        relation = ("期数一致" if not count_gap else
                    f"{'少' if count_gap < 0 else '多'}列{abs(count_gap)}期")
        counts = f"正常还款合同{term}期，已列{listed}期，{relation}"
    delta = total - proceeds
    amounts = ("与净放款相等" if not delta else
               f"{'低' if delta < 0 else '高'}于净放款{abs(delta):,.2f}元")
    notice = SUBTOTAL_ONLY if term == "?" else "仅核对已列数据，全期支出和付款优劣待核。"
    return (
        f"{notice}\n"
        f"{counts}。{BALLOON_RULE}独立尾款不增加期数。\n"
        f"已列还款小计{total:,.2f}元，净放款{proceeds:,.2f}元，{amounts}。\n"
        "不能据此确定未列期款的金额或差额原因。请对照合同和完整还款表核实未明确的日期、金额及费用。"
        f"{CONTEXT_RULE}"
    )


def _payment_runs(spec):
    """Return cumulative endpoints and exact cents, without expanding repeated payments."""
    runs = []
    count = total = 0
    for part in spec.split(","):
        match = re.fullmatch(rf"([1-9][0-9]*)\*({PLAIN_YUAN})", part)
        if not match:
            raise ValueError("每段填正整数笔数*单笔元数，金额最多两位小数。段间用英文逗号，金额不加千分位。")
        size, cents = int(match[1]), int(amount(match[2]) * 100)
        count += size
        total += size * cents
        runs.append((count, cents))
    return runs, total


def yuan(cents):
    return f"{cents // 100:,}.{cents % 100:02d}元"


LISTED_SCOPE = "本次报价范围。"
DELTA_CHECK = "差额复核。"


def cash_flow_check(day_delta, later):
    """Both signed differences use the same cash quote. All amounts are integer cents."""
    listed_delta = day_delta + later

    def describe(delta):
        if delta == 0:
            return "差额为零"
        return ("多付" if delta > 0 else "少付") + yuan(abs(delta))

    if day_delta == listed_delta == 0:
        relation = "两项差额均为零"
    elif day_delta == 0:
        relation = "提车差额为零"
    elif listed_delta == 0:
        relation = "已列差额为零"
    elif day_delta < 0 < listed_delta:
        relation = "提车少付，已列小计反而多付"
    else:
        relation = "两项均少付" if listed_delta < 0 else "两项均多付"
    gap = "相差0.00元" if not listed_delta else ("多" if listed_delta > 0 else "少") + yuan(abs(listed_delta))
    return (f"{DELTA_CHECK}以全款提车实付为基准，分期提车{describe(day_delta)}，"
            f"后续已列{yuan(later)}，分期已列小计比全款{gap}。{relation}。"
            "按实际付款核算，不拆出已含费用重新比较。")



ADJUSTMENTS = {"paid_before": "此前已付", "received_rebate": "已到账返款", "pending_rebate": "待到账返款"}


def _adjusted_cost(pairs, upfront, today, repayments, details, confirmed):
    """Compare known outflows, then received funds, then a separate hypothetical."""
    def signed(value):
        return ("-" if value < 0 else "") + yuan(abs(value))

    def difference(value, payment=False):
        if value == 0:
            return "相差" + yuan(0)
        return ("多" if value > 0 else "少") + ("付" if payment else "") + yuan(abs(value))

    names = ("全款", "分期")
    deltas = {}
    inputs = []
    unknown = False
    for key, label in ADJUSTMENTS.items():
        pair = pairs[key]
        if pair is not None and (not isinstance(pair, (tuple, list)) or len(pair) != 2):
            raise ValueError(f"{label}请分别填写全款、分期两个金额")
        values = [0, 0]
        for i, value in enumerate(pair if pair is not None else ("?", "?")):
            if value == "?":
                unknown = True
                if pair is not None:
                    inputs.append(f"{names[i]}{label}待核。")
                continue
            if not isinstance(value, str) or not re.fullmatch(PLAIN_YUAN, value):
                raise ValueError(f"{label}请用非负元数，未知填 ?")
            values[i] = int(amount(value) * 100)
            if key == "paid_before" or values[i]:
                inputs.append(f"{names[i]}{label}{yuan(values[i])}。")
        deltas[key] = values

    gross = [upfront + deltas["paid_before"][0], today + repayments + deltas["paid_before"][1]]
    # Do not turn an omitted rebate into a confirmed zero or a net-price claim.
    received = pairs["received_rebate"]
    show_net = (any(deltas["received_rebate"]) or any(deltas["pending_rebate"])
                or (received is not None and "?" in received and any(x != "?" for x in received)))
    net = [gross[i] - deltas["received_rebate"][i] for i in range(2)]
    pending = [net[i] - deltas["pending_rebate"][i] for i in range(2)]
    head = (f"提车日分期{difference(today - upfront, True)}。"
            f"相对全款，分期已列支出{difference(gross[1] - gross[0])}。")
    if show_net:
        head += f"分期已列净支出{difference(net[1] - net[0])}。"
    lines = [head, f"全款提车日实付{yuan(upfront)}。", *details, "".join(inputs)]
    def delta_line(label, amounts):
        # Always compare the two subtotals in the same order, including when
        # a rebate on the cash side narrows or reverses the difference.
        lines.append(f"{label}，分期减全款：{signed(amounts[1])} − {signed(amounts[0])} = "
                     f"{signed(amounts[1] - amounts[0])}。")

    for i, name in enumerate(names):
        lines.append(f"{name}已列支出{yuan(gross[i])}。")
        if show_net:
            lines.append(f"只扣已到账返款，{name}已列净支出{signed(net[i])}。")
    if show_net:
        delta_line("只扣已收", net)
    else:
        lines.append("仅核已列支出。用户未提到返款时，不能推定有无返款，不另报净额。")
    if any(deltas["pending_rebate"]):
        lines.append(f"仅假设所列待到账款全部到账后，全款{signed(pending[0])}，分期{signed(pending[1])}，"
                     f"分期已列净支出{difference(pending[1] - pending[0])}。未到账款未冲减当前支出。")
        delta_line("仅假设全部到账", pending)
    if unknown:
        lines.append("未传入或填问号的收付不在小计内，不代表已确认没有。")
    lines.append("同车同配已确认。" if confirmed else "同车同配待核。")
    lines.append(CONTEXT_RULE + SUBTOTAL_ONLY + "仅汇总所列项目。核对未说明的净放款、费用和合同扣款安排。")
    lines.append(DELTA_CHECK + head + "定金与提车日余款各计一次，已抵车价的优惠不当作另到账返款。实付包含已付服务费，不能去掉费用另报实付差额。")
    return "\n".join(lines)


def listed_cost(delivery, payments, balloon, cash=None, *, same_configuration=False,
                paid_before=None, received_rebate=None, pending_rebate=None):
    """Count each listed outflow once. The schedule excludes sums already paid at delivery."""
    if type(same_configuration) is not bool or (same_configuration and cash is None):
        raise ValueError("确认同配仅适用于有全款对照的两份报价")

    def cents(value):
        if not re.fullmatch(PLAIN_YUAN, value):
            raise ValueError("请用元填写非负金额，最多两位小数，不加千分位或单位")
        return int(amount(value) * 100)

    today = cents(delivery)
    runs, regular = _payment_runs(payments)
    repayments = regular
    extra = None
    if balloon == "?":
        tail = "独立尾款待核，未计入已列小计。"
    else:
        extra = cents(balloon)
        repayments += extra
        tail = f"独立尾款{yuan(extra)}，" + ("另计一次，与表内末期分列。" if extra else "无另付尾款。")
    subtotal = today + repayments
    lines = [f"分期提车日实付{yuan(today)}。",
             f"已列正常还款小计{yuan(regular)}（{runs[-1][0]}笔，含表内末笔）。",
             tail,
             f"已列还款小计{yuan(repayments)}。",
             f"分期已列支出小计{yuan(subtotal)}。"]
    pairs = dict(paid_before=paid_before, received_rebate=received_rebate, pending_rebate=pending_rebate)
    if any(pair is not None for pair in pairs.values()):
        if cash is None:
            raise ValueError("需同时提供全款提车日实付金额")
        return _adjusted_cost(pairs, cents(cash), today, repayments, lines[:-1], same_configuration)
    if cash is not None:
        upfront = cents(cash)
        lines.append(f"全款提车日实付{yuan(upfront)}。")
        for label, value in (("分期提车日实付", today), ("分期已列小计", subtotal)):
            difference = value - upfront
            if difference:
                direction = "多" if difference > 0 else "少"
                lines.append(f"{label}比全款提车日实付{direction}{yuan(abs(difference))}。")
            else:
                lines.append(f"{label}与全款提车日实付相差0.00元。")
    # Derive the opening from the same rounded rows used in the comparison.
    opening = "".join(lines[-2:]) if cash is not None else lines[-1]
    lines.insert(0, f"按已列金额，{opening}")
    pending = "合同约定期数和各笔扣款日期"
    if balloon == "?":
        pending += "、是否另付尾款及其金额"
    elif extra:
        pending += "、独立尾款的收款方和付款日期"
    note = f"仅比较所列金额。{CONTEXT_RULE}{SUBTOTAL_ONLY}首句、表头和结尾均用已列小计。"
    if cash is not None:
        note += "首句保留两种口径的数值差，不判断付款优劣。"
    scope = LISTED_SCOPE
    if cash is not None:
        scope += ("已确认同车同配，沿用该条件。" if same_configuration else
                  "两份报价是否同车同配待核。先请两店逐项对齐年款、动力、版型和选装。")
    scope += "向门店核实未说明的已含费用和另付项目，向贷款方核实未说明的净放款。明确为零或已含的项目不再追问。"
    if cash is not None:
        scope += cash_flow_check(today - upfront, repayments)
    lines.append(f"{note}下一步只问未说明项。请贷款方书面列明{pending}。{scope}")
    return "\n".join(lines)


def compare_payments(first, second):
    """Compare only the supplied ordinal payment amounts. Never align different final positions."""
    left, left_total = _payment_runs(first)
    right, right_total = _payment_runs(second)
    n, m = left[-1][0], right[-1][0]

    def difference(a, b):
        delta = ("相差0.00元" if a == b else f"表二{'多' if b > a else '少'}{yuan(abs(b - a))}")
        return f"表一{yuan(a)}，表二{yuan(b)}，{delta}。"

    lines = [SUBTOTAL_ONLY,
             f"表一已列{n}笔，合计{yuan(left_total)}。",
             f"表二已列{m}笔，合计{yuan(right_total)}。"]
    limit = 6
    gaps = []
    i = j = checked = 0
    while checked < min(n, m):
        end_a, a = left[i]
        end_b, b = right[j]
        end = min(end_a, end_b)
        if a != b:
            if not gaps:
                lines.append(f"首个金额差异在第{checked + 1}笔，" + difference(a, b))
            # A new amount need not change the gap. Merge only contiguous, equal signed gaps.
            if gaps and gaps[-1][1:] == (checked, b - a):
                gaps[-1] = (gaps[-1][0], end, b - a)
            else:
                gaps.append((checked + 1, end, b - a))
                if len(gaps) > limit:
                    break
        checked = end
        if checked == end_a:
            i += 1
        if checked == end_b:
            j += 1
    if len(gaps) > limit:
        lines.append(f"差异段仅列前{limit}段，其余请逐笔核对。")
    for start, stop, delta in gaps[:limit]:
        span = str(start) if start == stop else f"{start}至{stop}"
        lines.append(f"第{span}笔，表二每笔{'多' if delta > 0 else '少'}{yuan(abs(delta))}。")
    if n != m:
        missing = "表一" if n < m else "表二"
        lines.append(f"按所列顺序，第{min(n, m) + 1}笔起{missing}无对应记录，笔数不同，不比较末笔。")
    else:
        if not gaps:
            lines.append("按所列顺序逐笔金额相同。")
        lines.append(f"末笔（第{n}笔），" + difference(left[-1][1], right[-1][1]))
    lines.append(f"仅按表内顺序比较金额。末笔差额不能证明补偿义务。{BALLOON_RULE}{CONTEXT_RULE}"
                 "实际扣款依据待核。请贷款方书面说明执行哪份表及逐期日期，不预设任何一份生效。")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("quotes", type=Path, nargs="?")
    source.add_argument("--check-installments", nargs=4, action="append",
                        metavar=("合同期数", "已列正常期数", "已列还款总元数", "净放款元数"),
                        help="合同期数未核实填 ?。已列独立尾款计入总金额，不计入正常期数。")
    source.add_argument("--compare-payments", nargs=2, action="append", metavar=("表一", "表二"),
                        help="两表按顺序列正常还款，格式为 '笔数*单笔元数,笔数*单笔元数'。独立尾款不放入表内。")
    source.add_argument("--listed-cost", nargs="+", action="append", metavar="参数",
                        help="分期提车日实付 正常还款表 独立尾款 [全款提车日实付]。金额填元，"
                             "还款表按 '笔数*单笔元数,...' 填，排除提车实付已含款项。独立尾款未知填 ?，明确无填 0。")
    parser.add_argument("--same-configuration", action="count", default=0,
                        help="仅在明确同车同配时与有全款对照的 --listed-cost 同用")
    for key, label in ADJUSTMENTS.items():
        parser.add_argument("--" + key.replace("_", "-"), nargs=2, action="append", metavar=("全款", "分期"),
                            help=f"{label}，依次填全款、分期金额，未知填 ?。仅用于 --listed-cost 双报价")
    args = parser.parse_args()
    adjustments = {}
    for key in ADJUSTMENTS:
        values = getattr(args, key)
        if values is not None:
            if len(values) != 1 or not args.listed_cost or len(args.listed_cost[0]) != 4:
                parser.error("每种收付只能在同时传入两份提车金额的 --listed-cost 后追加一次")
            adjustments[key] = values[0]
    if args.same_configuration and (args.same_configuration != 1 or not args.listed_cost
                                    or len(args.listed_cost[0]) != 4):
        parser.error("仅在 --listed-cost 分期实付 还款表 尾款 全款实付 后附一次 --same-configuration")
    try:
        if args.listed_cost:
            if len(args.listed_cost) != 1 or len(args.listed_cost[0]) not in (3, 4):
                parser.error("请填写一组分期提车日实付、正常还款表、独立尾款，可再填全款提车日实付")
            print(listed_cost(*args.listed_cost[0], same_configuration=bool(args.same_configuration), **adjustments))
            return
        if args.check_installments:
            if len(args.check_installments) != 1:
                parser.error("每次只核对一份还款表")
            print(check_installments(*args.check_installments[0]))
            return
        if args.compare_payments:
            if len(args.compare_payments) != 1:
                parser.error("每次只比较两份还款表")
            print(compare_payments(*args.compare_payments[0]))
            return
        data = json.loads(args.quotes.read_text(encoding="utf-8"))
        (a, b, diff, verdict), audit = _evaluate(
            data["cash"], data["credit"], data.get("same_configuration", False),
            data.get("loan_rate_estimate"))
        rate, rate_basis = audit["rate"], audit["basis"]
        repayment_total, quote_repayments = audit["loan_total"], audit["quoted"]
    except (OSError, InvalidOperation, KeyError, TypeError, ValueError, AttributeError) as exc:
        parser.error(str(exc))
    labels = {"paid_before": "已付", "today": "提车当天", "future": "提车后",
              "delivery_timing_unknown": "与提车日的先后待核", "gross": "总支出", "received_rebate": "已到补贴",
              "pending_rebate": "待到补贴", "net_received": "扣已到补贴",
              "net_if_pending_arrives": "仅假设待到补贴全到账"}
    pending_label = "补贴"
    if any(row["received_trade_in"] or row["pending_trade_in"] for row in (a, b)):
        labels.update(received_trade_in="已到旧车卖价", pending_trade_in="待到旧车卖价")
        labels["net_received"] = "扣已到账补贴与旧车卖价"
        labels["net_if_pending_arrives"] = "仅假设待到账补贴与旧车卖价全到账"
        pending_label = "款项"
    for name, result in (("现金", a), ("分期", b)):
        print(name)
        for key, label in labels.items():
            if key == "delivery_timing_unknown" and not result[key]:
                continue
            if key == "today" and key not in result["paid_buckets"] and not audit["comparable"]:
                print("  提车当天金额待核")
                continue
            if key in {"paid_before", "today", "future"} and result["delivery_timing_unknown"]:
                if not result[key]:
                    print(f"  {label}金额待核")
                    continue
                label = f"{label}（已知小计）"
            elif not audit["comparable"] and key in {"paid_before", "today", "future", "gross",
                                               "net_received", "net_if_pending_arrives"}:
                label = f"{label}（已知小计）"
            print(f"  {label} ￥{result[key]:,.2f}")
        if result["unquoted"]:
            print("  待报价 " + "、".join(result["unquoted"]))
    comparison_label = ("分期报价的已标记贷款还款" if b["marked_repayments"] is not None else
                        "分期报价的提车后已列款项")
    repayment_mismatch = repayment_total is not None and repayment_total != quote_repayments
    print(f"分期减现金（已知） ￥{diff:,.2f}，{verdict}")
    if rate is not None:
        if audit["reasons"] or b["unquoted"]:
            rate_basis += "，仅按已填现金流试算，最终融资成本待核"
        print(f"按所填贷款现金流估算的复利年化：{rate:.2%}（{rate_basis}）")
        if b["unquoted"]:
            print("分期仍有款项待报价；最终融资成本须核对这些款项与贷款的关系及完整还款表。")
    if repayment_mismatch:
        repayment_gap = repayment_total - quote_repayments
        direction = "少" if repayment_gap > 0 else "多"
        rate_note = "年化仅对应所填还款表。" if rate is not None else ""
        print(f"贷款还款表合计 ￥{repayment_total:,.2f}，{comparison_label} ￥{quote_repayments:,.2f}。"
              f"报价已列金额比还款表{direction} ￥{abs(repayment_gap):,.2f}。"
              f"请核对独立尾款、贷款费用与其他款项。{rate_note}")
    if any(row["pending_rebate"] or row["pending_trade_in"] for row in (a, b)):
        conditional = conditional_difference(a, b)
        print(f"两方案的待到账{pending_label}均全额到账时，分期减现金（已知项目） ￥{conditional:,.2f}")
        if audit["comparable"] and diff:
            higher, lower = ("分期", "现金") if diff > 0 else ("现金", "分期")
            higher_quote = b if diff > 0 else a
            higher_pending = higher_quote["pending_rebate"] + higher_quote["pending_trade_in"]
            gap = abs(diff)
            if higher_pending < gap:
                print(f"{higher}已列待到账{pending_label}最多 ￥{higher_pending:,.2f}，仍差 ￥{gap - higher_pending:,.2f} 才能追平当前差额。")
            else:
                print(f"其余金额固定时，{higher}待到账{pending_label}需比{lower}多到账 ￥{gap:,.2f} 才打平")


if __name__ == "__main__":
    main()
