#!/usr/bin/env python3
"""跨城月度工资与部门成本复核。"""
import argparse
import json
import re
import sys
from calendar import monthrange
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "跨城月度薪酬批核算、五险一金上下限封顶、法定加班费与雇主全口径人力成本（TCTC）审计器"
POLICY = "全部费率、上下限、税表及核算阈值均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供人事财务辅助复核，不用于正式报税或最终审计。重复工号仍逐行计入成本，须先核实。"
ZERO, CENT, DAYS, HOURS = D("0.00"), D("0.01"), D("21.75"), D("8")
FUNDS = dict(pension="养老", medical="医疗", unemployment="失业",
             injury="工伤", maternity="生育", housing="公积金")
OT = dict(weekday_hours=D("1.5"), rest_hours=D("2"), holiday_hours=D("3"))
# 累计应税所得下界、税率、速算扣除数。下界开区间，第一档含零。
BANDS = tuple((D(low), D(rate), D(offset)) for low, rate, offset in (
    ("960000", ".45", "181920"), ("660000", ".35", "85920"),
    ("420000", ".30", "52920"), ("300000", ".25", "31920"),
    ("144000", ".20", "16920"), ("36000", ".10", "2520"), ("0", ".03", "0")))
COSTS = ("gross", "employer", "allowances", "tctc")


def money(n):
    rounded = n.quantize(CENT, rounding=ROUND_HALF_UP)
    return rounded if rounded else ZERO


def number(v, key, limit=D("999999999999999.99"), places=2):
    if isinstance(v, bool) or not isinstance(v, (int, str, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if not re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1," + str(places) + "})?", str(v)):
        raise ValueError(f"{key} 格式或精度无效")
    n = D(v)
    if not ZERO <= n <= limit:
        raise ValueError(f"{key} 超出允许范围")
    return abs(n)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not set(required) <= obj.keys() <= set(required).union(optional):
        raise ValueError("对象字段缺失或多余，必填 " + " ".join(required))


def code(v):
    if not isinstance(v, str) or not re.fullmatch(r"[A-Z][A-Z0-9-]{0,31}", v):
        raise ValueError("代号格式无效")
    return v


def mapping(obj):
    if not isinstance(obj, dict) or not obj:
        raise ValueError("城市和部门映射必须为非空对象")
    return {code(k): v for k, v in obj.items()}


def profile(obj):
    fields(obj, ("minimum", "funds"))
    minimum = number(obj["minimum"], "minimum")
    if not minimum:
        raise ValueError("最低工资须为正")
    fields(obj["funds"], FUNDS)
    rules = {}
    for key in FUNDS:
        rule = obj["funds"][key]
        fields(rule, ("lower", "upper", "employee_pct", "employer_pct"))
        low, high = (number(rule[k], k) for k in ("lower", "upper"))
        if low > high or not high:
            raise ValueError(f"{key} 基数范围无效")
        rates = [number(rule[k], k, D("100"), 6) / D("100")
                 for k in ("employee_pct", "employer_pct")]
        rules[key] = (low, high, *rates)
    return minimum, rules


def cumulative_tax(taxable):
    for low, rate, offset in BANDS:
        if taxable > low or not low:
            return money(taxable * rate - offset)


def payroll(row, cities, month, calendar_hours):
    fields(row, ("id", "city", "department", "base", "contribution_base", "proposed_net",
                 "prior_gross", "prior_deductions", "prior_withheld"),
           ("leave_days", *OT, "allowances", "extra_deduction"))
    city = code(row["city"])
    if city not in cities:
        raise ValueError("城市未配置")
    minimum, rules = cities[city]
    base = number(row["base"], "base")
    raw = number(row["contribution_base"], "contribution_base")
    if not base:
        raise ValueError("base 须为正")
    funds = {}
    for key, (low, high, personal, company) in rules.items():
        used = min(high, max(low, raw))
        funds[key] = dict(base=money(used), employee=money(used * personal),
                          employer=money(used * company))
    employee = sum((f["employee"] for f in funds.values()), ZERO)
    employer = sum((f["employer"] for f in funds.values()), ZERO)
    days = number(row.get("leave_days", 0), "leave_days", DAYS)
    hours = {k: number(row.get(k, 0), k, calendar_hours) for k in OT}
    if days * HOURS + sum(hours.values(), ZERO) > calendar_hours:
        raise ValueError("请假与加班合计超出自然月时长")
    leave = money(base * days / DAYS)
    overtime = {k: money(base * h * OT[k] / (DAYS * HOURS)) for k, h in hours.items()}
    gross = money(base) - leave + sum(overtime.values(), ZERO)
    prior, deductions, paid = (number(row[k], k) for k in
                               ("prior_gross", "prior_deductions", "prior_withheld"))
    if month == 1 and (prior or deductions or paid):
        raise ValueError("一月期初累计须为零")
    if paid > prior:
        raise ValueError("期初已扣税超过期初收入")
    extra = number(row.get("extra_deduction", 0), "extra_deduction")
    taxable = money(max(ZERO, prior + gross - deductions - employee - extra - D("5000")))
    due = cumulative_tax(taxable)
    delta = money(due - paid)
    withheld = max(ZERO, delta)
    net = gross - employee - withheld
    proposed = money(number(row["proposed_net"], "proposed_net"))
    allowances = money(number(row.get("allowances", 0), "allowances"))
    return dict(id=code(row["id"]), city=city, department=code(row["department"]),
                minimum=money(minimum), contribution_base=money(raw), funds=funds,
                employee=employee, employer=employer, leave=leave, overtime=overtime,
                gross=gross, taxable_ytd=taxable, tax_ytd=due, tax_delta=delta,
                withheld=withheld, net=net, proposed_net=proposed, net_gap=proposed - net,
                allowances=allowances, tctc=gross + employer + allowances)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        return audit(data)


