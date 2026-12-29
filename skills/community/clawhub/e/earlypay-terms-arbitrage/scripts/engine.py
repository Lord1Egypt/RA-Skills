#!/usr/bin/env python3
"""提前付款折扣与授信成本比选，单张发票的互斥付款方案。"""

import argparse
import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, localcontext, ROUND_HALF_UP
from pathlib import Path

TITLE = "提前付款折扣与授信成本比选"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅为离线辅助测算工具，须由专业人员复核，不构成最终审计结论或付款指令。"
ZERO, HUNDRED = D("0"), D("100")
CENT = D("0.01")
DAY = timedelta(days=1)


def number_token(token):
    if len(token) > 64 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅接受不含指数的有限十进制数，最长 64 字符")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(raw):
    return json.loads(raw, parse_float=number_token, parse_int=number_token,
                      parse_constant=number_token, object_pairs_hook=unique_object)


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象必须且只能包含 {keys}")


def number(value, key, limit=D("1000000000000000000"), places=2):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = number_token(value) if isinstance(value, str) else D(value)
    if not n.is_finite() or not ZERO <= n <= limit or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 须在 0 至 {limit} 之间，最多 {places} 位小数")
    return n or ZERO


def days(value, key):
    n = number(value, key, D("3660"), 64)
    if n != n.to_integral_value():
        raise ValueError(f"{key} 必须为整数天")
    return n.to_integral_value()


def calendar_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期格式须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def date_set(values):
    if not isinstance(values, list):
        raise ValueError("日历例外须为数组")
    result = {calendar_date(v) for v in values}
    if len(result) != len(values):
        raise ValueError("日历日期重复")
    return result


def money(n):
    return n.quantize(CENT, rounding=ROUND_HALF_UP)


def plain(n):
    return format(n.normalize(), "f") if n else "0"


def windows(rows, term, amount):
    if not isinstance(rows, list) or not rows:
        raise ValueError("windows 须为非空数组")
    seen = set()
    previous = D("-1")
    for row in rows:
        fields(row, "id start_day end_day discount_pct")
        key = row["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", key):
            raise ValueError("窗口 ID 无效")
        if key in seen:
            raise ValueError("窗口 ID 重复")
        seen.add(key)
        start = days(row["start_day"], "start_day")
        end = days(row["end_day"], "end_day")
        if not previous < start <= end < term:
            raise ValueError("窗口须按日序排列、互不重叠且早于原到期日")
        previous = end
        pct = number(row["discount_pct"], "discount_pct", HUNDRED, 6)
        discount = money(amount * pct / HUNDRED)
        if not ZERO < discount < amount:
            raise ValueError("折扣额及实付本金按分舍入后均须为正")
        yield key, start, end, pct, discount


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        try:
            return compare(data)
        except OverflowError as exc:
            raise ValueError("到期日超出支持的日期范围") from exc


