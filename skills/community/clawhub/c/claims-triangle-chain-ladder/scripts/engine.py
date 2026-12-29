#!/usr/bin/env python3
"""累计已付赔款链梯法辅助测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "已付赔款三角形与未决赔款准备金"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计结论或精算意见。"
CENT = D("0.01")
ZERO = D(0)
ONE = D(1)


def numeric_token(token):
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,12})?", token):
        raise ValueError("不接受科学计数法、非有限数或超长数字")
    return D(token)


def number(value, field, places=2):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须为十进制数")
    n = value if isinstance(value, D) else numeric_token(str(value))
    if (not n.is_finite() or n < ZERO or n.adjusted() >= 30
            or n.as_tuple().exponent < -places):
        raise ValueError(f"{field} 必须非负，整数最多 30 位，小数最多 {places} 位")
    return n or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=numeric_token,
                      parse_float=numeric_token, parse_constant=numeric_token,
                      object_pairs_hook=unique_object)


def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or not required <= obj.keys() <= required.union(optional):
        raise ValueError("字段缺失或多余，必填 " + ", ".join(sorted(required)))


def triangle(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("triangle 必须为非空数组")
    origins = {}
    width = 0
    previous = 120
    for row in rows:
        fields(row, {"origin", "paid"})
        key = row["origin"]
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9一-鿿_-]{1,64}", key):
            raise ValueError("origin 标识无效")
        if key in origins:
            raise ValueError("origin 重复")
        cells = row["paid"]
        if not isinstance(cells, list) or not 1 <= len(cells) <= 120:
            raise ValueError("paid 需要 1 至 120 列")
        width = max(width, len(cells))
        values = []
        for index, cell in enumerate(cells):
            if cell is None:
                continue
            if index != len(values):
                raise ValueError(f"{key} 存在内部缺口")
            amount = number(cell, "paid")
            if values and amount < values[-1]:
                raise ValueError(f"{key} 累计已付不能下降")
            values.append(amount)
        if not values or len(values) > previous:
            raise ValueError("各行须有观测值，观测期数须非递增")
        previous = len(values)
        origins[key] = values
    if width < 2 or len(next(iter(origins.values()))) != width:
        raise ValueError("缺少可估计的发展因子")
    return origins, width


def money(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def calculate(data):
    fields(data, {"triangle", "tail_factor"}, {"booked_reserve"})
    tail = number(data["tail_factor"], "tail_factor", 12)
    if tail < ONE:
        raise ValueError("尾因子不得低于 1")
    origins, width = triangle(data["triangle"])
    booked = number(data["booked_reserve"], "booked_reserve") if "booked_reserve" in data else None
    with localcontext() as ctx:
        # Budget for both products of column sums and division near a half-cent.
        ctx.prec = 2 * (width + 2) * (44 + len(str(len(origins))))
        ctx.rounding = ROUND_HALF_UP
        factors, alerts = [], []
        for i in range(width - 1):
            current = following = ZERO
            pairs = 0
            for values in origins.values():
                if len(values) <= i + 1:
                    break  # Observation lengths are non-increasing.
                current += values[i]
                following += values[i + 1]
                pairs += 1
            if not current:
                raise ValueError(f"第 {i + 1} 期配对分母为零")
            ratio = (following / current).quantize(D("0.000000000001"))
            factors.append(dict(age=i + 1, pairs=pairs, current_sum=money(current),
                                next_sum=money(following), factor=plain(ratio)))
            if pairs == 1:
                alerts.append(dict(level="WARNING", code="SINGLE_PAIR",
                                   message=f"第 {i + 1} 期仅有一对观测值。"))

        # Multiply exact sums, never the rounded display ratios.
        remaining = [(tail, ONE)] * width
        for i in reversed(range(width - 1)):
            numerator, denominator = remaining[i + 1]
            remaining[i] = (numerator * D(factors[i]["next_sum"]),
                            denominator * D(factors[i]["current_sum"]))
        results = []
        total = ZERO
        for key, values in origins.items():
            latest = values[-1]
            numerator, denominator = remaining[len(values) - 1]
            ultimate = (latest * numerator / denominator).quantize(CENT)
            unpaid = ultimate - latest
            total += unpaid
            results.append(dict(origin=key, age=len(values), latest_paid=money(latest),
                                ultimate=money(ultimate), unpaid=money(unpaid)))
        if booked is not None and booked < total:
            alerts.append(dict(level="CRITICAL", code="RESERVE_SHORTFALL",
                               message="账面准备金低于测算未决合计，请复核。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, tail_factor=plain(tail),
                    booked_reserve=None if booked is None else money(booked),
                    factors=factors, origins=results, total_unpaid=money(total), alerts=alerts)


def build_demo_data():
    return dict(triangle=[dict(origin="期甲", paid=[100000, 150000, 180000]),
                          dict(origin="期乙", paid=[200000, 240000]),
                          dict(origin="期丙", paid=[120000])],
                tail_factor="1.05", booked_reserve=100000)


def render_markdown(r):
    lines = [f"# {r['title']}", "", r["disclaimer"], "",
             f"尾因子与预警规则均为{r['policy']}。金额单位为元。",
             f"尾因子 {r['tail_factor']}，账面准备金 {r['booked_reserve'] or '未提供'}。",
             "", "## 配对发展因子", "", "|起始期|配对数|本期合计|下期合计|因子|",
             "|---:|---:|---:|---:|---:|"]
    for f in r["factors"]:
        lines.append(f"|{f['age']}|{f['pairs']}|{f['current_sum']}|{f['next_sum']}|{f['factor']}|")
    lines += ["", "## 分起源期测算", "", "|起源期|最新期|累计已付|最终赔款|未决准备金|",
              "|---|---:|---:|---:|---:|"]
    for row in r["origins"]:
        lines.append(f"|`{row['origin']}`|{row['age']}|{row['latest_paid']}|"
                     f"{row['ultimate']}|{row['unpaid']}|")
    lines += ["", f"**未决准备金合计 {r['total_unpaid']} 元**", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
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
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_data(args.input))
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
