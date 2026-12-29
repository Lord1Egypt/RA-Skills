#!/usr/bin/env python3
"""单月驻场岗位核销与毛利复算。"""
import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "软件驻场与劳务外包人月工时核销、加班系数复算、替换扣款与毛利率底线测算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或结算依据。"
ZERO = D("0")
HOUR_UNIT = "0.0001"  # 天数与日工时各最多两位小数，乘积最多四位。
FACTORS = {"weekday": D("1.5"), "weekend": D("2.0"), "holiday": D("3.0")}
LABELS = {"weekday": "工作日", "weekend": "周末", "holiday": "节假日"}
DEFAULTS = dict(standard_workdays="21.75", hours_per_day="8", margin_floor_pct="15",
                grace_days="2", replacement_fee="2000", vacancy_daily_fee="500",
                mismatch_fee="1500", weekday_cap="20", weekend_cap="16", holiday_cap="8")


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required or '无'}，可选 {optional or '无'}")


def number(value, key, high="999999999.99", places=2, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,4})?", token):
        raise ValueError(f"{key} 数值格式错误")
    n = D(token)
    if n < ZERO or n > D(high) or (positive and not n) or n.as_tuple().exponent < -places:
        raise ValueError(f"{key} 超出范围或精度")
    return n or ZERO


def rounded(n, unit="0.01"):
    result = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    return result if result else abs(result)


def fixed(n):
    return format(n, "f")


def parameters(raw):
    fields(raw, "", " ".join(DEFAULTS))
    p = {}
    for k, v in DEFAULTS.items():
        limit = {"standard_workdays": "31", "hours_per_day": "24", "grace_days": "31",
                 "margin_floor_pct": "100"}.get(k, "744" if k.endswith("_cap") else "999999999.99")
        value = number(raw.get(k, v), k, limit, 4 if k == "margin_floor_pct" else 2,
                       k in ("standard_workdays", "hours_per_day"))
        p[k] = rounded(value) if k.endswith("_fee") else value
    return p


