#!/usr/bin/env python3
"""企业司库滚动现金流与贷款契约试算。"""

import argparse
import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "企业司库 13 周滚动现金流预测、最低安全水位预警与银行贷款契约（Covenant）压力测试器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供司库规划辅助，不构成正式审计、偿付能力认定或最终契约结论。"
ZERO = D("0")
SCENARIOS = (("Base", D("1"), 0), ("Downside", D("0.8"), 15), ("Severe", D("0.6"), 30))
MAX_DELAY = max(delay for _, _, delay in SCENARIOS)
BALANCES = "opening_cash floor limit drawn annual_rate_pct term_debt ebitda_13w other_assets other_liabilities"
FLOWS = "ap payroll tax rent capex sale borrowing principal term_interest".split()
LIMITS = ("max_debt_ebitda", "min_interest_coverage", "min_current_ratio", "min_dscr")


def money(x):
    return x.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def fixed(x):
    return format(abs(x) if not x else x, "f")


def fields(obj, required, optional=()):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {' '.join(optional) or '无'}")


def number(value, key, places=2):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,6})?", str(value)):
        raise ValueError(f"{key} 格式无效")
    n = D(value)
    if not ZERO <= n <= D("1000000000000000") or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 超出范围或精度")
    return money(abs(n)) if places == 2 else abs(n)


