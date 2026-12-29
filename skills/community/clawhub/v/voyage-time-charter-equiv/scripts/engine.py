#!/usr/bin/env python3
"""船舶航次等价期租收益核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "船舶航次等价期租收益核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作航次测算辅助工具，不构成最终审计结论或租船建议。"
ZERO = D("0")
DAY = D("24")
CENT = D("0.01")
UNIT = D("0.000001")
ROOT = "legs port_days fuel_price fees freight commission_rate daily_hire"
LEG = "id nautical_miles knots daily_burn"


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys.split()):
        raise ValueError(f"对象必须且仅可包含 {keys}")


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, str, D)):
        raise ValueError(f"{key} 必须是十进制数")
    raw = str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,6})?", raw):
        raise ValueError(f"{key} 格式无效，整数最多18位，小数最多6位")
    n = D(raw)
    if n < ZERO:
        raise ValueError(f"{key} 不得为负")
    return n or ZERO


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("不接受科学计数法")
    return number(raw, "JSON 数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(text):
    return json.loads(text, parse_float=token, parse_int=token,
                      parse_constant=token, object_pairs_hook=unique_object)


def display(value, unit=UNIT):
    rounded = value.quantize(unit, rounding=ROUND_HALF_UP)
    return format(rounded, "f").rstrip("0").rstrip(".") if rounded else "0"


def calculate(data):
    fields(data, ROOT)
    legs = data["legs"]
    if not isinstance(legs, list) or not 1 <= len(legs) <= 100:
        raise ValueError("legs 需要 1 至 100 个航段")
    with localcontext() as ctx:
        # 每个分母最多 26 位有效数字，另留空间给金额乘积、求和及舍入。
        ctx.prec = 26 * len(legs) + 160
        ctx.rounding = ROUND_HALF_UP
        return voyage(data, legs)


def voyage(data, legs):
    values = {k: number(data[k], k) for k in ROOT.split()[1:]}
    rate = values["commission_rate"]
    if rate > D("1"):
        raise ValueError("commission_rate 不得超过 1")
    seen = set()
    rows = []
    sea = burn = ZERO
    base = D("1")
    for leg in legs:
        fields(leg, LEG)
        key = leg["id"]
        if not isinstance(key, str) or not re.fullmatch(r"[\w-]{1,64}", key):
            raise ValueError("航段 id 限 1 至 64 个字母、数字、下划线或短横线")
        if key in seen:
            raise ValueError("航段 id 重复")
        seen.add(key)
        miles, knots, daily = (number(leg[k], k) for k in LEG.split()[1:])
        if not miles or not knots:
            raise ValueError("航程与航速均须大于 0")
        divisor = knots * DAY
        # 以共同分母累计天数和耗油量，循环小数仅在展示时做除法。
        sea = sea * divisor + miles * base
        burn = burn * divisor + miles * daily * base
        base *= divisor
        rows.append(dict(id=key, nautical_miles=display(miles), knots=display(knots),
                         daily_burn=display(daily), sea_days=display(miles / divisor),
                         fuel_tons=display(miles * daily / divisor)))

    duration = sea + values["port_days"] * base
    if duration <= ZERO:
        raise ValueError("航次总天数须为正")
    commission = values["freight"] * rate
    fuel = burn * values["fuel_price"]
    net = (values["freight"] - values["fees"] - commission) * base - fuel
    gap = net - values["daily_hire"] * duration
    alerts = []
    if gap < ZERO:
        alerts.append(dict(level="CRITICAL", code="BELOW_HIRE", message="等价期租收益低于日租。"))
    elif gap == ZERO:
        alerts.append(dict(level="WARNING", code="AT_HIRE", message="等价期租收益与日租持平。"))
    return dict(skill_id="341_voyage_time_charter_equiv", policy=POLICY, disclaimer=NOTICE,
                legs=rows, **{k: display(v) for k, v in values.items()},
                sea_days=display(sea / base), total_days=display(duration / base),
                fuel_tons=display(burn / base), fuel_cost=display(fuel / base, CENT),
                commission=display(commission, CENT), net_proceeds=display(net / base, CENT),
                tce=display(net / duration, CENT), daily_gap=display(gap / duration, CENT),
                alerts=alerts)


def build_demo_data():
    return dict(legs=[dict(id="A", nautical_miles=1440, knots=12, daily_burn=24),
                      dict(id="B", nautical_miles=720, knots=10, daily_burn=20)],
                port_days=2, fuel_price=600, fees=18000, freight=250000,
                commission_rate="0.04", daily_hire=12000)


def render_markdown(r):
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"日租比较规则为{r['policy']}。",
             "", "## 日收益比较", "",
             f"等价期租收益 **{r['tce']}**，日租 {r['daily_hire']}，每日差额 {r['daily_gap']}。",
             "按未舍入值判断，金额沿用输入币种。", ""]
    for a in r["alerts"]:
        lines.append(f"- **{a['level']}** {a['code']} {a['message']}")
    if not r["alerts"]:
        lines.append("等价期租收益高于日租，无预警。")
    lines += ["", "## 航段明细", "", "|航段|海里|节|日耗油（吨）|海上天数|耗油（吨）|",
              "|---|---:|---:|---:|---:|---:|"]
    for leg in r["legs"]:
        lines.append("|" + "|".join(leg.values()) + "|")
    lines += ["", f"海上 {r['sea_days']} 天，在港 {r['port_days']} 天，合计 {r['total_days']} 天。",
              "", "## 航次收支", "",
              f"- 运费 {r['freight']}，佣金率 {r['commission_rate']}，佣金 {r['commission']}",
              f"- 海上耗油 {r['fuel_tons']} 吨，每吨 {r['fuel_price']}，燃油费 {r['fuel_cost']}",
              f"- 其他费用 {r['fees']}，净收益 **{r['net_proceeds']}**"]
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
    parser.add_argument("--strict-exit", action="store_true", help="严重预警返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for a in report["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
