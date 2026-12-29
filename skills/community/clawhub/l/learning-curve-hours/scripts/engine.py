#!/usr/bin/env python3
"""批次学习曲线工时核价。"""

import argparse
import json
import re
import sys
from decimal import (Context, Decimal as D, DecimalException, ROUND_CEILING,
                     ROUND_FLOOR, ROUND_HALF_UP, localcontext)
from pathlib import Path

TITLE = "批次学习曲线工时核价"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终核价或审计结论。"
FIELDS = ("first_unit_hours", "doubling_ratio", "completed_units", "ordered_units")
ZERO, ONE, TWO = D("0"), D("1"), D("2")
LOW = D("0.5")
RULE = f"{LOW} < 倍增比 ≤ {ONE}"
INITIAL_PRECISION = 160


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值须为普通十进制数或数字字符串")
    token = str(value) if not isinstance(value, D) else format(value, "f")
    if len(token) > 66 or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("数值格式错误或超过长度限制")
    result = D(token)
    if len(result.as_tuple().digits) > 64:
        raise ValueError("数值最多支持 64 位有效数字")
    return result if result else ZERO


def parse_token(token):
    if "e" in token or "E" in token:
        raise ValueError("不支持科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=parse_token,
                      parse_float=parse_token, parse_constant=parse_token,
                      object_pairs_hook=unique_object)


def plain(value):
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def rounded(value, scale="0.01"):
    result = value.quantize(D(scale), rounding=ROUND_HALF_UP)
    return format(result if result else result.copy_abs(), "f")


def curve_bound(first, ratio, start, end, ctx):
    """按指定方向求指数及两个累计工时的下界或上界。"""
    with localcontext(ctx):
        if ratio == ONE:
            return ZERO, first * start, first * end

        # ln 和 exp 固定按最近偶数舍入，向外扩一格以包住真值。
        # t = 1 + b 为正，除法的分母须取相反方向的界。
        outward, opposite = ctx.next_minus, ctx.next_plus
        if ctx.rounding == ROUND_CEILING:
            outward, opposite = opposite, outward
        factor = TWO * ratio
        t = outward(factor.ln()) / opposite(TWO.ln())

        def cumulative(count):
            if not count:
                return ZERO
            n = int(count)
            if n & (n - 1) == 0:
                # 整次翻倍只做乘法，精度足够时可精确命中半分位。
                total = first
                for _ in range(n.bit_length() - 1):
                    total *= factor
                return total
            power = t * outward(count.ln())
            return first * outward(power.exp())

        return t - ONE, cumulative(start), cumulative(end)


def curve_values(first, ratio, start, end):
    precision = INITIAL_PRECISION
    while True:
        down = Context(prec=precision, rounding=ROUND_FLOOR)
        up = Context(prec=precision, rounding=ROUND_CEILING)
        b_lo, start_lo, end_lo = curve_bound(first, ratio, start, end, down)
        b_hi, start_hi, end_hi = curve_bound(first, ratio, start, end, up)
        # 差值下界取期末下界减期初上界，上界反之，保留相消误差。
        lower = (rounded(b_lo, "0.00000001"), rounded(start_lo), rounded(end_lo),
                 rounded(down.subtract(end_lo, start_hi)))
        upper = (rounded(b_hi, "0.00000001"), rounded(start_hi), rounded(end_hi),
                 rounded(up.subtract(end_hi, start_lo)))
        if lower == upper:
            return lower
        precision *= 2


def quote(row, seen, alerts):
    if not isinstance(row, dict) or set(row) != {"id", *FIELDS}:
        raise ValueError("批次须含 id 及四个核价参数，不能有多余字段")
    key = row["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_\-\u4e00-\u9fff]{1,64}", key):
        raise ValueError("批次 id 无效")
    if key in seen:
        raise ValueError("批次 id 重复")
    seen.add(key)
    first, ratio, start, units = values = [number(row[k]) for k in FIELDS]
    if first <= ZERO:
        raise ValueError("首件工时必须为正")
    if any(n < ZERO or n != n.to_integral_value() for n in (start, units)):
        raise ValueError("已完成量与订购量须为非负整数")
    end = start + units
    result = dict(id=key, **dict(zip(FIELDS, map(plain, values))), end_units=plain(end),
                  exponent=None, start_hours=None, end_hours=None, incremental_hours=None)
    if not LOW < ratio <= ONE:
        alerts.append(dict(id=key, level="CRITICAL", code="RATIO_OUT_OF_RANGE",
                           message=f"倍增比超出范围（{RULE}），暂停核价。"))
        return result

    exponent, before, after, increment = curve_values(first, ratio, start, end)
    result.update(exponent=exponent, start_hours=before, end_hours=after,
                  incremental_hours=increment)
    return result


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"batches"}:
        raise ValueError("顶层仅允许 batches 字段")
    rows = data["batches"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("batches 须为非空数组")
    seen, alerts = set(), []
    # 件数求和和最终定点格式化所需位数均小于初始精度。
    with localcontext(Context(prec=INITIAL_PRECISION, rounding=ROUND_HALF_UP)):
        results = [quote(row, seen, alerts) for row in rows]
    return dict(policy=POLICY, ratio_rule=RULE, disclaimer=NOTICE,
                batches=results, alerts=alerts)


def demo():
    return {"batches": [
        dict(id="装配-A", first_unit_hours="12.5", doubling_ratio="0.8",
             completed_units=4, ordered_units=4),
        dict(id="试算-B", first_unit_hours=10, doubling_ratio="0.5",
             completed_units=0, ordered_units=8),
    ]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"倍增比规则（{report['policy']}）为 {report['ratio_rule']}。", "",
             "## 批次测算", "",
             "|批次|首件工时|倍增比|已完成|订购|期末数量|指数|期初累计工时|期末累计工时|增量工时|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    columns = (*FIELDS, "end_units", "exponent", "start_hours", "end_hours",
               "incremental_hours")
    for row in report["batches"]:
        lines.append(f"|`{row['id']}`|" + "|".join(row[k] or "—" for k in columns) + "|")
    lines.extend(["", "## 风险提示", ""])
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** `{alert['id']}` {alert['code']}　{alert['message']}")
    if not report["alerts"]:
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
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(demo() if args.demo else load_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
