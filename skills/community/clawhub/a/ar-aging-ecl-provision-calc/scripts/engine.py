#!/usr/bin/env python3
"""应收账款期末快照复核。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "应收账款账龄分层、信用逾期预警与预期信用损失（ECL）坏账准备金精确复算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助复算，不构成最终审计结论或入账建议。"
ZERO = D("0.00")
CENT = D("0.01")
HUNDRED = D("100")
BANDS = ("not_due", "1-30", "31-60", "61-90", "91-180", "181-365", ">365")
ENDS = tuple(map(D, ("0", "30", "60", "90", "180", "365")))


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"对象字段不符，必填 {required}，可选 {optional or '无'}")


def literal(value):
    if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,6})?", value):
        raise ValueError("仅接受限定长度的普通十进制数")
    return D(value)


def number(value, key, percent=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须是十进制数")
    n = literal(str(value))
    if not ZERO <= n <= (HUNDRED if percent else D("1000000000000000")):
        raise ValueError(f"{key} 超出范围")
    if percent:
        return abs(n)
    if n.as_tuple().exponent < -2:
        raise ValueError(f"{key} 最多两位小数")
    return abs(n).quantize(CENT, rounding=ROUND_HALF_UP)


def day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def records(rows, key):
    if not isinstance(rows, list) or len(rows) > 100000:
        raise ValueError(f"{key} 所在数组最多十万条")
    seen = set()
    for row in rows:
        ident = row.get(key) if isinstance(row, dict) else None
        if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", ident):
            raise ValueError(f"{key} 编码无效")
        if ident in seen:
            raise ValueError(f"{key} 重复 {ident}")
        seen.add(ident)
        yield ident, row


def customer_index(rows):
    customers = {}
    for cid, row in records(rows, "customer_id"):
        fields(row, "customer_id credit_limit", "unapplied_cash credit_memo assessment individual_pct")
        mode = row.get("assessment", "matrix")
        if mode not in ("matrix", "distressed", "litigation") or (
                ("individual_pct" in row) != (mode != "matrix")):
            raise ValueError(f"{cid} 评估类型与单项损失率不匹配")
        customers[cid] = dict(
            customer_id=cid, credit_limit=number(row["credit_limit"], "credit_limit"),
            unapplied_cash=number(row.get("unapplied_cash", 0), "unapplied_cash"),
            credit_memo=number(row.get("credit_memo", 0), "credit_memo"),
            assessment=mode, individual_pct=None if mode == "matrix" else
            number(row["individual_pct"], "individual_pct", True),
            balance=ZERO, overdue=ZERO, ecl=ZERO)
    return customers


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "cutoff control_balance booked_allowance credit_sales period_days rates_pct customers invoices")
    cutoff = day(data["cutoff"])
    control = number(data["control_balance"], "control_balance")
    booked = number(data["booked_allowance"], "booked_allowance")
    sales = number(data["credit_sales"], "credit_sales")
    days = number(data["period_days"], "period_days")
    if not D(1) <= days <= D(366) or days != days.to_integral_value():
        raise ValueError("period_days 须为 1 至 366 的整天数")
    days = days.to_integral_value()
    fields(data["rates_pct"], " ".join(BANDS))
    buckets = {k: dict(bucket=k, rate_pct=number(data["rates_pct"][k], k, True),
                       balance=ZERO, ecl=ZERO) for k in BANDS}
    customers = customer_index(data["customers"])
    invoices = []
    alerts = []

    def warn(code, message):
        alerts.append(dict(level="WARNING", code=code, message=message))

    for iid, row in records(data["invoices"], "invoice_id"):
        fields(row, "invoice_id customer_id issue_date due_date balance")
        cid = row["customer_id"]
        if not isinstance(cid, str) or cid not in customers:
            raise ValueError(f"{iid} 客户不存在")
        issue, due = day(row["issue_date"]), day(row["due_date"])
        balance = number(row["balance"], "balance")
        if issue > min(due, cutoff) or not balance:
            raise ValueError(f"{iid} 开票日顺序错误或未结余额非正")
        dpd = max(D(0), D((cutoff - due).days))
        band = next((k for k, end in zip(BANDS, ENDS) if dpd <= end), BANDS[-1])
        bucket, customer = buckets[band], customers[cid]
        rate = customer["individual_pct"]
        if rate is None:
            rate = bucket["rate_pct"]
        loss = (balance * rate / HUNDRED).quantize(CENT, rounding=ROUND_HALF_UP)
        for group in (bucket, customer):
            group["balance"] += balance
            group["ecl"] += loss
        if dpd:
            customer["overdue"] += balance
            warn("OVERDUE", f"{cid} 发票 {iid} 逾期 {dpd} 天")
        invoices.append(dict(row, balance=balance, dpd=dpd, bucket=band,
                             assessment=customer["assessment"], rate_pct=rate, ecl=loss))

    for cid, customer in customers.items():
        excess = customer["balance"] - customer["credit_limit"]
        if excess > ZERO:
            warn("LIMIT_EXCEEDED", f"{cid} 超出授信 {excess} 元")
        for key, label in (("unapplied_cash", "收款"), ("credit_memo", "贷项")):
            if customer[key]:
                warn(key.upper(), f"{cid} 未核销{label} {customer[key]} 元")

    total = sum((b["balance"] for b in buckets.values()), ZERO)
    required = sum((b["ecl"] for b in buckets.values()), ZERO)
    if total != control:
        alerts.append(dict(level="CRITICAL", code="CONTROL_MISMATCH", message="明细与总账余额不符"))
    if required > booked:
        alerts.append(dict(level="CRITICAL", code="UNDER_PROVISION", message="已提准备不足"))
    if not sales:
        warn("NO_SALES", "赊销额为零，无法计算 DSO")
    top = max((c["balance"] for c in customers.values()), default=ZERO)
    leaders = sorted(cid for cid, c in customers.items() if top and c["balance"] == top)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, cutoff=cutoff.isoformat(),
                control_balance=control, ledger_balance=total, control_difference=total-control,
                booked_allowance=booked, required_ecl=required, provision_gap=required-booked,
                credit_sales=sales, period_days=days,
                dso_days=(total * days / sales).quantize(CENT, rounding=ROUND_HALF_UP) if sales else None,
                top_customer_ids=leaders, top_balance=top,
                concentration_pct=(top * HUNDRED / total).quantize(CENT, rounding=ROUND_HALF_UP)
                if total else None, buckets=list(buckets.values()), customers=list(customers.values()),
                invoices=invoices, alerts=alerts)


def build_demo_data():
    return dict(cutoff="2026-06-30", control_balance=119900, booked_allowance=5000,
                credit_sales=360000, period_days=90,
                rates_pct=dict(zip(BANDS, ("0.5", "1", "3", "5", "10", "30", "80"))),
                customers=[dict(customer_id="A", credit_limit=100000),
                           dict(customer_id="B", credit_limit=20000, assessment="litigation",
                                individual_pct=70, unapplied_cash=200, credit_memo=100)],
                invoices=[dict(invoice_id="I1", customer_id="A", issue_date="2026-06-01",
                               due_date="2026-07-01", balance=90000),
                          dict(invoice_id="I2", customer_id="B", issue_date="2026-02-01",
                               due_date="2026-03-31", balance=30000)])


def fixed(n):
    return format(n, "f")


def markdown_text(text):
    # GFM 不把字母或数字之间的单个下划线当作强调分隔符。
    return re.sub(r"(?<![A-Za-z0-9])_|_(?![A-Za-z0-9])", r"\\_", text)


def markdown_cell(key, value):
    if key in ("customer_id", "invoice_id"):
        return markdown_text(value)
    if key == "bucket" and value == "not_due":
        return "未逾期"
    if value is None:
        return "—"
    return fixed(value) if isinstance(value, D) else value


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"截止 {r['cutoff']}，金额单位为元。费率及风控参数均为{POLICY}。",
             NOTICE, "", "## 对账与准备", "",
             f"明细 {r['ledger_balance']}，总账 {r['control_balance']}，差额 {r['control_difference']}。",
             f"应提 {r['required_ecl']}，已提 {r['booked_allowance']}，应提减已提 {r['provision_gap']}。",
             "", "## 回款与集中度", "",
             f"{r['period_days']} 天赊销 {r['credit_sales']}，DSO "
             + ("无法计算" if r["dso_days"] is None else f"{r['dso_days']} 天") + "。",
             "最大客户 " + (", ".join(map(markdown_text, r["top_customer_ids"])) or "无")
             + f"，单户余额 {r['top_balance']}，占比 "
             + ("无定义" if r["concentration_pct"] is None else f"{r['concentration_pct']}%") + "。",
             "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {markdown_text(a['message'])}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    for key, title, header, keys in (
        ("buckets", "账龄分层", "逾期天数|矩阵率%|余额|应提", "bucket rate_pct balance ecl"),
        ("customers", "客户授信", "客户|授信|余额|逾期余额|未核销收款|未核销贷项|评估|单项率%|应提",
         "customer_id credit_limit balance overdue unapplied_cash credit_memo assessment individual_pct ecl"),
        ("invoices", "发票复算", "发票|客户|开票日|到期日|逾期天数|分层|余额|评估|适用率%|应提",
         "invoice_id customer_id issue_date due_date dpd bucket balance assessment rate_pct ecl"),
    ):
        columns = keys.split()
        lines.extend(["", "## " + title, "", "|" + header + "|", "|---" * len(columns) + "|"])
        for row in r[key]:
            values = [markdown_cell(k, row[k]) for k in columns]
            lines.append("|" + "|".join(values) + "|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse(text):
    return json.loads(text, parse_int=literal, parse_float=literal, parse_constant=literal,
                      object_pairs_hook=unique_object)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true")
    group.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse(args.input.read_text(encoding="utf-8-sig"))
        result = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, default=fixed, indent=2)
          if args.format == "json" else render_markdown(result))
    critical = any(a["level"] == "CRITICAL" for a in result["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