def compare(data):
    fields(data, "invoice_date amount net_days holidays workdays available_funding "
                 "annual_rate_pct fee year_days windows")
    invoice = calendar_date(data["invoice_date"])
    term = days(data["net_days"], "net_days")
    basis = days(data["year_days"], "year_days")
    amount = number(data["amount"], "amount")
    funding = number(data["available_funding"], "available_funding")
    rate = number(data["annual_rate_pct"], "annual_rate_pct", D("1000"), 6)
    fee = number(data["fee"], "fee")
    if not amount or not term or basis not in (D("360"), D("365"), D("366")):
        raise ValueError("金额、账期须为正，年基数限 360、365、366")
    closed = date_set(data["holidays"])
    opened = date_set(data["workdays"])
    if closed & opened:
        raise ValueError("同日不可同时休息和补班")

    def working(d):
        return d in opened or (d.weekday() < 5 and d not in closed)

    nominal = invoice + timedelta(days=int(term))
    due = nominal
    while not working(due):
        due += DAY

    ranked, excluded, alerts = [], [], []
    for key, offset, end, pct, discount in windows(data["windows"], term, amount):
        principal = amount - discount
        gap = max(ZERO, principal - funding)
        count = ZERO
        while offset <= end:
            payment = invoice + timedelta(days=int(offset))
            offset += D("1")
            if not working(payment):
                continue
            count += D("1")
            advance = D((due - payment).days)
            annual = discount * basis * HUNDRED / (principal * advance)
            interest = money(principal * rate * advance / (basis * HUNDRED))
            benefit = discount - interest - fee
            row = dict(id=key, payment_date=payment.isoformat(), days_advanced=int(advance),
                       discount_pct=plain(pct), discount=money(discount), principal=money(principal),
                       annualized_pct=annual.quantize(D("0.0001"), rounding=ROUND_HALF_UP),
                       interest=interest, net_benefit=money(benefit), funding_gap=money(gap))
            (excluded if gap else ranked).append(row)
        if not count:
            alerts.append(dict(level="WARNING", code="NO_WORKDAY", id=key,
                               message="窗口内无可付款工作日"))
        elif gap:
            alerts.append(dict(level="CRITICAL", code="FUNDING_GAP", id=key,
                               message=f"窗口内各方案均超额度 {money(gap)} 元，已排除"))

    ranked.sort(key=lambda r: (r["net_benefit"], r["payment_date"]), reverse=True)
    best = None
    if ranked:
        if ranked[0]["net_benefit"] > ZERO:
            best = ranked[0]["payment_date"]
        else:
            alerts.append(dict(level="WARNING", code="NO_GAIN", id=None,
                               message="额度内最佳净收益不为正，保留到期付款"))
    return dict(skill_id="270_earlypay_terms_arbitrage", title=TITLE, policy=POLICY,
                disclaimer=NOTICE, invoice_date=invoice.isoformat(), amount=money(amount),
                nominal_due=nominal.isoformat(), due_date=due.isoformat(),
                available_funding=money(funding), annual_rate_pct=plain(rate),
                fee=money(fee), year_days=int(basis), ranked=ranked, excluded=excluded,
                best_date=best, alerts=alerts)


def markdown_id(key):
    # 窗口 ID 的白名单排除了反引号和表格分隔符。
    return "整体" if key is None else f"`{key}`"


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"全部规则与参数为{POLICY}。{NOTICE}", "",
             f"开票 {r['invoice_date']}，票面 {r['amount']} 元，原到期 {r['nominal_due']}，"
             f"调整后到期 {r['due_date']}。",
             f"可用授信 {r['available_funding']} 元，年利率 {r['annual_rate_pct']}%，"
             f"年基数 {r['year_days']} 天，单笔费用 {r['fee']} 元。", "",
             "## 比选结果", "", f"最佳正收益提前付款日：{r['best_date'] or '无'}", "",
             "## 风险提示", ""]
    for a in r["alerts"]:
        scope = markdown_id(a["id"])
        lines.append(f"- **{a['level']}** {a['code']}（{scope}）{a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    for key, label in (("ranked", "额度内排名"), ("excluded", "额度不足，未排名")):
        lines.extend(["", f"## {label}（金额单位为元）", ""])
        if not r[key]:
            lines.append("无。")
            continue
        lines.extend(["|窗口|付款日|提前天数|折扣%|折扣额|实付本金|折扣年化%|利息|净收益|缺口|",
                      "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"])
        for row in r[key]:
            cells = (markdown_id(v) if k == "id" else str(v) for k, v in row.items())
            lines.append("|" + "|".join(cells) + "|")
    return "\n".join(lines)


def build_demo_data():
    return dict(invoice_date="2026-06-01", amount="100000", net_days=30,
                holidays=["2026-06-05"], workdays=["2026-06-06"],
                available_funding="98000", annual_rate_pct="6", fee="20", year_days=360,
                windows=[dict(id="A", start_day=3, end_day=5, discount_pct=2),
                         dict(id="B", start_day=10, end_day=11, discount_pct=1),
                         dict(id="C", start_day=12, end_day=13, discount_pct="0.5")])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--demo", action="store_true", help="脱敏演示")
    group.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = load_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=str, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
