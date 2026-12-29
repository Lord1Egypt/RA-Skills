#!/usr/bin/env python3
"""集中式风光 PPA 月度结算与全寿命经济性复核。"""

import argparse
import calendar
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "风电/光伏 PPA 购电协议弃风弃光率（Curtailment）、容量因子与平准化度电成本（LCOE）核算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "本工具仅辅助核算，不构成最终审计结论或授信意见。"
ZERO, ONE, TOL = D("0"), D("1"), D("0.01")
PARAMS = ("nameplate_mw year1_potential_mwh capex annual_opex wacc degradation "
          "tariff cpi annual_debt_service min_dscr curtailment_cap")
ENERGY = "actual_mwh curtailed_mwh potential_mwh deemed_cap_mwh invoice_mwh"


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -8 <= value.as_tuple().exponent <= 16:
            raise ValueError(f"{key} 数值无效")
    elif not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,8})?", str(value)):
        raise ValueError(f"{key} 数字格式无效")
    n = D(value)
    if n < ZERO or n >= D("1e16"):
        raise ValueError(f"{key} 越界")
    return n or ZERO


def read_fields(obj, names, extra):
    if not isinstance(obj, dict) or set(obj) != set((names + " " + extra).split()):
        raise ValueError(f"须且仅可提供 {names} {extra}")
    return {k: number(obj[k], k) for k in names.split()}