def calendar_day(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def validate(data):
    fields(data, BALANCES + " start ar weeks covenants")
    start = calendar_day(data["start"])
    end = start + timedelta(days=90)
    b = {k: number(data[k], k, 6 if k == "annual_rate_pct" else 2) for k in BALANCES.split()}
    if b["drawn"] > b["limit"] or b["annual_rate_pct"] > D("100"):
        raise ValueError("已提款超过额度或年利率超过 100%")
    fields(data["covenants"], " ".join(LIMITS))
    limits = {k: number(data["covenants"][k], k, 6) for k in LIMITS}
    if not all(limits.values()):
        raise ValueError("契约阈值须为正")
    for key, size in (("ar", 10000), ("weeks", 13)):
        if not isinstance(data[key], list) or len(data[key]) > size:
            raise ValueError(f"{key} 须为至多 {size} 条的数组")

    seen = set()
    invoices = []
    previous = date.min
    for item in data["ar"]:
        fields(item, "id invoice terms_days amount")
        uid = item["id"]
        if not isinstance(uid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,48}", uid) or uid in seen:
            raise ValueError("应收编号无效或重复")
        seen.add(uid)
        day = calendar_day(item["invoice"])
        days = item["terms_days"]
        if day < previous or day > end or type(days) is not int or not 0 <= days <= 365:
            raise ValueError("开票日期乱序、晚于窗口或账期无效")
        previous = day
        # All delays are nonnegative, so the latest receipt bounds every scenario.
        if days + MAX_DELAY > (date.max - day).days:
            raise ValueError("合同到期日或情景回款日超出有效日历")
        due = day + timedelta(days=days)
        amount = number(item["amount"], "amount")
        if due < start or not amount:
            raise ValueError("应收已逾期或金额为零")
        invoices.append(((day - start).days, (due - start).days, amount))

    schedule = {i: dict.fromkeys(FLOWS, money(ZERO)) for i in range(1, 14)}
    last = 0
    debt = b["term_debt"]
    for row in data["weeks"]:
        fields(row, "week", FLOWS)
        i = row["week"]
        if type(i) is not int or not last < i <= 13:
            raise ValueError("周序号须在 1 至 13 严格递增")
        last = i
        f = schedule[i]
        f.update({k: number(row[k], k) for k in FLOWS if k in row})
        debt += f["borrowing"] - f["principal"]
        if debt < ZERO:
            raise ValueError("偿还本金超过可偿债务")
    return start, b, limits, invoices, schedule


def check_ratios(pairs, limits, alerts, debt_free):
    result = {}
    for key, (numerator, denominator) in zip(LIMITS, pairs):
        metric = key.split("_", 1)[1]
        maximum = key.startswith("max_")
        if not denominator:
            result[metric] = None
            if debt_free and metric in ("interest_coverage", "dscr"):
                continue
            if maximum and numerator:
                alerts.append(dict(level="CRITICAL", code=metric.upper()))
            else:
                alerts.append(dict(level="WARN", code=metric.upper() + "_UNDEFINED"))
            continue
        # Compare before rounding the display value.
        target = limits[key] * denominator
        if (numerator > target if maximum else numerator < target):
            alerts.append(dict(level="CRITICAL", code=metric.upper()))
        result[metric] = fixed((numerator / denominator).quantize(D("0.000001"), rounding=ROUND_HALF_UP))
    return result


def simulate(start, b, limits, invoices, schedule, name, factor, delay):
    receipts = [money(ZERO)] * 13
    issued = [money(ZERO)] * 13
    for invoice, due, amount in invoices:
        net = money(amount * factor)
        issued[max(0, invoice) // 7] += net
        if due + delay < 91:
            receipts[(due + delay) // 7] += net

    cash, drawn, term = b["opening_cash"], b["drawn"], b["term_debt"]
    debt_free = not (term or drawn)
    outstanding = interest = service = cfads = money(ZERO)
    rows = []
    for i, f in schedule.items():
        alerts = []
        opening = cash
        received = receipts[i - 1]
        outstanding += issued[i - 1] - received
        operating = received - f["ap"] - f["payroll"] - f["tax"] - f["rent"]
        charge = money(drawn * b["annual_rate_pct"] / D("5200"))
        term += f["borrowing"] - f["principal"]
        cash += (operating + f["sale"] - f["capex"] + f["borrowing"]
                 - f["principal"] - f["term_interest"] - charge)
        draw = min(b["limit"] - drawn, max(ZERO, b["floor"] - cash))
        repay = min(drawn, max(ZERO, cash - b["floor"]))
        drawn += draw - repay
        cash += draw - repay
        available = b["limit"] - drawn
        if cash < b["floor"]:
            alerts.append(dict(level="WARN", code="BELOW_FLOOR"))
        if cash + available <= ZERO:
            alerts.append(dict(level="CRITICAL", code="LIQUIDITY_CLIFF"))

        interest += f["term_interest"] + charge
        service += f["principal"] + f["term_interest"] + charge
        cfads += operating - f["capex"]
        assets = b["other_assets"] + outstanding + max(cash, ZERO)
        liabilities = b["other_liabilities"] + drawn + max(-cash, ZERO)
        pairs = ((term + drawn, b["ebitda_13w"] * D("4")),
                 (b["ebitda_13w"] * i, interest * D("13")),
                 (assets, liabilities), (cfads, service))
        debt_free = debt_free and not (term or drawn or service)
        ratios = check_ratios(pairs, limits, alerts, debt_free)
        values = dict(opening=opening, receipts=received, **f, operating_net=operating,
                      revolver_interest=charge, draw=money(draw), repay=money(repay),
                      closing=cash, drawn=drawn, available=available, headroom=cash + available,
                      term_debt=term, ar_balance=outstanding, cumulative_interest=interest,
                      cfads=cfads, debt_service=service)
        rows.append(dict(week=i, end=(start + timedelta(days=i * 7 - 1)).isoformat(),
                         **{k: fixed(v) for k, v in values.items()}, ratios=ratios, alerts=alerts))
    return dict(name=name, receipt_factor=fixed(factor), delay_days=delay, weeks=rows)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_UP
        args = validate(data)
        start, b, limits, _, _ = args
        scenarios = [simulate(*args, *scenario) for scenario in SCENARIOS]
        critical = any(a["level"] == "CRITICAL" for s in scenarios
                       for w in s["weeks"] for a in w["alerts"])
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, start=start.isoformat(),
                    assumptions={k: fixed(v) for k, v in b.items()},
                    covenants={k: fixed(v) for k, v in limits.items()},
                    critical=critical, scenarios=scenarios)


def build_demo_data():
    start = date(2026, 1, 5)
    return dict(start=start.isoformat(), opening_cash=95000, floor=50000, limit=85000,
                drawn=10000, annual_rate_pct="5.2", term_debt=250000, ebitda_13w=65000,
                other_assets=90000, other_liabilities=65000,
                covenants=dict(max_debt_ebitda="1.2", min_interest_coverage=3,
                               min_current_ratio="1.1", min_dscr="1.2"),
                ar=[dict(id=f"AR{i}", invoice=(start + timedelta(days=7*i-14)).isoformat(),
                         terms_days=14, amount=50000) for i in range(13)],
                weeks=[dict(week=i, ap=26000, payroll=9000, rent=2000, tax=3000,
                            capex=18000 if i == 5 else 0, principal=2000, term_interest=250)
                       for i in range(1, 14)])


def render_markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"水位、情景与契约阈值均为{POLICY}。金额单位为元。",
             f"起始日 {r['start']}，安全水位 {r['assumptions']['floor']}，循环额度 {r['assumptions']['limit']}。",
             "，".join(f"{k} = {v}" for k, v in r["covenants"].items()),
             "", "比率缺少分母时显示 —。预警按周列示。"]
    for s in r["scenarios"]:
        lines += ["", f"## {s['name']} · 回款系数 {s['receipt_factor']} · 延迟 {s['delay_days']} 天", "",
                  "|周|周末|期初|回款|经营净额|资本支出|处置收入|借入|还本|固定债息|循环息|提款|归还|期末|可用额度|总余量|",
                  "|" + "---:|" * 16]
        for w in s["weeks"]:
            keys = ("week end opening receipts operating_net capex sale borrowing principal "
                    "term_interest revolver_interest draw repay closing available headroom")
            lines.append("|" + "|".join(str(w[k]) for k in keys.split()) + "|")
        lines += ["", "|周|债务/年化 EBITDA|利息保障倍数|流动比率|DSCR|预警|", "|---:|---:|---:|---:|---:|---|"]
        for w in s["weeks"]:
            ratios = "|".join(v or "—" for v in w["ratios"].values())
            risks = "，".join(f"{a['level']} {a['code']}" for a in w["alerts"])
            lines.append(f"|{w['week']}|{ratios}|{risks or '无'}|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def decimal_token(token):
    if not re.fullmatch(r"-?[0-9]{1,16}\.[0-9]{1,6}", token):
        raise ValueError("仅接受定点小数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            raise argparse.ArgumentError(self, "参数不可重复")
        setattr(namespace, self.dest, True if self.nargs == 0 else values)


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action=Once, nargs=0, help="脱敏演示")
    source.add_argument("--input", action=Once, help="UTF-8 JSON 文件，仅 - 表示标准输入，./- 读取同名文件")
    parser.add_argument("--format", action=Once, choices=("json", "md"), help="输出格式，默认 md")
    parser.add_argument("--strict-exit", action=Once, nargs=0, help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            # Path("./-") normalizes to Path("-"), so check the raw argument first.
            raw = (sys.stdin.buffer.read().decode("utf-8-sig") if args.input == "-"
                   else Path(args.input).read_text(encoding="utf-8-sig"))
            data = json.loads(raw, parse_float=decimal_token, parse_constant=decimal_token,
                              object_pairs_hook=unique_object)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["critical"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
