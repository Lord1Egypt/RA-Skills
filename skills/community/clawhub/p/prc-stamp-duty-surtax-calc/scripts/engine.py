#!/usr/bin/env python3
"""季度印花税和附加税费台账复核。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "中国印花税（全税目合同/产权书据）与城建/教育费附加批核算及小微减半优惠审计器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅用于辅助预核算，不是正式纳税申报或最终审计结论。请复核属期、资格及政策。"
ZERO = D("0")
CENT = D("0.01")
# 拟议 / PENDING_POLICY_PARAM，税率单位为百分数
PROFILES = {"scenario": (D("100000"), D("0.05")),
            "reference": (D("300000"), D("0.03"))}
RATES = {
    "loan": D("0.005"), "finance_lease": D("0.005"),
    "sales": D("0.03"), "processing": D("0.03"), "construction": D("0.03"),
    "transport": D("0.03"), "technology": D("0.03"),
    "lease": D("0.1"), "custody": D("0.1"), "warehousing": D("0.1"),
    "property_insurance": D("0.1"), "land_grant": D("0.05"),
    "property_transfer": D("0.05"), "equity_transfer": D("0.05"),
    "capital": D("0.025"),
}
URBAN = {"city": D("7"), "town": D("5"), "other": D("1")}
QUALIFICATIONS = ("none", "small_scale", "small_low_profit", "individual")
FEES = {"urban": "城建税", "education": "教育费附加", "local": "地方教育附加"}


def token(raw):
    if len(raw) > 40 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw):
        raise ValueError("须用普通有限十进制数，最长 40 字符")
    return D(raw)


def number(row, key, rate=False):
    value = row[key]
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 数值类型错误")
    n = token(str(value)) if not isinstance(value, D) else value
    places = 6 if rate else 2
    limit = D("100") if rate else D("1E30")
    if not n.is_finite() or not ZERO <= n <= limit or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 超出范围或小数位过多")
    return n or ZERO


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象必须且仅包含 {names}")


def choice(row, key, options):
    value = row[key]
    if not isinstance(value, str) or value not in options:
        raise ValueError(f"{key} 枚举无效")
    return value


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_float=token, parse_int=token,
                      parse_constant=token, object_pairs_hook=unique)


def money(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def payable(base, rate, factor):
    return (base * rate * factor / D("100")).quantize(CENT, rounding=ROUND_HALF_UP)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 80
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, "profile qualification contracts quarters")
    profile = choice(data, "profile", PROFILES)
    threshold, ip_rate = PROFILES[profile]
    rates = dict(RATES, ip_transfer=ip_rate)
    qualification = choice(data, "qualification", QUALIFICATIONS)
    factor = D("1") if qualification == "none" else D("0.5")
    contracts, quarters = data["contracts"], data["quarters"]
    if not isinstance(contracts, list) or not isinstance(quarters, list) or not (contracts or quarters):
        raise ValueError("contracts 与 quarters 须为数组且至少有一笔记录")
    alerts, stamps, periods = [], [], []
    total_due = total_booked = ZERO

    def alert(ref, level, code, message):
        alerts.append(dict(id=ref, level=level, code=code, message=message))

    def reconcile(ref, base, rate, multiplier, booked):
        nonlocal total_due, total_booked
        due = payable(base, rate, multiplier)
        total_due += due
        total_booked += booked
        if booked < due:
            alert(ref, "CRITICAL", "UNDERBOOKED", "账载低于应纳")
        elif booked > due:
            alert(ref, "WARN", "OVERBOOKED", "账载高于应纳，请核查多计")
        return dict(base=money(base), rate_pct=format(rate, "f"), due=money(due),
                    booked=money(booked), delta=money(booked - due))

    ids = set()
    for row in contracts:
        fields(row, "id category amount vat_mode vat booked_rate_pct booked filed")
        ref = row["id"]
        if not isinstance(ref, str) or not re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]{1,64}", ref):
            raise ValueError("凭证编号无效")
        if ref in ids:
            raise ValueError("凭证编号重复")
        ids.add(ref)
        category = choice(row, "category", rates)
        mode = choice(row, "vat_mode", ("none", "itemized", "included"))
        amount, vat = number(row, "amount"), number(row, "vat")
        if not amount or vat >= amount or (mode != "itemized" and vat) or (
                category == "capital" and mode != "none"):
            raise ValueError(f"{ref} 金额与列税方式矛盾")
        if type(row["filed"]) is not bool:
            raise ValueError("filed 须为布尔值")
        rate = rates[category]
        booked_rate = number(row, "booked_rate_pct", rate=True)
        booked = number(row, "booked")
        if not row["filed"]:
            alert(ref, "CRITICAL", "UNFILED", "应税凭证未申报")
        if booked_rate != rate:
            alert(ref, "CRITICAL", "RATE_MISMATCH", "账载税率与税目不符")
        if mode == "included":
            alert(ref, "WARN", "VAT_UNITEMIZED", "含税未单列，全额计税可能增加税负")
        base = amount - vat
        result = reconcile(ref, base, rate, factor, booked)
        if vat and booked_rate == rate and booked > D(result["due"]) and booked == payable(amount, rate, factor):
            alert(ref, "WARN", "VAT_OVERBOOKED", "账载吻合含税额计税结果，疑未扣列明增值税")
        stamps.append(dict(id=ref, category=category, amount=money(amount), vat_mode=mode,
                           vat=money(vat), filed=row["filed"],
                           booked_rate_pct=format(booked_rate.normalize(), "f"),
                           **result))

    previous = ""
    for row in quarters:
        fields(row, "quarter zone sales vat_paid consumption_paid booked")
        q = row["quarter"]
        if not isinstance(q, str) or not re.fullmatch(r"202[3-7]Q[1-4]", q) or q <= previous:
            raise ValueError("季度须在 2023Q1 至 2027Q4 且严格递增")
        previous = q
        zone = choice(row, "zone", URBAN)
        sales = number(row, "sales")
        vat_paid = number(row, "vat_paid")
        consumption = number(row, "consumption_paid")
        base = vat_paid + consumption
        exempt = sales <= threshold
        fields(row["booked"], "urban education local")
        fees = {}
        for key, rate in (("urban", URBAN[zone]), ("education", D("3")), ("local", D("2"))):
            multiplier = ZERO if exempt and key != "urban" else factor
            fees[key] = reconcile(f"{q}/{key}", base, rate, multiplier, number(row["booked"], key))
        periods.append(dict(quarter=q, zone=zone, sales=money(sales), vat_paid=money(vat_paid),
                            consumption_paid=money(consumption), education_exempt=exempt, fees=fees))

    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, profile=profile,
                quarter_limit=money(threshold), ip_rate_pct=str(ip_rate),
                qualification=qualification, factor=str(factor), contracts=stamps, quarters=periods,
                totals=dict(due=money(total_due), booked=money(total_booked),
                            delta=money(total_booked - total_due)), alerts=alerts)


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"{POLICY}。{NOTICE}", "",
             f"情景 {r['profile']}，两项教育附加季度免征上限 {r['quarter_limit']} 元，"
             f"知识产权转让税率 {r['ip_rate_pct']}%，资格 {r['qualification']}，系数 {r['factor']}。",
             "", "## 印花税（元）", "", "|编号|税目|列税方式|总额|列明税额|税基|税率%|账载率%|已申报|应纳|账载|差额|",
             "|---|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|"]
    for c in r["contracts"]:
        lines.append("|`{id}`|{category}|{vat_mode}|{amount}|{vat}|{base}|{rate_pct}|{booked_rate_pct}|"
                     "{status}|{due}|{booked}|{delta}|".format(status="是" if c["filed"] else "否", **c))
    lines += ["", "## 附加税费（元）"]
    for q in r["quarters"]:
        status = "免征" if q["education_exempt"] else "计征"
        lines += ["", f"### {q['quarter']} · {q['zone']}", "",
                  f"销售额 {q['sales']}，增值税 {q['vat_paid']}，消费税 {q['consumption_paid']}，两项教育附加{status}。",
                  "", "|税费|税基|税率%|应纳|账载|差额|", "|---|---:|---:|---:|---:|---:|"]
        for key, fee in q["fees"].items():
            lines.append("|{name}|{base}|{rate_pct}|{due}|{booked}|{delta}|".format(name=FEES[key], **fee))
    lines += ["", "## 合计与风险", "",
              "应纳 {due} 元，账载 {booked} 元，差额（账载减应纳）{delta} 元。".format(**r["totals"]), ""]
    lines.extend("- **{level}** `{id}` {code} {message}".format(**a) for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    return "\n".join(lines)


def demo():
    return dict(profile="scenario", qualification="small_low_profit", contracts=[
        dict(id="甲", category="sales", amount=113000, vat_mode="itemized", vat=13000,
             booked_rate_pct="0.03", booked="16.95", filed=True),
        dict(id="乙", category="lease", amount=20000, vat_mode="included", vat=0,
             booked_rate_pct="0.03", booked=3, filed=False),
        dict(id="丙", category="capital", amount=40000, vat_mode="none", vat=0,
             booked_rate_pct="0.025", booked=5, filed=True)],
        quarters=[dict(quarter="2026Q1", zone="city", sales=100000, vat_paid=2000,
                       consumption_paid=0, booked=dict(urban=70, education=0, local=0))])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = loads(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
