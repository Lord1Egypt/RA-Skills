#!/usr/bin/env python3
"""三种原料配比与品位成本优化。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import combinations
from pathlib import Path

TITLE = "三种原料配比与品位成本优化"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供配料测算辅助，不构成最终审核或投产指令。"
ZERO = D("0")
ONE = D("1")
HUNDRED = D("100")


def number(value, field="数值", limit=None):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须是十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?[0-9]{1,36}(?:[.][0-9]{1,24})?", token):
        raise ValueError(f"{field} 格式无效，整数最多36位，小数最多24位")
    n = D(token)
    if n < ZERO or (limit is not None and n > limit):
        raise ValueError(f"{field} 超出允许范围")
    return n if n else ZERO


def parse_token(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"字段必须恰为 {names}")


def validate(data):
    fields(data, "M assay_min assay_max feeds")
    mass = number(data["M"], "M")
    low = number(data["assay_min"], "assay_min", HUNDRED)
    high = number(data["assay_max"], "assay_max", HUNDRED)
    if not mass or low > high:
        raise ValueError("M 必须为正，品位下限不得超过上限")
    feeds = data["feeds"]
    if not isinstance(feeds, list) or len(feeds) != 3:
        raise ValueError("必须提供三种原料")
    ids, assays, costs, caps = [], [], [], []
    for row in feeds:
        fields(row, "id assay unit_cost stock")
        key = row["id"]
        if (not isinstance(key, str) or not key or key != key.strip()
                or not key.isprintable() or key in ids):
            raise ValueError("原料 id 必须是无首尾空格的唯一可打印非空字符串")
        ids.append(key)
        assays.append(number(row["assay"], "assay", HUNDRED))
        costs.append(number(row["unit_cost"], "unit_cost"))
        caps.append(number(row["stock"], "stock"))
    return mass, low, high, ids, assays, costs, caps


def vertices(mass, low, high, assays, caps):
    # 每行表示 a*x + b*y <= c。交点以共同正分母保存，避免除法舍入。
    u, v, w = caps
    p, q, r = assays
    lines = [
        (-ONE, ZERO, ZERO), (ONE, ZERO, u),
        (ZERO, -ONE, ZERO), (ZERO, ONE, v),
        (ONE, ONE, mass), (-ONE, -ONE, w - mass),
        (p - r, q - r, mass * (high - r)),
        (r - p, r - q, mass * (r - low)),
    ]
    for (a, b, c), (d, e, f) in combinations(lines, 2):
        den = a * e - b * d
        if not den:
            continue
        x, y = c * e - b * f, a * f - c * d
        if den < ZERO:
            den, x, y = -den, -x, -y
        if all(i * x + j * y <= k * den for i, j, k in lines):
            yield (x, y, mass * den - x - y), den


def weighted(amounts, values):
    return sum((n * v for n, v in zip(amounts, values)), ZERO)


def display(n):
    if not n:
        return "0"
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded(n, den):
    return display((n / den).quantize(D("0.000000000000000000000001"),
                                      rounding=ROUND_HALF_UP))


def calculate(data):
    with localcontext() as ctx:
        # 输入最多60位。排序交叉积最高六次，预留加减进位和展示保护位。
        ctx.prec = 420
        ctx.rounding = ROUND_HALF_UP
        mass, low, high, ids, assays, costs, caps = validate(data)
        best = None
        for amounts, den in vertices(mass, low, high, assays, caps):
            cost = weighted(amounts, costs)
            key = (cost, amounts[0], amounts[1])
            if best is None or (tuple(t * best_den for t in key)
                                < tuple(t * den for t in best)):
                best, best_den, chosen = key, den, amounts
        result = dict(M=display(mass), assay_min=display(low), assay_max=display(high),
                      status="CRITICAL", solution=None)
        if best is not None:
            mix = [dict(id=key, mass=rounded(n, best_den), numerator=display(n))
                   for key, n in zip(ids, chosen)]
            result.update(status="OPTIMAL", solution=dict(
                mix=mix, denominator=display(best_den),
                assay=rounded(weighted(chosen, assays), mass * best_den),
                total_cost=rounded(best[0], best_den)))
        return result


def demo():
    feeds = [dict(id="A", assay=10, unit_cost=200, stock=60),
             dict(id="B", assay=20, unit_cost=240, stock=50),
             dict(id="C", assay=40, unit_cost=400, stock=40)]
    return [dict(M=100, assay_min=low, assay_max=high, feeds=feeds)
            for low, high in [(22, 25), (35, 40)]]


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"库存与品位限制均为{POLICY}。{NOTICE}", ""]
    for i, row in enumerate(report["results"], 1):
        lines += [f"## 方案 {i} · {row['status']}", "",
                  f"目标质量 {row['M']}，品位区间 {row['assay_min']}% 至 {row['assay_max']}%。", ""]
        sol = row["solution"]
        if sol is None:
            lines += ["无可行配比，请复核库存、目标质量和品位区间。", ""]
            continue
        lines += [f"最低总成本 {sol['total_cost']}，混合品位 {sol['assay']}%。", "",
                  "|原料|质量（显示值）|精确质量（分子 / 分母）|", "|---|---:|---:|"]
        for item in sol["mix"]:
            key = re.sub(r"([!-\x2f:-@\x5b-\x60{-~])", r"\\\1", item["id"])
            lines.append(f"|{key}|{item['mass']}|{item['numerator']} / {sol['denominator']}|")
        lines += ["", "显示值独立四舍五入至最多 24 位小数，复核请用精确质量。", ""]
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏双方案演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="无解时返回 2")
    args = parser.parse_args(argv)
    try:
        cases = demo() if args.demo else [json.loads(
            args.input.read_text(encoding="utf-8-sig"), parse_float=parse_token,
            parse_int=parse_token, parse_constant=parse_token, object_pairs_hook=unique_object)]
        results = [calculate(case) for case in cases]
        report = dict(policy=POLICY, disclaimer=NOTICE, results=results)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(r["status"] == "CRITICAL" for r in results) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
