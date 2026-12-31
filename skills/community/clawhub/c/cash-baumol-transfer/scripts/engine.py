#!/usr/bin/env python3
"""资金归集最优划拨批量。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path


TITLE = "资金归集最优划拨批量"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作资金测算辅助工具，不构成最终审计结论或划拨指令。"
FIELDS = ("D", "F", "r", "L", "days")
TWO = Decimal("2")
CENT = Decimal("0.01")


def parse_token(token):
    if "e" in token or "E" in token or not re.fullmatch(r"-?[0-9]{1,36}(?:\.[0-9]{1,18})?", token):
        raise ValueError("仅接受普通十进制数，整数最多 36 位，小数最多 18 位")
    value = Decimal(token)
    return value if value else Decimal("0")


def positive(value, key):
    if isinstance(value, bool) or not isinstance(value, (int, str, Decimal)):
        raise ValueError(f"{key} 须为正数")
    number = parse_token(str(value)) if not isinstance(value, Decimal) else value
    if (not number.is_finite() or number <= 0 or number.adjusted() >= 36
            or number.as_tuple().exponent < -18):
        raise ValueError(f"{key} 须为有效正数")
    return number


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def read_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=parse_token,
                      parse_int=parse_token, parse_constant=parse_token,
                      object_pairs_hook=unique_object)


def plain(value):
    return format(value.normalize(), "f") if value else "0"


def money(value):
    rounded = value.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(rounded if rounded else abs(rounded), "f")


def scenario(row, identifier):
    if not isinstance(row, dict) or set(row) - {"id"} != set(FIELDS):
        raise ValueError("情景须提供 D、F、r、L、days，仅可另附 id")
    need, fee, rate, step, days = values = [positive(row[k], k) for k in FIELDS]
    if days != days.to_integral_value():
        raise ValueError("days 须为正整数")

    product = need * fee
    target = TWO * product
    continuous = (target / rate).sqrt()
    lower = (continuous // step) * step
    # 用平方关系核对边界，避免开方近似使整倍数落入相邻区间。
    if rate * lower * lower > target:
        lower -= step
    elif rate * (lower + step) ** 2 <= target:
        lower += step
    lots = [lower] if lower else []
    if rate * lower * lower < target:
        lots.append(lower + step)

    def cost(q):
        return product / q + rate * q / TWO

    # 正批量下，较大批量严格胜出的充要条件为 2DF > r*q1*q2。
    best = lots[-1] if target > rate * lots[0] * lots[-1] else lots[0]
    daily = days * fee + rate * need / (TWO * days)
    # 通分后求差，避免循环小数抵消误差和展示金额二次舍入。
    difference = (days * best - need) * (TWO * days * fee - rate * best)
    savings = difference / (TWO * days * best)
    alerts = []
    if difference < 0:
        alerts.append(dict(level="CRITICAL", code="NEGATIVE_SAVINGS",
                           message="整批方案成本高于每日划拨，请复核批量约束。"))
    if best > need:
        alerts.append(dict(level="WARNING", code="OVER_PERIOD_NEED",
                           message="所选批量超过本期需求，请复核跨期余额。"))
    return dict(id=identifier, inputs=dict(zip(FIELDS, map(plain, values))),
                continuous_lot=money(continuous),
                candidates=[dict(lot=plain(q), cost=money(cost(q))) for q in lots],
                optimal_lot=plain(best), optimal_cost=money(cost(best)),
                daily_lot=money(need / days), daily_cost=money(daily),
                savings=money(savings), alerts=alerts)


def calculate(data):
    batch = isinstance(data, dict) and set(data) == {"scenarios"}
    rows = data["scenarios"] if batch else [data]
    if not isinstance(rows, list) or not rows:
        raise ValueError("scenarios 须为非空数组")
    results = []
    seen = set()
    with localcontext() as ctx:
        # 覆盖输入位数上限下的精确交叉乘积，并为除法、开方保留保护位。
        ctx.prec = 384
        ctx.rounding = ROUND_HALF_UP
        for row in rows:
            if not isinstance(row, dict):
                raise ValueError("情景须为对象")
            identifier = row.get("id", None if batch else "single")
            if not isinstance(identifier, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", identifier):
                raise ValueError("id 须为 1 至 64 位英文字母、数字、下划线或短横线")
            if identifier in seen:
                raise ValueError("情景 id 重复")
            seen.add(identifier)
            results.append(scenario(row, identifier))
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results)


def build_demo_data():
    return {"scenarios": [
        dict(id="regular", D=300000, F=10, r="0.01", L=5000, days=30),
        dict(id="large-step", D=300000, F=10, r="0.01", L=100000, days=30),
    ]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"预警规则均为{POLICY}。金额单位为元。"]
    for result in report["results"]:
        params = result["inputs"]
        lines += ["", f"## 情景 `{result['id']}`", "",
                  f"期间需求 {params['D']}，单次费用 {params['F']}，期间收益率 {params['r']}，"
                  f"批量单位 {params['L']}，共 {params['days']} 天。",
                  "", f"连续最优批量 {result['continuous_lot']}。", "",
                  "|候选批量|期间成本|", "|---:|---:|"]
        lines.extend(f"|{c['lot']}|{c['cost']}|" for c in result["candidates"])
        lines += ["", f"**所选批量 {result['optimal_lot']}**，期间成本 {result['optimal_cost']}。",
                  "", f"每日划拨 {result['daily_lot']}，期间成本 {result['daily_cost']}，"
                  f"整批方案节省 **{result['savings']}**（负值表示增支）。", ""]
        lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in result["alerts"])
        if not result["alerts"]:
            lines.append("无预警。")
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
        report = calculate(build_demo_data() if args.demo else read_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    critical = any(a["level"] == "CRITICAL" for s in report["results"] for a in s["alerts"])
    return 2 if args.strict_exit and critical else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
