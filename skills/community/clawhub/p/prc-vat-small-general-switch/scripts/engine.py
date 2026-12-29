#!/usr/bin/env python3
"""增值税身份、专票报价与现金利润情景测算。"""

import argparse
import json
import re
import sys
from datetime import date
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "中国企业增值税小规模纳税人 vs 一般纳税人（500 万红线）税负临界点与进项抵扣比选器"
POLICY = "全部税率、减免及门槛均为拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不用于正式纳税申报或最终审计。登记条件、优惠和抵扣资格须另行核实。"
ZERO, ONE, H = D("0"), D("1"), D("100")
WARN, CAP = D("4500000"), D("5000000")
CITY, EDU, LOCAL, RELIEF = D(".07"), D(".03"), D(".02"), D(".50")
SUR = CITY + EDU + LOCAL
RATES = (D("13"), D("9"), D("6"))
LABEL = {"small": "小规模", "general": "一般", "tie": "持平"}
STATUS = {"OK": "低于预警线", "WARN": "接近或达到上限，准备登记复核",
          "CRITICAL": "超过上限，模型触发强制转一般纳税人，立即复核登记义务"}


class ValueConflict(ValueError):
    """各字段单独有效，但取值组合冲突。"""


def fixed(n, unit="0.01"):
    value = n.quantize(D(unit), rounding=ROUND_HALF_UP)
    return format(value if value else abs(value), "f")


def exact(n):
    return format(n if n else ZERO, "f")


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段须恰为 {names}")


def number(v, key, percent=False):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError(f"{key} 须为十进制数")
    pattern = r"-?(?:0|[1-9][0-9]{0,14})(?:\.[0-9]{1,%d})?" % (6 if percent else 2)
    if not re.fullmatch(pattern, str(v)):
        raise ValueError(f"{key} 格式或精度无效")
    n = D(v)
    if n < ZERO or (percent and n > H):
        raise ValueError(f"{key} 超出范围")
    return abs(n)


def radar(rows):
    if not isinstance(rows, list) or len(rows) < 12:
        raise ValueError("至少提供连续12个月")
    previous = None
    amounts = []
    for row in rows:
        fields(row, "month taxable_sales")
        month = row["month"]
        if not isinstance(month, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}", month):
            raise ValueError("月份须为 YYYY-MM")
        dt = date.fromisoformat(month + "-01")
        index = dt.year * 12 + dt.month
        if previous is not None and index != previous + 1:
            raise ValueError("月份标识重复、乱序或不连续")
        previous = index
        amounts.append(number(row["taxable_sales"], "taxable_sales"))
    total = sum(amounts[-12:], ZERO)
    level = "CRITICAL" if total > CAP else "WARN" if total >= WARN else "OK"
    return dict(start=rows[-12]["month"], end=rows[-1]["month"], sales=fixed(total),
                warn_at=fixed(WARN), cap=fixed(CAP), headroom=fixed(CAP-total),
                level=level, message=STATUS[level])


def indifference(output, small_total, capacity):
    # (output - capacity * r) * (1 + SUR) = small_total
    numerator = output * (ONE + SUR) - small_total
    denominator = capacity * (ONE + SUR)
    reachable = ZERO <= numerator <= denominator and denominator > ZERO
    pct = fixed(H * numerator / denominator, "0.000001") if denominator else None
    return dict(numerator=exact(numerator), denominator=exact(denominator),
                ratio_pct=pct, reachable=reachable)


def scenario(sales, rate, credit, cost, multiplier):
    output = sales * rate
    vat = max(ZERO, output - credit)
    base = vat * multiplier
    total = vat + base * SUR
    gross = sales + output
    profit = gross - cost - total
    row = dict(rate_pct=fixed(rate * H), gross_quote=fixed(gross), output_vat=fixed(output),
               input_credit=fixed(credit), unused_credit=fixed(max(ZERO, credit-output)),
               vat=fixed(vat), urban=fixed(base*CITY), education=fixed(base*EDU),
               local_education=fixed(base*LOCAL), surtax=fixed(base*SUR),
               tax_total=fixed(total), cash_profit=fixed(profit))
    return row, total, profit


