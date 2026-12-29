#!/usr/bin/env python3
"""美式看跌期权的重组二叉树回溯。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "美式期权提前行权边界"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作模型复核辅助工具，不构成最终审计结论或投资建议。"
FIELDS = ("spot", "strike", "up", "down", "gross_rate", "steps")
ZERO = D(0)
ONE = D(1)
MAX_STEPS = D(100)


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, D, int)):
        raise ValueError("仅接受十进制数或数字字符串")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,17})(?:\.[0-9]{1,12})?", token):
        raise ValueError("须为普通十进制数，整数最多18位，小数最多12位")
    return D(token) or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(raw):
    return json.loads(raw, parse_int=number, parse_float=number,
                      parse_constant=number, object_pairs_hook=unique_object)


def scenarios(data):
    if isinstance(data, dict) and set(data) == set(FIELDS):
        return [("base", data)]
    if not isinstance(data, dict) or set(data) != {"scenarios"}:
        raise ValueError("须提供六个模型字段或 scenarios")
    rows = data["scenarios"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 10:
        raise ValueError("scenarios 须为 1 至 10 个场景")
    seen = set()
    result = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != set(FIELDS) | {"id"}:
            raise ValueError("场景字段缺失或多余")
        name = row["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", name):
            raise ValueError("场景 ID 格式无效")
        if name in seen:
            raise ValueError("场景 ID 重复")
        seen.add(name)
        result.append((name, row))
    return result


def display(numerator, denominator=ONE, scale="0.01"):
    # Leave enough digits to distinguish adjacent rational values at a rounding tie.
    with localcontext() as ctx:
        places = max(0, -numerator.as_tuple().exponent, -denominator.as_tuple().exponent)
        divisor_digits = denominator.adjusted() + places + 1
        integer_digits = max(1, numerator.adjusted() - denominator.adjusted() + 1)
        ctx.prec = max(64, integer_digits + divisor_digits + 12)
        rounded = (numerator / denominator).quantize(D(scale), rounding=ROUND_HALF_UP)
        return format(rounded.copy_abs() if not rounded else rounded, "f")


def price(name, row):
    spot, strike, up, down, rate, count = (number(row[k]) for k in FIELDS)
    if min(spot, strike) < ZERO or min(up, down, rate) <= ZERO or up < down:
        raise ValueError("价格须非负，因子和总增长率须为正，up 不得小于 down")
    if count != count.to_integral_value() or not ONE <= count <= MAX_STEPS:
        raise ValueError("steps 须为 1 至 100 的整数")
    steps = int(count)
    result = dict(id=name, steps=steps, up_weight=None, put_value=None,
                  exercise_nodes=[], alerts=[])
    gap = up - down
    if not gap:
        result["alerts"].append(dict(level="CRITICAL", code="EQUAL_FACTORS",
                                     message="上下因子相等，无法确定权重"))
        return result
    a, b = rate - down, up - rate
    result["up_weight"] = display(a, gap, "0.00000001")
    if min(a, b) < ZERO:
        result["alerts"].append(dict(level="CRITICAL", code="WEIGHT_OUT_OF_RANGE",
                                     message="未舍入的上涨权重超出闭区间 [0,1]"))
        return result

    ups, downs = [ONE], [ONE]
    for _ in range(steps):
        ups.append(ups[-1] * up)
        downs.append(downs[-1] * down)

    def stock(t, j):
        return spot * ups[j] * downs[t - j]

    values = [max(ZERO, strike - stock(steps, j)) for j in range(steps + 1)]
    denominator = ONE
    for t in reversed(range(steps)):
        # Values share (gap * rate) ** (steps - t) after this rollback.
        denominator *= gap * rate
        for j in range(t + 1):
            hold = b * values[j] + a * values[j + 1]
            s = stock(t, j)
            intrinsic = max(ZERO, strike - s)
            exercise = intrinsic * denominator
            values[j] = max(hold, exercise)
            if exercise > hold:
                result["exercise_nodes"].append(dict(
                    step=t, up_moves=j, spot=display(s), intrinsic=display(intrinsic),
                    continuation=display(hold, denominator)))
    result["exercise_nodes"].sort(key=lambda node: (node["step"], node["up_moves"]))
    result["put_value"] = display(values[0], denominator)
    return result


def calculate(data):
    with localcontext() as ctx:
        # At most 3 factors per step plus initial price, each with <=30 digits
        # after aligning to 12 decimal places. Reserve extra digits for sums.
        ctx.prec = 10000
        ctx.rounding = ROUND_HALF_UP
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    scenarios=[price(name, row) for name, row in scenarios(data)])


def demo():
    base = dict(spot=100, strike=100, up="1.2", down="0.8", gross_rate="1.05", steps=2)
    return dict(scenarios=[dict(base, id="base"), dict(base, id="flat", up="0.8"),
                           dict(base, id="outside", gross_rate="1.21")])


def markdown(report):
    lines = [f"# {TITLE}", "", POLICY, "", NOTICE, "",
             "按未舍入值判定。各期列出的最高标的价为该期离散行权边界。"]
    for row in report["scenarios"]:
        lines += ["", f"## 场景 `{row['id']}`（{row['steps']} 步）", ""]
        if row["up_weight"] is not None:
            lines.append(f"上涨权重 {row['up_weight']}。")
        if row["alerts"]:
            for alert in row["alerts"]:
                lines.append(f"- **CRITICAL** `{alert['code']}` {alert['message']}，停止估值。")
            continue
        lines += [f"美式看跌期权价值 {row['put_value']}。", ""]
        if not row["exercise_nodes"]:
            lines.append("无严格占优的提前行权节点。")
            continue
        lines += ["|期数|上涨次数|标的价|行权价值|继续持有价值|", "|---:|---:|---:|---:|---:|"]
        for node in row["exercise_nodes"]:
            lines.append("|" + "|".join(map(str, node.values())) + "|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="运行脱敏示例")
    source.add_argument("--input", help="UTF-8 JSON 路径，仅 - 表示标准输入，./- 表示文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重冲突返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = demo()
        else:
            raw = sys.stdin.buffer.read() if args.input == "-" else Path(args.input).read_bytes()
            data = parse_json(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else markdown(report))
    return 2 if args.strict_exit and any(r["alerts"] for r in report["scenarios"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
