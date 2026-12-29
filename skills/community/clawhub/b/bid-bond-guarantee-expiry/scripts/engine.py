#!/usr/bin/env python3
"""保证金退还、保函覆盖、索赔及授信复核。"""
import argparse
import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "招投标投标保证金、履约保函与质保保函有效期、退还超期罚息与索赔截止日追踪器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助工具，非最终审计或法律意见。期限、日历、利率及计费规则须按适用文件复核。"
KINDS = {"bid": "投标", "performance": "履约", "advance": "预付款", "warranty": "质保"}
ZERO = D(0)
CENT = D("0.01")
MONEY_DIGITS = 20


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
            f"字段不符，必填 {required}，可选 {optional or '无'}")


def token(raw):
    require("e" not in raw.lower() and len(raw) <= 64 and
            re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw), "须为普通十进制数")
    return D(raw)


def number(value, key, limit, places, positive=False):
    require(not isinstance(value, bool) and isinstance(value, (D, int, str)), f"{key} 数值无效")
    n = value if isinstance(value, D) else token(str(value))
    require(n.is_finite() and ZERO <= n <= D(limit) and (not positive or n > ZERO)
            and n == n.quantize(D(1).scaleb(-places)), f"{key} 超出范围或精度")
    return n.normalize() if n else ZERO


def monetary(value, key, positive=False):
    # JSON numbers cannot have leading zeros. Check strings before Decimal drops them.
    if isinstance(value, str):
        whole = value.removeprefix("-").partition(".")[0]
        require(len(whole) <= MONEY_DIGITS, f"{key} 整数部最多 {MONEY_DIGITS} 位（含前导零）")
    return number(value, key, "9" * MONEY_DIGITS + ".99", 2, positive)


def count(value, key, positive=False):
    return number(value, key, "3660", 0, positive)