def calculate(data):
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 80, ROUND_HALF_UP
        fields(data, "sales purchases other_cost input_rate_pct deductible_pct months")
        window = radar(data["months"])
        sales, purchases, other = (number(data[k], k) for k in ("sales", "purchases", "other_cost"))
        if not sales:
            raise ValueError("sales 须大于零")
        rate = number(data["input_rate_pct"], "input_rate_pct", True)
        if rate not in RATES:
            raise ValueError("采购税率须为 13、9 或 6")
        ratio = number(data["deductible_pct"], "deductible_pct", True)
        if purchases == ZERO and ratio > ZERO:
            raise ValueConflict("无采购时抵扣比例须为零")
        capacity = purchases * rate / H
        credit = capacity * ratio / H
        cost = purchases + capacity + other
        pairs = []
        for g in RATES:
            general, gt, gp = scenario(sales, g/H, credit, cost, ONE)
            for s in (D("1"), D("3")):
                small, st, sp = scenario(sales, s/H, ZERO, cost, ONE-RELIEF)
                delta = gp - sp
                winner = "general" if delta > ZERO else "small" if delta < ZERO else "tie"
                pairs.append(dict(
                    general=general, small=small,
                    break_even=indifference(sales*g/H, st, capacity),
                    small_discount=fixed(sales*(g-s)/H),
                    general_minus_small_tax=fixed(gt-st),
                    general_minus_small_profit=fixed(delta), profit_leader=winner))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, radar=window,
                    assumptions=dict(sales=fixed(sales), purchases=fixed(purchases),
                                     other_cost=fixed(other), input_rate_pct=fixed(rate),
                                     deductible_pct=fixed(ratio, "0.000001"), cash_cost=fixed(cost),
                                     urban_pct=fixed(CITY*H), education_pct=fixed(EDU*H),
                                     local_education_pct=fixed(LOCAL*H), small_relief_pct=fixed(RELIEF*H)),
                    comparisons=pairs)


def build_demo_data():
    return dict(sales=500000, purchases=380000, other_cost=40000, input_rate_pct=13,
                deductible_pct=80, months=[
                    dict(month=f"2025-{m:02d}", taxable_sales=420000) for m in range(1, 13)])


def render_markdown(r):
    w, a = r["radar"], r["assumptions"]
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "", "## 近12个月登记雷达",
             f"**{w['level']}**　{w['message']}。{w['start']} 至 {w['end']} 累计 {w['sales']} 元，"
             f"预警线 {w['warn_at']}，上限 {w['cap']}，剩余额度 {w['headroom']} 元。",
             "", "## 专票同等客户净成本比选（元）",
             f"不含税销售 {a['sales']}，采购 {a['purchases']}，进项税率 {a['input_rate_pct']}%，"
             f"可抵扣采购占比 {a['deductible_pct']}%，总现金成本 {a['cash_cost']}。",
             f"城建、教育及地方教育附加分别按 {a['urban_pct']}%、{a['education_pct']}%、"
             f"{a['local_education_pct']}%，小规模附加减免 {a['small_relief_pct']}%。",
             "", "|身份|含税报价|销项或征收额|可抵进项|未用进项|应缴增值税|城建|教育|地方教育|税费合计|现金利润|",
             "|---|" + "---:|"*10]
    seen = set()
    for p in r["comparisons"]:
        for k in ("general", "small"):
            row = p[k]
            if row["rate_pct"] in seen:
                continue
            seen.add(row["rate_pct"])
            values = [row[key] for key in ("gross_quote", "output_vat", "input_credit", "unused_credit",
                      "vat", "urban", "education", "local_education", "tax_total", "cash_profit")]
            lines.append(f"|{LABEL[k]} {row['rate_pct']}%|" + "|".join(values) + "|")
    lines += ["", "## 抵扣临界点与调价", "", "|一般 / 小规模|临界采购占比|小规模降价|一般减小规模税费|一般减小规模利润|利润较高方|",
              "|---|---:|---:|---:|---:|---|"]
    for p in r["comparisons"]:
        b = p["break_even"]
        point = "无采购" if b["ratio_pct"] is None else b["ratio_pct"] + "%"
        if not b["reachable"]:
            point += "（不可达）"
        lines.append(f"|{p['general']['rate_pct']}% / {p['small']['rate_pct']}%|{point}|"
                     f"{p['small_discount']}|{p['general_minus_small_tax']}|"
                     f"{p['general_minus_small_profit']}|{LABEL[p['profit_leader']]}|")
    return "\n".join(lines + ["", "假设客户全额抵扣。利润已扣增值税及附加，未扣所得税。"
                              "按未舍入值比较，超限时小规模仅作假设对照。"])


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def literal(token):
    if len(token) > 23 or "e" in token.lower() or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("仅接受普通十进制数")
    return D(token)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="超限或数值冲突返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_int=literal, parse_float=literal,
            parse_constant=literal, object_pairs_hook=unique_object)
        report = calculate(data)
    except (OSError, UnicodeError, DecimalException, RecursionError):
        print("[ERROR] 无法读取文件或解析输入", file=sys.stderr)
        return 1
    except ValueConflict as exc:
        print(f"[ERROR] 数值冲突，{exc}", file=sys.stderr)
        return 2 if args.strict_exit else 1
    except ValueError as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and report["radar"]["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