def read_date(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("日期须为 YYYY-MM-DD")
    return date.fromisoformat(value)


def reconcile(row, p, span, seen, alerts):
    fields(row, "id monthly_rate labor_cost required_role actual_role replacement vacancy_days",
           "workdays hours overtime")
    key = row["id"]
    if not isinstance(key, str) or not re.fullmatch(r"S[0-9]{1,6}", key) or key in seen:
        raise ValueError("岗位 id 格式错误或重复")
    seen.add(key)

    def flag(code, message, level="CRITICAL"):
        alerts.append(dict(id=key, level=level, code=code, message=message))

    rate = number(row["monthly_rate"], "monthly_rate", positive=True)
    cost = number(row["labor_cost"], "labor_cost")
    vacant = number(row["vacancy_days"], "vacancy_days", span)
    available = span - vacant
    if ("hours" in row) == ("workdays" in row):
        raise ValueError("hours 与 workdays 必须且只能提供一项")
    day = p["hours_per_day"]
    regular = (number(row["hours"], "hours", available * day) if "hours" in row
               else number(row["workdays"], "workdays", available) * day)
    standard = p["standard_workdays"] * day
    if regular > standard:
        raise ValueError("常规工时超过标准月，请核对加班分类")
    raw = row.get("overtime", {})
    fields(raw, "", " ".join(FACTORS))
    overtime = {}
    logged = weighted = ZERO
    for kind, factor in FACTORS.items():
        entry = raw.get(kind, {"hours": 0, "approved_hours": 0})
        fields(entry, "hours approved_hours")
        hours = number(entry["hours"], "hours", "744")
        approved = number(entry["approved_hours"], "approved_hours", hours)
        cap = p[kind + "_cap"]
        accepted = min(approved, cap)
        logged += hours
        weighted_hours = accepted * factor
        weighted += weighted_hours
        if hours > approved:
            flag("OT_UNAPPROVED", LABELS[kind] + "加班审批不足")
        if hours > cap:
            flag("OT_CAP", LABELS[kind] + "加班超限")
        overtime[kind] = dict(hours=hours, approved_hours=approved, factor=factor,
                              accepted_hours=accepted, weighted_hours=rounded(weighted_hours, HOUR_UNIT))
    if regular + logged > available * D("24"):
        raise ValueError("实际总工时超过非空岗时段容量")

    if any(row[k] not in ("junior", "senior") for k in ("required_role", "actual_role")):
        raise ValueError("岗位等级无效")
    if row["replacement"] not in ("none", "approved", "unauthorized"):
        raise ValueError("替换状态无效")
    unauthorized = row["replacement"] == "unauthorized"
    mismatch = row["required_role"] == "senior" and row["actual_role"] == "junior"
    excess = max(ZERO, vacant - p["grace_days"])
    if unauthorized:
        flag("REPLACEMENT", "未经授权替换")
    if excess:
        flag("VACANCY", "空岗超过宽限期")
    elif vacant:
        flag("GRACE", "空岗在宽限期内", "WARNING")
    if mismatch:
        flag("MISMATCH", "初级替代高级")
    deductions = dict(replacement=rounded(p["replacement_fee"] if unauthorized else ZERO),
                      vacancy=rounded(excess * p["vacancy_daily_fee"]),
                      mismatch=rounded(p["mismatch_fee"] if mismatch else ZERO))
    billable = regular + weighted
    return dict(id=key, monthly_rate=rounded(rate), regular_hours=rounded(regular, HOUR_UNIT),
                man_months=rounded(regular / standard, "0.000000"),
                overtime=overtime, billable_hours=rounded(billable, HOUR_UNIT),
                billable_man_months=rounded(billable / standard, "0.000000"),
                vacancy_days=vacant, excess_days=excess, deductions=deductions,
                penalties=sum(deductions.values(), ZERO), labor_cost=rounded(cost),
                billable_revenue=rounded(rate * billable / standard))


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 60
        ctx.rounding = ROUND_HALF_UP
        fields(data, "start end staff", "policy")
        start, end = map(read_date, (data["start"], data["end"]))
        if start > end or start.month != end.month or start.year != end.year:
            raise ValueError("须为同一自然月内的有序日期")
        span = D((end - start).days) + D("1")
        p = parameters(data.get("policy", {}))
        if not isinstance(data["staff"], list) or not 1 <= len(data["staff"]) <= 1000:
            raise ValueError("staff 须有 1 至 1000 条记录")
        alerts, seen = [], set()
        rows = [reconcile(row, p, span, seen, alerts) for row in data["staff"]]
        totals = {k: sum((r[k] for r in rows), ZERO)
                  for k in ("billable_revenue", "labor_cost", "penalties")}
        revenue = totals["billable_revenue"]
        profit = revenue - totals["labor_cost"] - totals["penalties"]
        totals["gross_profit"] = profit
        numerator = profit * D("100")
        totals["gross_margin_pct"] = rounded(numerator / revenue, "0.0001") if revenue else None
        if not revenue:
            alerts.append(dict(id=None, level="CRITICAL", code="ZERO_REVENUE",
                               message="收入为零，毛利率不可计算"))
        elif numerator < revenue * p["margin_floor_pct"]:
            alerts.append(dict(id=None, level="CRITICAL", code="LOW_MARGIN",
                               message="项目毛利率低于底线"))
        return dict(title=TITLE, policy_status=POLICY, disclaimer=NOTICE, start=data["start"],
                    end=data["end"], policy=p,
                    standard_hours=rounded(p["standard_workdays"] * p["hours_per_day"], HOUR_UNIT),
                    staff=rows, totals=totals, alerts=alerts)


def build_demo_data():
    base = dict(monthly_rate=26100, labor_cost=18500, required_role="senior",
                actual_role="senior", replacement="none", vacancy_days=0)
    return dict(start="2026-04-01", end="2026-04-30", staff=[
        dict(base, id="S1", workdays="21.75", overtime={"weekday": dict(hours=4, approved_hours=4)}),
        dict(base, id="S2", hours=152, vacancy_days=2, replacement="approved"),
        dict(base, id="S3", hours=112, vacancy_days=6, replacement="unauthorized",
             actual_role="junior", overtime={"weekend": dict(hours=18, approved_hours=17),
                                            "holiday": dict(hours=6, approved_hours=0)})])


def render_markdown(r):
    p, t = r["policy"], r["totals"]
    margin = t["gross_margin_pct"]
    margin_text = fixed(margin) + "%" if margin is not None else "不可计算"
    lines = [f"# {TITLE}", "", NOTICE, "", f"## 核销参数（{POLICY}）", "",
             f"{r['start']} 至 {r['end']}，金额单位为元。每月 {fixed(p['standard_workdays'])} 天，"
             f"每天 {fixed(p['hours_per_day'])} 小时，标准月 {fixed(r['standard_hours'])} 小时。",
             f"空岗宽限 {fixed(p['grace_days'])} 天，超期每日 {fixed(p['vacancy_daily_fee'])}，"
             f"擅换 {fixed(p['replacement_fee'])}，降级 {fixed(p['mismatch_fee'])}。", "",
             "## 项目毛利", "",
             f"收入 {fixed(t['billable_revenue'])}，人工成本 {fixed(t['labor_cost'])}，"
             f"扣款 {fixed(t['penalties'])}，毛利 {fixed(t['gross_profit'])}，毛利率 {margin_text}"
             f"（底线 {fixed(p['margin_floor_pct'])}%）。", "", "## 岗位核销", "",
             "|岗位|常规小时|常规人月|计费人月|收入|成本|擅换扣款|空岗扣款|降级扣款|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in r["staff"]:
        d = row["deductions"]
        lines.append(f"|{row['id']}|{fixed(row['regular_hours'])}|{fixed(row['man_months'])}|"
                     f"{fixed(row['billable_man_months'])}|{fixed(row['billable_revenue'])}|"
                     f"{fixed(row['labor_cost'])}|{fixed(d['replacement'])}|"
                     f"{fixed(d['vacancy'])}|{fixed(d['mismatch'])}|")
    lines += ["", "## 加班复算（小时）", "", "|岗位|类别|申报|审批|上限|核准|系数|折算|",
              "|---|---|---:|---:|---:|---:|---:|---:|"]
    for row in r["staff"]:
        for k, o in row["overtime"].items():
            lines.append(f"|{row['id']}|{LABELS[k]}|{fixed(o['hours'])}|{fixed(o['approved_hours'])}|"
                         f"{fixed(p[k+'_cap'])}|{fixed(o['accepted_hours'])}|{fixed(o['factor'])}|"
                         f"{fixed(o['weighted_hours'])}|")
    lines += ["", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['id'] or '项目'} {a['code']} {a['message']}"
                 for a in r["alerts"])
    return "\n".join(lines if r["alerts"] else lines + ["无预警。"])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def numeric_token(token):
    if not re.fullmatch(r"-?[0-9]{1,9}(?:\.[0-9]{1,4})?", token):
        raise ValueError("仅接受有限普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=numeric_token,
            parse_float=numeric_token, parse_constant=numeric_token, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=fixed, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
