#!/usr/bin/env python3
"""园区光伏、储能经济性及减排量情景测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "园区屋顶光伏/BIPV 发电量、峰谷套利光储充收益与二氧化碳减排量确定性测算器"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作情景测算辅助工具，不构成最终审计、减排认证或投资结论。"
ZERO, ONE = D("0"), D("1")
LIMIT = D("1000000000000")
ROOT = "years capex annual_opex self_price feed_price grid_emission_factor arrays"
PV = "id kwp sun_hours pr self_ratio degradation"
BATTERY = "kwh dod efficiency cycles_per_day degradation peak_price valley_price"


def fields(obj, required, optional=""):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional.split()):
        raise ValueError(f"字段缺失或多余，必填 {required}，可选 {optional or '无'}")


def number(value, key, upper=LIMIT, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 应为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,12})(?:\.[0-9]{1,8})?", value):
        raise ValueError(f"{key} 十进制格式无效")
    n = D(value)
    if (not n.is_finite() or n.as_tuple().exponent < -8 or
            not ZERO <= n <= upper or (positive and not n)):
        raise ValueError(f"{key} 超出允许范围或精度")
    return n if n else ZERO


def validate(data):
    fields(data, ROOT, "battery")
    years = data["years"]
    if type(years) is not int or not ONE <= D(years) <= D("100"):
        raise ValueError("years 应为 1 至 100 的整数")
    arrays = data["arrays"]
    if not isinstance(arrays, list) or not 1 <= len(arrays) <= 1000:
        raise ValueError("arrays 需要 1 至 1000 条记录")
    params = {k: number(data[k], k) for k in ROOT.split()[1:-1]}
    seen = set()
    panels = []
    for row in arrays:
        fields(row, PV)
        name = row["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,31}", name):
            raise ValueError("阵列 id 格式无效")
        if name in seen:
            raise ValueError("阵列 id 重复")
        seen.add(name)
        panels.append(dict(kwp=number(row["kwp"], "kwp", positive=True),
                           sun_hours=number(row["sun_hours"], "sun_hours", D("8760")),
                           pr=number(row["pr"], "pr", ONE, True),
                           self_ratio=number(row["self_ratio"], "self_ratio", ONE),
                           degradation=number(row["degradation"], "degradation", ONE)))
    battery = None
    if "battery" in data:
        b = data["battery"]
        fields(b, BATTERY)
        battery = dict(kwh=number(b["kwh"], "kwh", positive=True),
                       dod=number(b["dod"], "dod", ONE, True),
                       efficiency=number(b["efficiency"], "efficiency", ONE, True),
                       cycles_per_day=number(b["cycles_per_day"], "cycles_per_day", D("24")),
                       degradation=number(b["degradation"], "degradation", ONE),
                       peak_price=number(b["peak_price"], "peak_price"),
                       valley_price=number(b["valley_price"], "valley_price"))
    for asset in panels + ([battery] if battery else []):
        if asset["degradation"] * (D(years) - ONE) > ONE:
            raise ValueError("测算期内线性衰减会使容量为负")
    return years, params, panels, battery


def fixed(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def calculate(data):
    with localcontext() as ctx:
        # 最长乘积的小数位不超过 48，保留额外精度供回收期除法使用。
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        years, p, panels, b = validate(data)
        balance = -p["capex"]
        payback = None if balance else ZERO
        fraction = None
        alerts = []
        if b and b["cycles_per_day"]:
            spread = b["peak_price"] * b["efficiency"] - b["valley_price"]
            if spread < ZERO:
                alerts.append(dict(level="CRITICAL", code="NEGATIVE_SPREAD",
                                   message="计入往返损耗后，峰时收益低于谷时购电成本。"))
            elif not spread:
                alerts.append(dict(level="WARN", code="ZERO_SPREAD",
                                   message="计入往返损耗后，套利价差为零。"))
        rows = []
        totals = {}
        for year in range(1, years + 1):
            age = D(year) - ONE
            pv = used = ZERO
            for a in panels:
                generation = (a["kwp"] * a["sun_hours"] * a["pr"]
                              * (ONE - age * a["degradation"]))
                pv += generation
                used += generation * a["self_ratio"]
            feed = pv - used
            savings = used * p["self_price"]
            sales = feed * p["feed_price"]
            charge = discharge = cost = benefit = ZERO
            if b:
                charge = (b["kwh"] * (ONE - age * b["degradation"]) * b["dod"]
                          * b["cycles_per_day"] * D("365"))
                discharge = charge * b["efficiency"]
                cost = charge * b["valley_price"]
                benefit = discharge * b["peak_price"]
            arbitrage = benefit - cost
            net = savings + sales + arbitrage - p["annual_opex"]
            before = balance
            balance += net
            if payback is None and balance >= ZERO:
                # 首次跨零必有 before < 0、net > 0。
                fraction = dict(full_years=year - 1, unrecovered=fixed(-before),
                                recovery_year_net=fixed(net))
                payback = age + (-before / net)
            amounts = dict(pv_kwh=pv, self_kwh=used, feed_kwh=feed,
                           self_savings=savings, feed_revenue=sales,
                           charge_kwh=charge, discharge_kwh=discharge,
                           charge_cost=cost, discharge_value=benefit,
                           storage_net=arbitrage, net_cashflow=net,
                           co2_kg=pv * p["grid_emission_factor"])
            for key, amount in amounts.items():
                totals[key] = totals.get(key, ZERO) + amount
            rows.append(dict(year=year, **{k: fixed(v) for k, v in amounts.items()},
                             cumulative_cashflow=fixed(balance)))
        if payback is None:
            alerts.append(dict(level="WARN", code="NO_PAYBACK", message="测算期内未回本。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    **{k: fixed(v) for k, v in p.items()}, annual=rows,
                    totals={k: fixed(v) for k, v in totals.items()},
                    cumulative_cashflow=fixed(balance), payback_exact=fraction,
                    payback_years=None if payback is None else fixed(
                        payback.quantize(D("0.00000001"), rounding=ROUND_HALF_UP)),
                    alerts=alerts)


def render_markdown(r):
    period = r["payback_years"]
    period = "期内未回本" if period is None else period + " 年"
    t = r["totals"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"情景参数及预警规则均为{POLICY}，电网排放因子 {r['grid_emission_factor']} kg CO₂/kWh。",
             f"初始投资 {r['capex']} 元，年运维 {r['annual_opex']} 元。",
             f"自用电价 {r['self_price']} 元/kWh，上网电价 {r['feed_price']} 元/kWh。",
             "", "## 测算汇总", "",
             f"静态回收期 **{period}**，期末累计净现金流 **{r['cumulative_cashflow']} 元**。",
             f"累计光伏发电 {t['pv_kwh']} kWh，储能套利 {t['storage_net']} 元，"
             f"光伏减排 {t['co2_kg']} kg CO₂（不重复计储能放电）。", "", "## 风险提示", ""]
    if not r["alerts"]:
        lines.append("无预警。")
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} {a['message']}")
    lines += ["", "## 年度明细（电量 kWh，金额元，减排 kg CO₂）", "",
              "|年|发电|自用|上网|自用节省|上网收益|谷充|峰放|充电成本|放电价值|套利净额|净现金流|累计净现金流|减排|",
              "|" + "---:|" * 14]
    for row in r["annual"]:
        lines.append("|" + "|".join(str(row[k]) for k in (
            "year pv_kwh self_kwh feed_kwh self_savings feed_revenue charge_kwh "
            "discharge_kwh charge_cost discharge_value storage_net net_cashflow "
            "cumulative_cashflow co2_kg").split()) + "|")
    return "\n".join(lines)


def build_demo_data():
    return dict(years=5, capex=3200000, annual_opex=35000, self_price="0.86",
                feed_price="0.35", grid_emission_factor="0.55",
                arrays=[dict(id="Roof_A", kwp=600, sun_hours=1200, pr="0.82",
                             self_ratio="0.8", degradation="0.005"),
                        dict(id="BIPV_B", kwp=200, sun_hours=980, pr="0.75",
                             self_ratio="0.6", degradation="0.008")],
                battery=dict(kwh=500, dod="0.9", efficiency="0.85", cycles_per_day=1,
                             degradation="0.02", peak_price="0.6", valley_price="0.52"))


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_decimal(token):
    return number(token, "JSON 数值")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            data = json.loads(args.input.read_text(encoding="utf-8-sig"),
                              parse_float=parse_decimal, parse_constant=parse_decimal,
                              object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, RecursionError, DecimalException, json.JSONDecodeError):
        print("[ERROR] 无法读取有效的 UTF-8 JSON 输入", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
