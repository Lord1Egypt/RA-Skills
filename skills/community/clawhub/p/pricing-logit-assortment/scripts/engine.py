#!/usr/bin/env python3
"""商品组合选择份额优化。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from itertools import combinations
from pathlib import Path

TITLE = "商品组合选择份额优化"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助测算，不构成最终审计或上架决策。"
ZERO = D(0)


def number(value, key):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{key} 必须为十进制数")
    if isinstance(value, str) and not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", value):
        raise ValueError(f"{key} 须用普通十进制，整数最多24位，小数最多12位")
    n = D(value)
    if not n.is_finite() or n.copy_abs() >= D("1e24") or n.as_tuple().exponent < -12:
        raise ValueError(f"{key} 超出数值范围")
    return n or ZERO


def token(raw):
    if "e" in raw or "E" in raw:
        raise ValueError("不支持科学计数法")
    return number(raw, "JSON 数值")


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("JSON 字段重复")
    return result


def loads(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_int=token,
                      parse_float=token, parse_constant=token)


def fields(obj, required, optional=()):
    keys = set(required.split())
    if not isinstance(obj, dict) or not keys <= obj.keys() <= keys.union(optional):
        raise ValueError(f"字段缺失或多余，必填 {required}")


def count(data, key, low=0):
    n = number(data[key], key)
    if n < low or n != n.to_integral_value():
        raise ValueError(f"{key} 须为不小于 {low} 的整数")
    return int(n)


def plain(n):
    s = format(n, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def rounded(n, unit="0.01"):
    return plain(n.quantize(D(unit), rounding=ROUND_HALF_UP) or ZERO)


def exponential_sign(terms):
    """Sign of sum(coefficient * exp(delta)), cancelling exact identities first."""
    grouped = {}
    for delta, coefficient in terms:
        grouped[delta] = grouped.get(delta, ZERO) + coefficient
    grouped = {d: c for d, c in grouped.items() if c}
    if not grouped:
        return 0
    # Distinct finite decimal exponents with nonzero rational coefficients
    # cannot sum to zero after exponentiation. Refine until the sign is clear.
    with localcontext() as ctx:
        while True:
            products = [c * d.exp() for d, c in grouped.items()]
            total = sum(products, ZERO)
            # At most 80**2 products. Allow 12 digits for exp, multiplication
            # and accumulation error relative to the largest absolute term.
            largest = max(p.adjusted() for p in products)
            if total and total.adjusted() >= largest - ctx.prec + 12:
                return 1 if total > 0 else -1
            ctx.prec *= 2


def rounded_mean(estimate, terms, unit, guard):
    """Check the nearest midpoint before rounding a nonnegative weighted mean."""
    nearest = estimate.quantize(unit, rounding=ROUND_HALF_UP)
    half = unit / 2
    midpoint = nearest + (half if estimate >= nearest else -half)
    if abs(estimate - midpoint) <= guard:
        side = exponential_sign((d, value - midpoint) for d, value in terms)
        estimate = midpoint + side * half
    return rounded(estimate, unit)


def validate_items(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("items 须为非空数组")
    items = {}
    for row in rows:
        fields(row, "id utility margin listing_cost")
        key = row["id"]
        if (not isinstance(key, str) or not key or key != key.strip()
                or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                       or 0xD800 <= ord(c) <= 0xDFFF for c in key)):
            raise ValueError("商品 ID 无效")
        if key in items:
            raise ValueError("商品 ID 重复")
        cost = number(row["listing_cost"], "listing_cost")
        if cost < 0:
            raise ValueError("上架费不得为负")
        items[key] = (number(row["utility"], "utility"), number(row["margin"], "margin"), cost)
    return items


def calculate(data):
    fields(data, "items visits shelf_slots outside_utility search_cap", ("max_lost_visits",))
    items = validate_items(data["items"])
    visits = D(count(data, "visits"))
    slots = count(data, "shelf_slots")
    cap = count(data, "search_cap", 1)
    outside = number(data["outside_utility"], "outside_utility")
    limit = number(data["max_lost_visits"], "max_lost_visits") if "max_lost_visits" in data else None
    if limit is not None and limit < 0:
        raise ValueError("流失上限不得为负")
    sizes = range(1, min(slots, len(items)) + 1)
    total = ways = 1
    for size in sizes:
        ways = ways * (len(items) - size + 1) // size
        total += ways
        if total > cap:
            raise ValueError("含空组合的可行组合数超过 search_cap")

    with localcontext() as ctx:
        ctx.rounding = ROUND_HALF_UP
        ctx.prec = 100
        utilities = [outside] + [row[0] for row in items.values()]
        spread = max(utilities) - min(utilities)
        if spread > D(2000):
            raise ValueError("效用极差超过支持范围 2000")
        ctx.prec += int(spread)
        # The cap is below 10**24, so a feasible subset has at most 79
        # items (all its subsets are feasible). Payoffs are below 10**49
        # in magnitude and shifted denominators are >= 1. Leave 11 extra
        # digits for arithmetic error. This guard triggers a recheck, never a tie.
        guard = D(1).scaleb(60 - ctx.prec)
        best, profit, costs = (), ZERO, ZERO
        best_terms = [(ZERO, ZERO)]
        weights, denominator = [D(1)], D(1)
        cache = {ZERO: D(1)}

        def weight(delta):
            if delta not in cache:
                cache[delta] = delta.exp()
            return cache[delta]

        ids = sorted(items)
        for size in sizes:
            for subset in combinations(ids, size):
                rows = [items[key] for key in subset]
                shift = max(outside, max(row[0] for row in rows))
                fixed = sum((row[2] for row in rows), ZERO)
                # Each outcome, including the outside option, pays the fixed cost.
                terms = [(outside - shift, -fixed)]
                terms.extend((u - shift, visits * margin - fixed) for u, margin, _ in rows)
                ws = [weight(d) for d, _ in terms]
                den = sum(ws, ZERO)
                candidate = sum((w * v for w, (_, v) in zip(ws, terms)), ZERO) / den
                difference = candidate - profit
                if abs(difference) <= guard:
                    # Cross-multiply the two weighted means symbolically.
                    difference = exponential_sign((d + e, v - z) for d, v in terms
                                                  for e, z in best_terms)
                if difference > 0 or (difference == 0 and subset < best):
                    best, profit, costs = subset, candidate, fixed
                    best_terms, weights, denominator = terms, ws, den

        def outcome(index, amount):
            return ((d, amount if i == index else ZERO) for i, (d, _) in enumerate(best_terms))

        unit = D("1e-12")

        def share(index):
            return rounded_mean(weights[index] / denominator, outcome(index, D(1)), unit, guard)

        lost = visits * weights[0] / denominator
        alerts = []
        if limit is not None:
            excess = lost - limit
            if abs(excess) <= guard:
                excess = exponential_sign((d, v - limit) for d, v in outcome(0, visits))
            if excess > 0:
                alerts.append(dict(level="CRITICAL", code="LOST_VISITS_EXCEEDED",
                                   message="预计流失访问量超过拟议上限"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, visits=int(visits),
                    shelf_slots=slots, search_cap=cap, evaluated=total,
                    max_lost_visits=None if limit is None else plain(limit),
                    selected=[dict(id=k, share=share(i)) for i, k in enumerate(best, 1)],
                    outside_share=share(0),
                    lost_visits=rounded_mean(lost, outcome(0, visits), unit, guard),
                    listing_cost=rounded(costs),
                    net_profit=rounded_mean(profit, best_terms, D("0.01"), guard), alerts=alerts)


def demo():
    return dict(visits=1200, shelf_slots=2, search_cap=7, outside_utility=0,
                max_lost_visits=350, items=[
                    dict(id="A", utility=0, margin=10, listing_cost=100),
                    dict(id="B", utility=0, margin=9, listing_cost=80),
                    dict(id="C", utility=1, margin=1, listing_cost=50)])


def markdown(r):
    lines = [f"# {TITLE}", "", NOTICE, "", f"参数状态：{POLICY}",
             f"访问量 {r['visits']}，货位 {r['shelf_slots']}，"
             f"已评估 {r['evaluated']} 个组合，搜索上限 {r['search_cap']}。",
             "", "## 最优组合", "", "|商品 ID|选择份额|", "|---|---:|"]
    for row in r["selected"]:
        key = re.sub(r"([^\w ])", r"\\\1", row["id"])
        lines.append(f"|{key}|{row['share']}|")
    if not r["selected"]:
        lines.append("|空组合|0|")
    lines += ["", f"外部份额 {r['outside_share']}，预计流失访问量 {r['lost_visits']}，"
              f"拟议上限 {r['max_lost_visits'] or '未设置'}。",
              f"固定上架费 {r['listing_cost']}，预计净利润 **{r['net_profit']}**。",
              "", "## 提示", ""]
    lines.extend([f"- {a['level']} {a['code']} {a['message']}" for a in r["alerts"]] or ["无告警"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(markdown(report) if args.format == "md" else
              json.dumps(report, ensure_ascii=False, indent=2))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