def fmt(n, *, energy=False):
    rounded = n.quantize(D("0.00000001"), rounding=ROUND_HALF_UP)
    # 极小正电量若按八位小数显示为零，改保留八位有效数字。
    if energy and n > ZERO and not rounded:
        rounded = n.quantize(ONE.scaleb(n.adjusted() - 7), rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def formatted(**values):
    return {key: fmt(value, energy=key.endswith("_mwh")) for key, value in values.items()}


def settle(rows, p, alerts):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 300:
        raise ValueError("months 需要 1 至 300 个结算月")
    actual = potential = deemed = hours = ZERO
    last = ""
    results = []
    for row in rows:
        e = read_fields(row, ENERGY, "month")
        month = row["month"]
        if (not isinstance(month, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month)
                or month.startswith("0000") or month <= last):
            raise ValueError("month 必须为有效 YYYY-MM，唯一且严格递增")
        last = month
        days = calendar.monthrange(int(month[:4]), int(month[5:]))[1]
        h = D(days) * D("24")
        a, c, g = e["actual_mwh"], e["curtailed_mwh"], e["potential_mwh"]
        if not ZERO < g <= h * p["nameplate_mw"] or a + c != g:
            raise ValueError(f"{month} 电量不守恒或潜在电量越界")
        d = min(c, e["deemed_cap_mwh"])
        variance = e["invoice_mwh"] - a - d
        if abs(variance) > TOL:
            alerts.append(("CRITICAL", "INVOICE_VARIANCE", month, "发票电量绝对偏差超过 0.01 MWh"))
        if c > g * p["curtailment_cap"]:
            alerts.append(("CRITICAL", "CURTAILMENT_CAP", month, "月弃电率超过融资上限"))
        if c > d:
            alerts.append(("WARNING", "UNCOMPENSATED", month, "存在无补偿弃电"))
        results.append(dict(month=month, **formatted(
            hours=h, **e, net_capacity_factor=a / (h * p["nameplate_mw"]),
            curtailment_rate=c / g, deemed_mwh=d, uncompensated_mwh=c-d,
            payable_mwh=a+d, variance_mwh=variance)))
        actual += a
        potential += g
        deemed += d
        hours += h
    if not actual:
        raise ValueError("样本总实发为零，无法核算 LCOE")
    summary = formatted(actual_mwh=actual, potential_mwh=potential, deemed_mwh=deemed,
                        net_capacity_factor=actual / (hours * p["nameplate_mw"]),
                        curtailment_rate=(potential-actual) / potential)
    return results, summary, actual, potential, deemed


def economics(p, life, actual, potential, deemed, alerts):
    # 统一乘以 (1+WACC)^寿命 和样本潜在电量，消除折现及样本比例的循环小数。
    base = ONE + p["wacc"]
    scale = base ** life
    cost = p["capex"] * scale
    energy = ZERO
    schedule = []
    for year in range(1, life + 1):
        gross = p["year1_potential_mwh"] * (ONE - p["degradation"]) ** (year - 1)
        tariff = p["tariff"] * (ONE + p["cpi"]) ** (year - 1)
        weight = base ** (life - year)
        cost += p["annual_opex"] * weight
        energy += gross * actual * weight
        schedule.append((year, gross, tariff))
    lcoe = cost * potential / energy
    years = []
    for year, gross, tariff in schedule:
        revenue = gross * (actual + deemed) * tariff
        cash = revenue - p["annual_opex"] * potential
        debt = p["annual_debt_service"] * potential
        if tariff * energy < cost * potential:
            alerts.append(("CRITICAL", "NEGATIVE_MARGIN", str(year), "电价低于 LCOE"))
        if cash < p["min_dscr"] * debt:
            alerts.append(("CRITICAL", "LOW_DSCR", str(year), "偿债覆盖率低于下限"))
        years.append(dict(year=year, **formatted(
            generation_mwh=gross * actual / potential,
            payable_mwh=gross * (actual + deemed) / potential, tariff=tariff,
            margin=tariff-lcoe, revenue=revenue / potential, dscr=cash / debt)))
    return formatted(pv_cost=cost / scale, pv_generation_mwh=energy / (scale * potential),
                     lcoe=lcoe), years


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 800
        ctx.rounding = ROUND_HALF_UP
        p = read_fields(data, PARAMS, "life_years months")
        life = data["life_years"]
        if type(life) is not int or not 20 <= life <= 25:
            raise ValueError("life_years 须为 20 至 25 的整数")
        for k in ("nameplate_mw", "year1_potential_mwh", "annual_debt_service", "min_dscr"):
            if not p[k]:
                raise ValueError(f"{k} 须为正")
        if p["year1_potential_mwh"] > p["nameplate_mw"] * D("8760"):
            raise ValueError("首年潜在发电超过装机上限")
        if p["degradation"] >= ONE or max(p["curtailment_cap"], p["wacc"], p["cpi"]) > ONE:
            raise ValueError("比率不得超过 1，衰减率须小于 1")
        alerts = []
        months, summary, a, g, d = settle(data["months"], p, alerts)
        totals, years = economics(p, life, a, g, d, alerts)
        return dict(policy=POLICY, disclaimer=NOTICE,
                    parameters=dict(life_years=life, **formatted(**p, tolerance_mwh=TOL)),
                    months=months, summary=summary, economics=totals, years=years,
                    alerts=[dict(level=l, code=c, period=t, message=m) for l, c, t, m in alerts])


def build_demo_data():
    return dict(nameplate_mw=100, year1_potential_mwh=240000, capex=400000000,
                annual_opex=9000000, wacc="0.06", degradation="0.005", life_years=25,
                tariff=260, cpi="0.02", annual_debt_service=35000000, min_dscr="1.2",
                curtailment_cap="0.08", months=[
                    dict(month="2024-01", actual_mwh=19500, curtailed_mwh=500,
                         potential_mwh=20000, deemed_cap_mwh=600, invoice_mwh=20000),
                    dict(month="2024-02", actual_mwh=17000, curtailed_mwh=3000,
                         potential_mwh=20000, deemed_cap_mwh=800, invoice_mwh=17801)])


def render_markdown(r):
    p, s, e = r["parameters"], r["summary"], r["economics"]
    lines = [f"# {TITLE}", "", NOTICE, "", f"参数及阈值均为{POLICY}。比率以小数表示。",
             f"月弃电率上限 {p['curtailment_cap']}，对账容差 {p['tolerance_mwh']} MWh，"
             f"DSCR 下限 {p['min_dscr']}。", "", "## 风险提示", ""]
    for a in r["alerts"]:
        period = a["period"] if "-" in a["period"] else f"第 {a['period']} 年"
        lines.append(f"- **{a['level']}** {period} {a['code']} {a['message']}")
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 月度结算（MWh）", "",
              f"装机 {p['nameplate_mw']} MW，综合容量因子 {s['net_capacity_factor']}，"
              f"综合弃电率 {s['curtailment_rate']}。", "",
              "|月份|小时|实发|潜在|弃电|净容量因子|弃电率|补偿上限|视同发电|无补偿|应结|发票|偏差|",
              "|" + "---:|" * 13]
    keys = ("month hours actual_mwh potential_mwh curtailed_mwh net_capacity_factor "
            "curtailment_rate deemed_cap_mwh deemed_mwh uncompensated_mwh payable_mwh "
            "invoice_mwh variance_mwh").split()
    for row in r["months"]:
        lines.append("|" + "|".join(row[k] for k in keys) + "|")
    lines += ["", "## 全寿命成本与偿债压力", "",
              f"成本现值 {e['pv_cost']} 元，折现实发 {e['pv_generation_mwh']} MWh，"
              f"**LCOE {e['lcoe']} 元/MWh**。", "",
              f"WACC {p['wacc']}，年衰减率 {p['degradation']}，CPI {p['cpi']}。"
              "按样本电量比例外推，视同发电仅计收入。", "",
              "|年|实发 MWh|应结 MWh|电价 元/MWh|价差 元/MWh|收入 元|DSCR|",
              "|" + "---:|" * 7]
    for row in r["years"]:
        lines.append("|" + "|".join(map(str, row.values())) + "|")
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def decimal_token(token):
    if not re.fullmatch(r"-?[0-9]{1,16}\.[0-9]{1,8}", token):
        raise ValueError("仅接受普通十进制小数")
    return D(token)


def input_path(value):
    if any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f for c in value):
        raise argparse.ArgumentTypeError("输入路径不得含控制字符")
    return Path(value)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=input_path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
            parse_float=decimal_token, parse_constant=decimal_token)
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
