#!/usr/bin/env python3
"""营收分成融资偿付与资金缺口。"""

import argparse
import calendar
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "营收分成融资偿付与资金缺口"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计或融资意见，须由专业人员复核。"
BASIS = "当月营收全额到账，月末按保底与分成较高额付款，累计封顶。补资后余额逐月结转，结清后继续检查现金底线。"
ZERO = D("0.00")
TERMS = ("share_pct", "monthly_min", "repayment_cap", "cash_floor", "opening_cash")


def token(raw):
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,6})?", raw):
        raise ValueError("仅接受普通十进制数，整数部分最多 30 位，小数最多 6 位")
    return D(raw)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(source):
    return json.loads(source, parse_int=token, parse_float=token,
                      parse_constant=token, object_pairs_hook=unique)


def money(n):
    return n.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    n = token(str(value))
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    if key == "share_pct":
        if not ZERO < n <= D("100"):
            raise ValueError("share_pct 必须大于 0 且不超过 100")
        return n
    if n.as_tuple().exponent < -2:
        raise ValueError(f"{key} 最多两位小数")
    if key == "repayment_cap" and not n:
        raise ValueError("repayment_cap 必须为正")
    return money(n.copy_abs())


def fields(obj, *keys):
    if not isinstance(obj, dict) or obj.keys() != set(keys):
        raise ValueError("对象须且仅须包含 " + ", ".join(keys))


def items(value, key):
    if not isinstance(value, list) or not value:
        raise ValueError(f"{key} 必须为非空数组")
    return value


def month_end(value, previous):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-(?:0[1-9]|1[0-2])", value):
        raise ValueError("month 须为 YYYY-MM")
    year, month = map(int, value.split("-"))
    start = date(year, month, 1)
    if previous and (start - previous).days != 1:
        raise ValueError("月份须连续递增且不重复")
    return start.replace(day=calendar.monthrange(year, month)[1])


def simulate(path, terms, seen):
    fields(path, "id", "months")
    name = path["id"]
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_\u4e00-\u9fff-]{1,64}", name):
        raise ValueError("路径 ID 无效")
    if name in seen:
        raise ValueError("路径 ID 重复")
    seen.add(name)
    cash = terms["opening_cash"]
    remaining = terms["repayment_cap"]
    total_cure = ZERO
    previous = payoff = breach = None
    rows = []
    for entry in items(path["months"], "months"):
        fields(entry, "month", "revenue", "expenses")
        previous = month_end(entry["month"], previous)
        day = previous.isoformat()
        revenue = number(entry["revenue"], "revenue")
        expenses = number(entry["expenses"], "expenses")
        share = money(revenue * terms["share_pct"] / D("100"))
        payment = min(remaining, max(terms["monthly_min"], share))
        remaining -= payment
        if not remaining and payoff is None:
            payoff = day

        before = cash + revenue - expenses - payment
        cure = max(ZERO, terms["cash_floor"] - before)
        if cure and breach is None:
            breach = day
        total_cure += cure
        cash = before + cure
        rows.append(dict(settlement_date=day, revenue=revenue, expenses=expenses,
                         share=share, payment=payment, outstanding=remaining,
                         pre_cure_cash=before, cure=cure, closing_cash=cash))
    status = "CRITICAL" if breach else "WARNING" if remaining else "OK"
    return dict(id=name, status=status, payoff_date=payoff, first_breach_date=breach,
                total_paid=terms["repayment_cap"] - remaining, outstanding=remaining,
                total_cure=total_cure, months=rows)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        fields(data, *TERMS, "paths")
        terms = {k: number(data[k], k) for k in TERMS}
        seen = set()
        paths = [simulate(p, terms, seen) for p in items(data["paths"], "paths")]
        terms["share_pct"] = format(terms["share_pct"].normalize(), "f")
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, assumptions=BASIS,
                    terms=terms, paths=paths)


def demo():
    def path(name, sales):
        return dict(id=name, months=[
            dict(month=month, revenue=sale, expenses=80000)
            for month, sale in zip(("2028-01", "2028-02", "2028-03"), sales)
        ])
    return dict(share_pct=10, monthly_min=5000, repayment_cap=30000,
                cash_floor=20000, opening_cash=30000,
                paths=[path("基准", [120000, 110000, 100000]),
                       path("承压", [40000, 60000, 85000])])


def markdown(report):
    t = report["terms"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"规则与参数均为{POLICY}。{BASIS}", "",
             f"金额单位为元。期初现金 {t['opening_cash']}，现金底线 {t['cash_floor']}，"
             f"分成 {t['share_pct']}%，月保底 {t['monthly_min']}，累计上限 {t['repayment_cap']}。"]
    for p in report["paths"]:
        lines += ["", f"## {p['id']} · {p['status']}", "",
                  f"结清日 {p['payoff_date'] or '期内未结清'}，首次跌破底线 {p['first_breach_date'] or '无'}。",
                  f"累计偿付 {p['total_paid']}，未偿 {p['outstanding']}，累计补资 {p['total_cure']}。", "",
                  "|结算日|营收|支出|理论分成|偿付|未偿|补资前现金|新增补资|期末现金|",
                  "|" + "---:|" * 9]
        lines.extend("|" + "|".join(map(str, row.values())) + "|" for row in p["months"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="跌破现金底线时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, DecimalException, OSError, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(markdown(report) if args.format == "md" else
          json.dumps(report, default=str, ensure_ascii=False, indent=2))
    critical = any(p["status"] == "CRITICAL" for p in report["paths"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