def money(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def day(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value),
            "日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def calendar_set(values):
    require(isinstance(values, list), "日历须为数组")
    dates = {day(v) for v in values}
    require(len(dates) == len(values), "日历日期重复")
    return dates


def deadline(start, remaining, holidays, workdays):
    while remaining:
        require(start < date.max, "应退日超出日期范围，最晚为 9999-12-31")
        start += timedelta(days=1)
        if start in workdays or (start.weekday() < 5 and start not in holidays):
            remaining -= D(1)
    return start


def cash(row, today, days, holidays, workdays, alert):
    fields(row, "id kind amount trigger_date annual_pct", "returned_on")
    start = day(row["trigger_date"])
    returned = day(row["returned_on"]) if "returned_on" in row else None
    end = returned or today
    require(start <= end <= today, "退还起算日、实退日与基准日顺序错误")
    due = deadline(start, days, holidays, workdays)
    late = max(ZERO, D((end - due).days))
    rate = number(row["annual_pct"], "annual_pct", "100", 8)
    amount = monetary(row["amount"], "amount", positive=True)
    interest = amount * rate * late / D(36500)
    if late:
        if returned:
            alert("WARNING", "LATE_RETURN", "已退还，复核历史逾期利息")
        else:
            alert("CRITICAL", "REFUND_OVERDUE", "保证金逾期未退")
    return dict(id=row["id"], kind=row["kind"], amount=money(amount),
                trigger_date=str(start), annual_pct=format(rate, "f"), due_date=str(due),
                returned_on=row.get("returned_on"), overdue_days=int(late),
                interest=money(interest))


def guarantee(row, today, window, alert):
    fields(row, "id kind amount issued_on expiry milestone claim_deadline period_days period_pct",
           "released_on billed_fee")
    issued, expiry, milestone, claim = map(day, (row["issued_on"], row["expiry"],
                                               row["milestone"], row["claim_deadline"]))
    require(issued <= today and issued <= min(expiry, milestone, claim), "开立日顺序错误")
    released = day(row["released_on"]) if "released_on" in row else None
    if released:
        require(issued <= released <= today, "解保日期顺序错误")
    amount = monetary(row["amount"], "amount", positive=True)
    period = count(row["period_days"], "period_days", True)
    rate = number(row["period_pct"], "period_pct", "100", 8)
    last = min(expiry, released or expiry)
    duration = D((last - issued).days) + D(1)
    periods = (duration + period - D(1)) // period
    fee = money(amount * periods * rate / D(100))
    billed = None
    if "billed_fee" in row:
        billed = money(monetary(row["billed_fee"], "billed_fee"))
        if billed != fee:
            alert("CRITICAL", "FEE_CONFLICT", "账单与重算手续费不符")
    if last < milestone:
        alert("CRITICAL", "COVERAGE_GAP", "保障结束早于项目节点")
    expiry_days, claim_days = D((expiry - today).days), D((claim - today).days)
    if not released:
        for remaining, prefix, label in ((expiry_days, "EXPIRY", "保函到期日"),
                                         (claim_days, "CLAIM", "索赔截止日")):
            if remaining < ZERO:
                alert("CRITICAL", prefix + "_PASSED", label + "已过，尚未解保")
            elif remaining <= window:
                alert("WARNING", prefix + "_NEAR", label + "进入提醒期")
    return dict(id=row["id"], kind=row["kind"], amount=money(amount), issued_on=str(issued),
                expiry=str(expiry), milestone=str(milestone), claim_deadline=str(claim),
                released_on=row.get("released_on"), expiry_days=int(expiry_days),
                claim_days=int(claim_days), period_days=int(period), period_pct=format(rate, "f"),
                periods=int(periods), fee=fee, billed_fee=billed)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        return portfolio(data)


def portfolio(data):
    fields(data, "as_of facility_limit deposits guarantees",
           "refund_workdays window_days holidays workdays")
    today = day(data["as_of"])
    limit = monetary(data["facility_limit"], "facility_limit")
    days = count(data.get("refund_workdays", 5), "refund_workdays")
    window = count(data.get("window_days", 30), "window_days")
    holidays, workdays = (calendar_set(data.get(k, [])) for k in ("holidays", "workdays"))
    require(not holidays & workdays, "休息日与补班日冲突")
    alerts, deposits, guarantees = [], [], []
    seen = set()
    for group in ("deposits", "guarantees"):
        require(isinstance(data[group], list), f"{group} 须为数组")
        for row in data[group]:
            require(isinstance(row, dict) and row.get("kind") in tuple(KINDS), "担保类型无效")
            ident = row.get("id")
            require(isinstance(ident, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", ident)
                    and ident not in seen, "编号无效或重复")
            seen.add(ident)

            def alert(level, code, message):
                alerts.append(dict(level=level, id=ident, code=code, message=message))

            if group == "deposits":
                deposits.append(cash(row, today, days, holidays, workdays, alert))
            else:
                guarantees.append(guarantee(row, today, window, alert))
    require(seen, "组合不能为空")
    tied = sum((D(r["amount"]) for r in deposits if not r["returned_on"]), ZERO)
    used = sum((D(r["amount"]) for r in guarantees if not r["released_on"]), ZERO)
    if used > limit:
        alerts.append(dict(level="CRITICAL", id=None, code="FACILITY_EXCEEDED", message="授信超限"))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, as_of=str(today),
                refund_workdays=int(days), window_days=int(window),
                holidays=sorted(map(str, holidays)), workdays=sorted(map(str, workdays)),
                facility_limit=money(limit), credit_used=money(used), available=money(limit-used),
                utilization_pct=money(used * D(100) / limit) if limit else None,
                cash_tied=money(tied), total_interest=money(sum((D(r["interest"]) for r in deposits), ZERO)),
                total_fee=money(sum((D(r["fee"]) for r in guarantees), ZERO)),
                deposits=deposits, guarantees=guarantees, alerts=alerts)


def build_demo_data():
    return dict(as_of="2026-06-01", facility_limit=500000,
                deposits=[dict(id="D-1", kind="bid", trigger_date="2026-05-18",
                               amount=36500, annual_pct="1.5"),
                          dict(id="D-2", kind="bid", trigger_date="2026-05-29",
                               amount=20000, annual_pct="1.5")],
                guarantees=[dict(id="G-1", kind="performance", amount=300000,
                                 issued_on="2026-03-01", expiry="2026-07-01", milestone="2026-07-15",
                                 claim_deadline="2026-07-01", period_days=90, period_pct="0.2"),
                            dict(id="G-2", kind="warranty", amount=100000,
                                 issued_on="2026-01-01", expiry="2026-12-31", milestone="2026-12-31",
                                 claim_deadline="2026-12-31", period_days=365, period_pct="0.5")])


def markdown_id(ident):
    return "组合" if ident is None else f"`{ident}`"


def render_markdown(r):
    pct = r["utilization_pct"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"基准日 {r['as_of']}，金额单位为元。",
             f"{POLICY}，退还期限 {r['refund_workdays']} 个工作日，提醒期 {r['window_days']} 天。",
             "", "## 组合汇总", "",
             f"现金占用 {r['cash_tied']}，逾期利息 {r['total_interest']}，手续费 {r['total_fee']}。",
             f"授信已用 {r['credit_used']} / {r['facility_limit']}，余额 {r['available']}，"
             f"使用率 {pct + '%' if pct else '无额度，无法计算'}。", "", "## 风险提示", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {markdown_id(a['id'])} {a['code']} {a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 保证金退还", "", "|编号|类型|本金|起算日|应退日|实退日|逾期天数|年利率%|利息|",
              "|---|---|---:|---|---|---|---:|---:|---:|"]
    for d in r["deposits"]:
        lines.append(f"|{markdown_id(d['id'])}|{KINDS[d['kind']]}|{d['amount']}|{d['trigger_date']}|{d['due_date']}|"
                     f"{d['returned_on'] or '未退'}|{d['overdue_days']}|{d['annual_pct']}|{d['interest']}|")
    lines += ["", "## 保函与索赔", "", "|编号|类型|金额|项目节点|到期日|余天|索赔截止|余天|解保日|期数|手续费|账单|",
              "|---|---|---:|---|---|---:|---|---:|---|---:|---:|---:|"]
    for g in r["guarantees"]:
        lines.append(f"|{markdown_id(g['id'])}|{KINDS[g['kind']]}|{g['amount']}|{g['milestone']}|{g['expiry']}|"
                     f"{g['expiry_days']}|{g['claim_deadline']}|{g['claim_days']}|"
                     f"{g['released_on'] or '未解保'}|{g['periods']}|{g['fee']}|{g['billed_fee'] or '—'}|")
    return "\n".join(lines)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", metavar="PATH")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = json.loads(raw.decode("utf-8-sig"), parse_float=token, parse_int=token,
                              parse_constant=token, object_pairs_hook=unique)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, OverflowError, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
