#!/usr/bin/env python3
"""制程能力与中心偏移损失测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from fractions import Fraction
from math import isqrt
from pathlib import Path

TITLE = "制程能力与中心偏移损失测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助测算，不构成最终审计或放行结论。"
SIDES = {"LOWER": "下限", "UPPER": "上限", "BOTH": "两侧等距"}
ZERO = D(0)


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("测量值和规格限必须为十进制数")
    if isinstance(value, D):
        n = value
    else:
        token = str(value)
        if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,63})(?:\.[0-9]{1,32})?", token):
            raise ValueError("须用普通十进制，整数最多 64 位，小数最多 32 位")
        n = D(token)
    if not n.is_finite() or n.adjusted() >= 64 or not -32 <= n.as_tuple().exponent <= 0:
        raise ValueError("十进制数无效或超出精度范围")
    return n if n else ZERO


def parse_decimal(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_data(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_int=parse_decimal,
                      parse_float=parse_decimal, parse_constant=parse_decimal,
                      object_pairs_hook=unique_object)


def plain(n):
    if not n:
        return "0"
    value = format(n, "f")
    return value.rstrip("0").rstrip(".") if "." in value else value


def display(n, *, sqrt=False):
    """对有理数或其平方根只舍入一次，精确截取首个舍弃位。"""
    if not n:
        return "0"
    n = Fraction(n)
    power = 2 if sqrt else 1
    places = 12
    scaled = abs(n.numerator) * 10 ** (places * power)
    # 放大后的结果至少有 12 位整数，开方前按平方比较。
    while scaled < n.denominator * 10 ** (11 * power):
        scaled *= 10 ** power
        places += 1
    digits = scaled * 10 ** power // n.denominator
    if sqrt:
        # floor(sqrt(x)) = isqrt(floor(x))，不近似计算循环小数。
        digits = isqrt(digits)
    value = D(-digits if n < 0 else digits).scaleb(-places - 1)
    return plain(value.quantize(D(1).scaleb(-places), rounding=ROUND_HALF_UP))


def capability(distance, divisor, variance):
    # 先求指数的精确平方，避免使用已舍入的 s；Cpk 的符号由规格距离决定。
    squared = (Fraction(distance) / divisor) ** 2 / variance
    return ("-" if distance < 0 else "") + display(squared, sqrt=True)


def fields(obj, names):
    if not isinstance(obj, dict) or obj.keys() != set(names.split()):
        raise ValueError(f"必须且只能包含字段 {names}")


def calculate(data):
    with localcontext() as ctx:
        # 单值至多 96 位，平方与两个组大小因子合计至多 230 位。
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        return _calculate(data)


def _calculate(data):
    fields(data, "L U groups")
    lower, upper = number(data["L"]), number(data["U"])
    if lower >= upper:
        raise ValueError("要求 L < U")
    groups = data["groups"]
    if not isinstance(groups, list) or not groups:
        raise ValueError("groups 须为非空数组")

    seen = set()
    total = ZERO
    count = 0
    sse = Fraction(0)
    for row in groups:
        fields(row, "id measurements")
        label = row["id"]
        if not isinstance(label, str) or not label or label != label.strip() or any(
                ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
                or 0xd800 <= ord(c) <= 0xdfff for c in label):
            raise ValueError("子组 id 无效")
        if label in seen:
            raise ValueError("子组 id 重复")
        seen.add(label)
        raw = row["measurements"]
        if not isinstance(raw, list) or len(raw) < 2:
            raise ValueError("每组至少需要两个测量值")
        values = [number(v) for v in raw]
        size = len(values)
        subtotal = sum(values, ZERO)
        # 组内平方和 = (n Σx² − (Σx)²) / n，除法及跨组累加保留精确分数。
        squares = sum((v * v for v in values), ZERO)
        sse += Fraction(size * squares - subtotal * subtotal) / size
        count += size
        total += subtotal

    df = count - len(groups)
    if not sse:
        raise ValueError("组内标准差为零，无法计算能力指数")
    variance = sse / df
    # 两侧距离均放大 N 倍，比较不依赖均值显示精度。
    left, right = total - count * lower, count * upper - total
    side = "LOWER" if left < right else "UPPER" if right < left else "BOTH"
    nearest = min(left, right)
    alerts = []
    if nearest < ZERO:
        alerts.append(dict(level="CRITICAL", message="总均值超出规格范围"))
    elif nearest == ZERO:
        alerts.append(dict(level="WARNING", message="总均值恰在规格限上"))

    cp = capability(upper - lower, 6, variance)
    cpk = capability(nearest, 3 * count, variance)
    # 等价于 Cp - Cpk，直接计算可保留极小偏移。
    loss = capability(abs(left - right), 6 * count, variance)
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                L=plain(lower), U=plain(upper), group_count=len(groups),
                total_count=count, df=df, mean=display(Fraction(total) / count),
                within_sse=display(sse), s=display(variance, sqrt=True), cp=cp,
                cpk=cpk, cp_minus_cpk=loss,
                limiting_side=side, alerts=alerts)


def build_demo_data():
    return {"L": "9.70", "U": "10.30", "groups": [
        {"id": "A", "measurements": ["10.29", "10.30", "10.31"]},
        {"id": "B", "measurements": ["10.33", "10.34", "10.35"]},
    ]}


def render_markdown(r):
    lines = [f"# {r['title']}", "", r["disclaimer"], "",
             f"规格限与告警规则均为{r['policy']}。", "",
             f"规格范围 [{r['L']}, {r['U']}]，共 {r['group_count']} 组、"
             f"{r['total_count']} 个测量值，组内自由度 {r['df']}。", "",
             "## 测算结果", "", "|指标|结果|", "|---|---:|",
             f"|总均值|{r['mean']}|", f"|组内平方和|{r['within_sse']}|",
             f"|组内标准差 s|{r['s']}|", f"|Cp|{r['cp']}|", f"|Cpk|{r['cpk']}|",
             f"|中心偏移损失 Cp − Cpk|{r['cp_minus_cpk']}|",
             f"|限制侧|{SIDES[r['limiting_side']]}|", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("总均值在规格范围内，未触发均值告警。")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true", help="脱敏演示")
    mode.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重告警返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_data(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(
        a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
