#!/usr/bin/env python3
"""支付网关费用、结算与拒付辅助核对。"""

import argparse
import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "支付网关（跨境卡组/第三方支付）通道费率泄漏、结算 T+N 对账与拒付率（Chargeback）红线监控器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供财务运营辅助核对，不构成最终审计结论。"
ZERO, CENT, HUNDRED = D("0"), D("0.01"), D("100")
EARLY, LIMITS = D("0.65"), (D("0.90"), D("1.00"))


def fields(row, names):
    if not isinstance(row, dict) or set(row) != set(names.split()):
        raise ValueError(f"字段必须恰为 {names}")


def rows(value, key):
    if not isinstance(value, list) or not 1 <= len(value) <= 100000:
        raise ValueError(f"{key} 需要 1 至 100000 条记录")
    return value


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch("[A-Z][A-Z0-9_-]{0,31}", value):
        raise ValueError("标识格式错误")
    return value


def unique(value, seen):
    key = identifier(value)
    if key in seen:
        raise ValueError(f"重复标识 {key}")
    seen.add(key)
    return key


def day(value):
    if not isinstance(value, str) or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def numeric(token):
    if re.fullmatch(r"-?0{1,15}(?:\.0+)?", token):
        return ZERO
    if not re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1,6})?", token):
        raise ValueError("仅接受普通十进制数，整数部分最多 15 位，非零值小数部分最多 6 位")
    return D(token)


