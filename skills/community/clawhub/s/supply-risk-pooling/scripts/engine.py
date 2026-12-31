#!/usr/bin/env python3
"""多仓需求风险池化测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from functools import cmp_to_key
from math import isqrt
from pathlib import Path

TITLE = "多仓需求风险池化测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供同周期库存规划辅助测算，不作为最终审计结论。"
ZERO = D(0)
ONE = D(1)
CENT = D("0.01")
BUFFER_UNIT = D("0.000001")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]{1,18}(?:\.[0-9]{1,12})?", raw):
        raise ValueError("仅接受普通十进制数，整数最多18位，小数最多12位")
    return D(raw) or ZERO


def number(value, key, signed=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 需要十进制数")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 18:
            raise ValueError(f"{key} 超出数值范围")
        result = value or ZERO
    else:
        result = token(str(value))
    if not signed and result < ZERO:
        raise ValueError(f"{key} 不可为负")
    return result


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique)


def validate_psd(matrix):
    """Bareiss symmetric elimination. Each active entry is a bordered minor."""
    n = len(matrix)
    with localcontext() as ctx:
        # Scaled entries < 10^30, minors bounded by n! * 10^(30n).
        # Allow two minor factors and subtraction before exact division.
        ctx.prec = 64 * n + 8
        a = [[v.scaleb(12).to_integral_exact() for v in row] for row in matrix]
        previous = ONE
        for k in range(n):
            pivot = a[k][k]
            if pivot < ZERO:
                raise ValueError("协方差矩阵非半正定，存在负主元")
            if not pivot:
                if any(a[k][k + 1:]):
                    raise ValueError("零主元存在非零耦合")
                continue
            for i in range(k + 1, n):
                for j in range(i, n):
                    numerator = pivot * a[i][j] - a[k][i] * a[k][j]
                    a[i][j] = numerator // previous
            previous = pivot


def validate(data):
    required = {"site_ids", "horizon_days", "covariance", "z", "unit_carrying_cost"}
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"min_savings"}:
        raise ValueError("输入字段缺失或多余")
    ids = data["site_ids"]
    if not isinstance(ids, list) or not 1 <= len(ids) <= 50:
        raise ValueError("需要1至50个仓库")
    for name in ids:
        if (not isinstance(name, str) or not 1 <= len(name) <= 64
                or not name.isprintable() or name.strip() != name):
            raise ValueError("仓库标识无效")
    if len(set(ids)) != len(ids):
        raise ValueError("仓库标识重复")
    days = number(data["horizon_days"], "horizon_days")
    if days <= ZERO or days != days.to_integral_value():
        raise ValueError("周期天数须为正整数")
    z = number(data["z"], "z")
    cost = number(data["unit_carrying_cost"], "unit_carrying_cost")
    target = number(data["min_savings"], "min_savings") if "min_savings" in data else None
    rows = data["covariance"]
    if (not isinstance(rows, list) or len(rows) != len(ids)
            or any(not isinstance(row, list) or len(row) != len(ids) for row in rows)):
        raise ValueError("协方差须为与仓库数量一致的方阵")
    matrix = [[number(v, "covariance", signed=True) for v in row] for row in rows]
    if any(row[i] != matrix[i][j] for j, row in enumerate(matrix) for i in range(j)):
        raise ValueError("协方差矩阵不对称")
    validate_psd(matrix)
    return ids, days, z, cost, target, matrix


def plain(value):
    return format(value.normalize() if value else ZERO, "f")


def root_terms(positive, negative=()):
    """Represent a sum of roots in millionths by signed integer radicands."""
    terms = []
    for sign, values in ((1, positive), (-1, negative)):
        for value in values:
            n = sign * int(value.scaleb(12))
            if not n:
                continue
            for i, m in enumerate(terms):
                # Roots are rational multiples iff their product is rational.
                product = abs(m * n)
                cross = isqrt(product)
                if cross * cross != product:
                    continue
                # (sqrt(a) ± sqrt(b))² stays in the same square class.
                if m == -n:
                    terms.pop(i)
                else:
                    square = abs(m) + abs(n) + (2 * cross if m * n > 0 else -2 * cross)
                    terms[i] = square if m + n > 0 else -square
                break
            else:
                terms.append(n)
    return terms


def root_bounds(terms):
    """Enclose the exact sum between two integers divided by 10**places."""
    digits = 64
    while True:
        lower = upper = 0
        scale = 10 ** (2 * digits)
        for term in terms:
            scaled = abs(term) * scale
            floor = isqrt(scaled)
            ceil = floor + (floor * floor != scaled)
            lower += floor if term > 0 else -ceil
            upper += ceil if term > 0 else -floor
        yield lower, upper, digits + 6
        # Distinct square classes are linearly independent over the rationals.
        # Exact rational boundaries therefore collapsed to exact bounds already.
        digits *= 2


def rounded(terms, factor, quantum):
    with localcontext() as ctx:
        for lower, upper, places in root_bounds(terms):
            # At most 11 integer digits in the sum and 60 digits in z * cost.
            ctx.prec = places + 80
            lo = D(lower).scaleb(-places) * factor
            hi = D(upper).scaleb(-places) * factor
            result = lo.quantize(quantum, rounding=ROUND_HALF_UP)
            if result == hi.quantize(quantum, rounding=ROUND_HALF_UP):
                return result


def calculate(data):
    with localcontext() as ctx:
        ctx.prec = 160
        ctx.rounding = ROUND_HALF_UP
        ids, days, z, cost, target, matrix = validate(data)
        variance = [row[i] for i, row in enumerate(matrix)]
        sums = [sum(row, ZERO) for row in matrix]
        total = sum(sums, ZERO)
        without = [total - D(2) * s + v for s, v in zip(sums, variance)]
        reduction = root_terms(variance, [total])
        savings = rounded(reduction, z * cost, CENT)
        if target is not None:
            target = target.quantize(CENT, rounding=ROUND_HALF_UP)

        def buffer(terms):
            return plain(rounded(terms, z, BUFFER_UNIT))

        # Loss_i = z * (sqrt(v_i) + sqrt(without_i) - sqrt(total)).
        # Cancel the common term before comparing, including exact ties.
        keys = list(zip(variance, without))

        def compare(i, j):
            if not z:
                return 0
            for lower, upper, _ in root_bounds(root_terms(keys[i], keys[j])):
                if lower > 0:
                    return -1
                if upper < 0:
                    return 1
                if lower == upper:
                    return 0

        ranking = []
        for i in sorted(range(len(ids)), key=cmp_to_key(compare)):
            reduced = root_terms(variance[:i] + variance[i + 1:], [without[i]])
            loss = root_terms(keys[i], [total])
            ranking.append(dict(site_id=ids[i], pooled_without=buffer(root_terms([without[i]])),
                                reduction_without=buffer(reduced), reduction_lost=buffer(loss),
                                savings_lost=plain(rounded(loss, z * cost, CENT))))
        alerts = []
        if target is not None and savings < target:
            alerts.append(dict(level="CRITICAL", code="BELOW_TARGET", message="节省额低于拟议下限"))
        if not z or not reduction:
            alerts.append(dict(level="WARNING", code="NO_REDUCTION", message="池化未减少缓冲量"))
        return dict(skill_id="535_supply_risk_pooling", policy=POLICY, disclaimer=NOTICE,
                    horizon_days=plain(days), z=plain(z), unit_carrying_cost=plain(cost),
                    min_savings=None if target is None else plain(target),
                    pooled_variance=plain(total), separate_buffer=buffer(root_terms(variance)),
                    pooled_buffer=buffer(root_terms([total])), reduction=buffer(reduction),
                    savings=plain(savings), removal_ranking=ranking,
                    alerts=alerts)


def render_markdown(r):
    target = r["min_savings"] if r["min_savings"] is not None else "未设置"
    lines = [f"# {TITLE}", "", r["disclaimer"], "",
             f"参数与下限为{r['policy']}。周期 {r['horizon_days']} 天，服务系数 {r['z']}，"
             f"周期单位持有成本 {r['unit_carrying_cost']} 元，最低节省额（元）{target}。",
             "", "## 池化结果", "", f"合计需求方差 {r['pooled_variance']}。"
             f"分仓缓冲 {r['separate_buffer']}，池化缓冲 {r['pooled_buffer']}，"
             f"减少 {r['reduction']}，节省 {r['savings']} 元。", "", "## 风险提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in r["alerts"])
    if not r["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 移除单仓影响（按损失缓冲降幅降序）", "",
              "|移除仓|剩余池化缓冲|剩余降幅|损失降幅|损失节省额（元）|", "|---|---:|---:|---:|---:|"]
    for row in r["removal_ranking"]:
        name = re.sub(r"([!-/:-@\[-`{-~])", r"\\\1", row["site_id"])
        lines.append(f"|{name}|{row['pooled_without']}|{row['reduction_without']}|"
                     f"{row['reduction_lost']}|{row['savings_lost']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重预警返回2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = dict(site_ids=["仓甲", "仓乙", "仓丙"], horizon_days=30,
                        covariance=[[9, 0, 0], [0, 16, 0], [0, 0, 144]],
                        z="1.5", unit_carrying_cost=3, min_savings=30)
        else:
            raw = sys.stdin.buffer.read() if str(args.input) == "-" else args.input.read_bytes()
            data = loads(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.format == "json"
          else render_markdown(report))
    return 2 if args.strict_exit and any(a["level"] == "CRITICAL" for a in report["alerts"]) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
