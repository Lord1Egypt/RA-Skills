#!/usr/bin/env python3
"""并购竞价协同盈亏平衡测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "并购竞价协同盈亏平衡测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计结论或投资建议。"
AMOUNTS = ("standalone_value", "bid", "forecast_synergy", "integration_spend")
ZERO = D("0")
CENT = D("0.01")


def parse_token(token):
    if "e" in token.lower() or len(token) > 40:
        raise ValueError("禁止科学计数法或超长数值")
    return D(token)


def reject_constant(_):
    raise ValueError("禁止非有限数值")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_json(text):
    return json.loads(text, parse_int=parse_token, parse_float=parse_token,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    # ASCII 全匹配同时排除控制字符、行分隔符及空白。
    raw = str(value) if not isinstance(value, D) else None
    if raw is not None:
        if len(raw) > 40 or not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", raw):
            raise ValueError(f"{key} 格式错误")
        value = D(raw)
    if not value.is_finite() or value.as_tuple().exponent > 0 or value < ZERO:
        raise ValueError(f"{key} 须为非负有限小数或整数")
    places = 2 if key in AMOUNTS else 12
    if value.as_tuple().exponent < -places:
        raise ValueError(f"{key} 最多 {places} 位小数")
    if key in AMOUNTS and value >= D("1" + "0" * 24):
        raise ValueError(f"{key} 整数部分最多 24 位")
    return value or ZERO


def fields(obj, keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("必须且仅可包含字段 " + ", ".join(keys))


def series(rows, key):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError(f"{key} 需要 1 至 1000 期")
    values = []
    for index, row in enumerate(rows, 1):
        fields(row, ("period_id", "factor"))
        if number(row["period_id"], "period_id") != D(index):
            raise ValueError(f"{key} 期号须从 1 连续递增且不可重复")
        factor = number(row["factor"], "factor")
        if factor > D("1") or (key == "discount_factors" and not factor):
            raise ValueError("爬坡系数应在 [0,1]，折现系数应在 (0,1]")
        values.append(factor)
    return values


def money(value):
    rounded = value.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded.copy_abs() if not rounded else rounded, "f")


def plain(value):
    return format(value.normalize(), "f")


def calculate(data):
    with localcontext() as ctx:
        # 24 位金额整数、最多 3 位期数增量和 26 位乘积小数，保留除法余量。
        ctx.prec = 96
        ctx.rounding = ROUND_HALF_UP
        fields(data, (*AMOUNTS, "ramp_factors", "discount_factors"))
        amounts = {k: number(data[k], k) for k in AMOUNTS}
        ramps = series(data["ramp_factors"], "ramp_factors")
        discounts = series(data["discount_factors"], "discount_factors")
        if len(ramps) != len(discounts):
            raise ValueError("两组期数不匹配")
        periods = []
        unit = ZERO
        for i, (ramp, discount) in enumerate(zip(ramps, discounts), 1):
            weight = ramp * discount
            unit += weight
            periods.append(dict(period_id=i, ramp=plain(ramp), discount=plain(discount),
                                discounted_ramp=plain(weight)))
        if not unit:
            raise ValueError("单位稳态协同现值必须大于零")
        premium = amounts["bid"] - amounts["standalone_value"]
        cost = premium + amounts["integration_spend"]
        required = max(cost, ZERO) / unit
        forecast = amounts["forecast_synergy"]
        pv = forecast * unit
        # 用精确乘积比较，避免除法和展示舍入改变临界判断。
        margin = pv - max(cost, ZERO)
        status = "CRITICAL" if margin < ZERO else "WARNING" if not margin else "OK"
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, status=status,
                    **{k: money(v) for k, v in amounts.items()},
                    premium=money(premium), premium_plus_integration=money(cost),
                    unit_synergy_pv=plain(unit), required_synergy=money(required),
                    synergy_gap=money(forecast - required), forecast_pv=money(pv),
                    net_pv=money(pv - cost), periods=periods)


def build_demo_data():
    return dict(standalone_value=10000000, bid=11200000, integration_spend=300000,
                forecast_synergy=800000,
                ramp_factors=[dict(period_id=1, factor="0.5"), dict(period_id=2, factor=1)],
                discount_factors=[dict(period_id=1, factor="0.9"), dict(period_id=2, factor="0.8")])


def render_markdown(r):
    result = {"OK": "预测高于门槛", "WARNING": "预测恰达门槛", "CRITICAL": "预测低于门槛"}
    lines = [f"# {TITLE}", "", r["disclaimer"], "", f"判断规则为{POLICY}，金额单位为元。",
             "", f"**{r['status']}**　{result[r['status']]}（按未舍入值判断）",
             "", "## 竞价与协同", "",
             f"独立价值 {r['standalone_value']}，出价 {r['bid']}，溢价 {r['premium']}。",
             f"整合支出 {r['integration_spend']}，溢价加整合支出 {r['premium_plus_integration']}。",
             "", f"单位稳态协同现值 {r['unit_synergy_pv']}，每期所需稳态协同 **{r['required_synergy']}**。",
             f"每期预测 {r['forecast_synergy']}，预测减门槛 {r['synergy_gap']}。",
             f"预测协同现值 {r['forecast_pv']}，扣除溢价及整合支出后净现值 {r['net_pv']}。",
             "", "## 分期复核", "", "|期号|爬坡系数|折现系数|折现后爬坡系数|", "|---:|---:|---:|---:|"]
    lines.extend("|{period_id}|{ramp}|{discount}|{discounted_ramp}|".format(**p)
                 for p in r["periods"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="CRITICAL 时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == Path("-") else args.input.read_bytes()
            data = load_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