def number(row, key, places=2, maximum=D("999999999999999.99"), signed=False):
    raw = row[key]
    if isinstance(raw, bool) or not isinstance(raw, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    n = numeric(str(raw))
    if n.as_tuple().exponent < -places or abs(n) > maximum or (n < ZERO and not signed):
        raise ValueError(f"{key} 超出范围或精度")
    return n


def fixed(n, unit=CENT):
    rounded = n.quantize(unit, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else abs(rounded), "f")


def pct(part, base):
    return fixed(part * HUNDRED / base, D("0.000001"))


def contracts(data):
    rates = {}
    for row in rows(data, "rates"):
        fields(row, "method network mdr_pct fixed cross_pct fx_pct refund_fee")
        key = identifier(row["method"]), identifier(row["network"])
        if key in rates or type(row["refund_fee"]) is not bool:
            raise ValueError("重复费率或 refund_fee 非布尔值")
        parts = [number(row, k, 6, HUNDRED) for k in ("mdr_pct", "cross_pct", "fx_pct")]
        rates[key] = (*parts, number(row, "fixed"), row["refund_fee"])
    return rates


def audit_order(row, rates, seen, alert):
    fields(row, "id method network gross refund chargeback cross_border fx fee fee_return")
    oid = unique(row["id"], seen)
    key = identifier(row["method"]), identifier(row["network"])
    if key not in rates or any(type(row[k]) is not bool for k in ("cross_border", "fx")):
        raise ValueError(f"{oid} 无匹配费率或交易标志无效")
    mdr, cross, fx, flat, refundable = rates[key]
    gross, refund, dispute, fee, credit = (
        number(row, k) for k in ("gross", "refund", "chargeback", "fee", "fee_return"))
    if not gross or refund + dispute > gross or credit > fee or (credit and not refund):
        raise ValueError(f"{oid} 订单金额或退费不合理")
    components = [gross * rate / HUNDRED for rate in
                  (mdr, cross if row["cross_border"] else ZERO, fx if row["fx"] else ZERO)]
    expected = (sum(components, flat)).quantize(CENT, rounding=ROUND_HALF_UP)
    due = (expected * refund / gross).quantize(CENT, rounding=ROUND_HALF_UP) if refundable else ZERO
    net = fee - credit
    variance = net - (expected - due)
    if fee - expected > CENT or variance > CENT:
        alert("CRITICAL", "OVERCHARGE", oid, "原扣费或净扣费高于合同约定，差额超过一分")
    if credit < due:
        alert("CRITICAL", "FEE_NOT_RETURNED", oid, "退款应返手续费未足额退回")
    result = dict(id=oid, method=key[0], network=key[1], gross=fixed(gross),
                  refund=fixed(refund), chargeback=fixed(dispute),
                  mdr=format(components[0], "f"), cross=format(components[1], "f"),
                  fx_spread=format(components[2], "f"), fixed=fixed(flat),
                  expected_fee=fixed(expected), fee=fixed(fee), expected_return=fixed(due),
                  fee_return=fixed(credit), variance=fixed(variance), effective_pct=pct(net, gross))
    return result, (gross, refund, dispute, net)


def audit_batch(row, as_of, rates, batches, orders, alert):
    fields(row, "id trade_date days hold release orders payout")
    bid = unique(row["id"], batches)
    trade = day(row["trade_date"])
    days = number(row, "days", 0, D("3650"))
    if trade > as_of:
        raise ValueError("交易日晚于核对日")
    if days > (date.max - trade).days:
        raise ValueError(f"{bid} 应结日 due_date 不能晚于 {date.max.isoformat()}")
    due = trade + timedelta(days=int(days))
    details = []
    gross = refunds = disputes = fees = ZERO
    for item in rows(row["orders"], "orders"):
        detail, (sale, refund, dispute, net) = audit_order(item, rates, orders, alert)
        details.append(detail)
        gross += sale
        refunds += refund
        disputes += dispute
        fees += net
    hold, release = number(row, "hold"), number(row, "release")
    if hold > gross:
        raise ValueError("留存超过销售额")
    expected = gross - refunds - disputes - fees - hold + release
    payout = row["payout"]
    paid = amount = delta = None
    if payout is None:
        if as_of >= due:
            alert("CRITICAL", "MISSING", bid, "到期未见结算批次")
    else:
        fields(payout, "date amount")
        paid = day(payout["date"])
        if not trade <= paid <= as_of:
            raise ValueError("到账日须在交易日与核对日之间")
        amount = number(payout, "amount", signed=True)
        delta = amount - expected
        if paid > due:
            alert("CRITICAL", "DELAYED", bid, "到账晚于约定日")
        if delta:
            alert("CRITICAL", "PAYOUT_MISMATCH", bid, "实际到账与应结算额不符")
    return dict(id=bid, due_date=due.isoformat(), paid_date=paid.isoformat() if paid else None,
                gross=fixed(gross), refunds=fixed(refunds), chargebacks=fixed(disputes),
                gateway_fees=fixed(fees), hold=fixed(hold), release=fixed(release),
                expected_payout=fixed(expected), actual_payout=fixed(amount) if paid else None,
                difference=fixed(delta) if paid else None, effective_pct=pct(fees, gross), orders=details)


def audit_month(row, as_of, seen, alert):
    fields(row, "network month prior_count prior_volume dispute_count dispute_volume limit_pct")
    network = identifier(row["network"])
    month = row["month"]
    if not isinstance(month, str) or day(month + "-01") > as_of:
        raise ValueError("监控月份无效")
    ref = network + "/" + month
    if ref in seen:
        raise ValueError("重复卡组月份")
    seen.add(ref)
    limit = number(row, "limit_pct")
    count, disputes = (number(row, k, 0) for k in ("prior_count", "dispute_count"))
    volume, loss = (number(row, k) for k in ("prior_volume", "dispute_volume"))
    if (limit not in LIMITS or not count or volume < count * CENT
            or bool(disputes) != bool(loss) or loss < disputes * CENT):
        raise ValueError("监控阈值、笔数或金额无效")
    for code, label, part, base in (("COUNT", "笔数", disputes, count),
                                    ("VOLUME", "金额", loss, volume)):
        if part * HUNDRED >= limit * base:
            alert("CRITICAL", code, ref, f"拒付{label}比达到监控线")
        elif part * HUNDRED >= EARLY * base:
            alert("WARN", code, ref, f"拒付{label}比达到预警线")
    return dict(network=network, month=month, limit_pct=fixed(limit),
                prior_count=fixed(count, D("1")), prior_volume=fixed(volume),
                dispute_count=fixed(disputes, D("1")), dispute_volume=fixed(loss),
                count_pct=pct(disputes, count), volume_pct=pct(loss, volume))


def calculate(data):
    fields(data, "as_of rates batches months")
    alerts = []

    def alert(level, code, ref, message):
        alerts.append(dict(level=level, code=code, ref=ref, message=message))

    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        as_of = day(data["as_of"])
        rates = contracts(data["rates"])
        bids, oids, periods = set(), set(), set()
        batches = [audit_batch(b, as_of, rates, bids, oids, alert)
                   for b in rows(data["batches"], "batches")]
        months = [audit_month(m, as_of, periods, alert) for m in rows(data["months"], "months")]
        return dict(title=TITLE, as_of=data["as_of"], policy=POLICY, disclaimer=NOTICE,
                    tolerance=fixed(CENT), warning_pct=fixed(EARLY),
                    batches=batches, months=months, alerts=alerts)


def demo():
    order = dict(id="A", method="CARD", network="NET", gross=100, refund=0, chargeback=0,
                 cross_border=True, fx=True, fee="3.30", fee_return=0)
    return dict(as_of="2026-04-30",
                rates=[dict(method="CARD", network="NET", mdr_pct=2, fixed="0.30",
                            cross_pct="0.6", fx_pct="0.4", refund_fee=True)],
                batches=[dict(id="B", trade_date="2026-04-20", days=2, hold=10, release=5,
                              orders=[order, dict(order, id="C", refund=50, fee="3.32")],
                              payout=dict(date="2026-04-23", amount="138.38"))],
                months=[dict(network="NET", month="2026-04", prior_count=1000,
                             prior_volume=100000, dispute_count=7, dispute_volume=900,
                             limit_pct="0.90")])


def markdown(r):
    lines = [f"# {TITLE}", "", f"截至 {r['as_of']} 日终。{NOTICE}",
             f"参数为{POLICY}。超收容差 {r['tolerance']}，拒付预警线 {r['warning_pct']}%。",
             "", "## 风险提示", ""]
    lines.extend("- **{level}** {code} {ref}　{message}".format(**a) for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    for b in r["batches"]:
        lines += ["", "## 结算批次 {id} · 应结日 {due_date}".format(**b), "",
                  "销售 {gross} − 退款 {refunds} − 拒付 {chargebacks} − 净手续费 {gateway_fees}"
                  " − 留存 {hold} + 释放 {release} = {expected_payout}，实际费率 {effective_pct}%。".format(**b),
                  ("到账日 {paid_date}，实收 {actual_payout}，差额 {difference}。".format(**b)
                   if b["paid_date"] else "尚无到账记录。"), "",
                  "|订单|方式/卡组|销售|MDR|固定|跨境|汇差|应扣|实扣|应返|实返|净偏差|实际费率|",
                  "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        lines.extend(("|{id}|{method}/{network}|{gross}|{mdr}|{fixed}|{cross}|{fx_spread}|"
                      "{expected_fee}|{fee}|{expected_return}|{fee_return}|{variance}|{effective_pct}%|")
                     .format(**o) for o in b["orders"])
    lines += ["", "## 月度拒付", "", "|卡组|月份|拒付/上月笔数|笔数比|拒付/上月金额|金额比|监控线|",
              "|---|---|---:|---:|---:|---:|---:|"]
    lines.extend(("|{network}|{month}|{dispute_count}/{prior_count}|{count_pct}%|"
                  "{dispute_volume}/{prior_volume}|{volume_pct}%|{limit_pct}%|").format(**m)
                 for m in r["months"])
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("重复 JSON 字段")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = args.input.read_text(encoding="utf-8-sig")
            data = json.loads(raw, parse_int=numeric, parse_float=numeric,
                              parse_constant=numeric, object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