def audit(data):
    fields(data, ("period", "cities", "employees", "department_costs"))
    period = data["period"]
    if not isinstance(period, str) or not re.fullmatch(r"[0-9]{4}-(?:0[1-9]|1[0-2])", period):
        raise ValueError("period 应为 YYYY-MM")
    year, month = map(int, period.split("-"))
    if not year:
        raise ValueError("年份无效")
    calendar_hours = D(monthrange(year, month)[1]) * D("24")
    cities = {k: profile(v) for k, v in mapping(data["cities"]).items()}
    declared = {k: money(number(v, k)) for k, v in mapping(data["department_costs"]).items()}
    if not isinstance(data["employees"], list) or not data["employees"]:
        raise ValueError("employees 须为非空数组")
    rows, alerts, departments, seen = [], [], {}, set()
    for i, item in enumerate(data["employees"], 1):
        r = payroll(item, cities, month, calendar_hours)
        rows.append(r)
        dep = r["department"]
        group = departments.setdefault(dep, dict.fromkeys(COSTS, ZERO))
        for k in COSTS:
            group[k] += r[k]
        for hit, reason in ((r["id"] in seen, "DUPLICATE_ID"),
                            (r["gross"] < r["minimum"], "GROSS_BELOW_MINIMUM"),
                            (r["net"] < r["minimum"], "NET_BELOW_MINIMUM"),
                            (abs(r["net_gap"]) > CENT, "NET_MISMATCH"),
                            (r["tax_delta"] < ZERO, "TAX_CREDIT")):
            if hit:
                alerts.append(dict(level="WARNING" if reason == "TAX_CREDIT" else "CRITICAL",
                                   code=reason, department=dep, row=i, id=r["id"]))
        seen.add(r["id"])
    if departments.keys() != declared.keys():
        raise ValueError("部门成本须逐一覆盖本批部门")
    for dep, group in departments.items():
        group.update(declared=declared[dep], gap=declared[dep] - group["tctc"])
        if group["gap"]:
            alerts.append(dict(level="CRITICAL", code="COST_MISMATCH", department=dep))
    return dict(title=TITLE, period=period, policy=POLICY, disclaimer=NOTICE, employees=rows,
                departments=departments, total_tctc=sum((r["tctc"] for r in rows), ZERO),
                alerts=alerts)


def build_demo_data():
    def city(low, high):
        rates = [(8, 16), (2, 6), ("0.5", "0.5"), (0, "0.3"), (0, "0.7"), (5, 5)]
        return dict(minimum=2000, funds={
            k: dict(lower=low, upper=high, employee_pct=a, employer_pct=b)
            for k, (a, b) in zip(FUNDS, rates)})
    common = dict(department="D1", prior_gross=0, prior_deductions=0, prior_withheld=0)
    return dict(period="2026-01", cities={"A": city(4000, 20000), "B": city(3000, 12000)},
                employees=[dict(common, id="E1", city="A", base=10000, contribution_base=10000,
                                allowances=200, proposed_net="8346.50"),
                           dict(common, id="E2", city="B", base=17400, contribution_base=15000,
                                leave_days=1, weekday_hours=2, rest_hours=4, holiday_hours=1,
                                proposed_net=16000)],
                department_costs={"D1": 34370})


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"{report['period']}（元）　{POLICY}", "", NOTICE,
             "", "## 部门成本", "", "|部门|应发|单位缴费|津贴|TCTC|申报|差额|",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for dep, g in report["departments"].items():
        lines.append(f"|{dep}|{g['gross']}|{g['employer']}|{g['allowances']}|"
                     f"{g['tctc']}|{g['declared']}|{g['gap']}|")
    lines += ["", f"全批 TCTC 合计 {report['total_tctc']}", "", "## 风险提示", ""]
    for a in report["alerts"]:
        who = f"第 {a['row']} 行 {a['id']}" if "row" in a else ""
        lines.append(f"- **{a['level']}** {a['department']} {who} {a['code']}")
    if not report["alerts"]:
        lines.append("无预警。")
    for i, r in enumerate(report["employees"], 1):
        ot = " / ".join(str(r["overtime"][k]) for k in OT)
        lines += ["", f"## 第 {i} 行 {r['id']} · {r['city']} · {r['department']}", "",
                  f"- 请假扣款 {r['leave']}，工作日 / 休息日 / 节假日加班费 {ot}",
                  f"- 应发 {r['gross']}，个人缴费 {r['employee']}，最低工资 {r['minimum']}",
                  f"- 累计应税所得 {r['taxable_ytd']}，累计税额 {r['tax_ytd']}，"
                  f"差额 {r['tax_delta']}，本月预扣 {r['withheld']}",
                  f"- 实发 {r['net']}，拟发 {r['proposed_net']}，差额 {r['net_gap']}",
                  f"- 单位缴费 {r['employer']}，津贴 {r['allowances']}，TCTC {r['tctc']}",
                  "", f"原缴费基数 {r['contribution_base']}", "",
                  "|项目|核定基数|个人|单位|", "|---|---:|---:|---:|"]
        for k, f in r["funds"].items():
            lines.append(f"|{FUNDS[k]}|{f['base']}|{f['employee']}|{f['employer']}|")
    return "\n".join(lines)


def decimal_token(token):
    if not re.fullmatch(r"-?[0-9]{1,15}\.[0-9]{1,6}", token):
        raise ValueError("仅支持有限普通十进制数")
    return D(token)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=decimal_token,
            parse_constant=decimal_token, object_pairs_hook=unique)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException):
        print("[ERROR] 文件、编码、嵌套或数值无效", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=lambda v: format(v, "f"), ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
