#!/usr/bin/env python3
"""联合促销增量收益分配。"""

import argparse
import json
import re
import sys
from decimal import MAX_EMAX, MIN_EMIN, Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "联合促销增量收益分配"
POLICY = "尾差按舍入余差排序分配，平局按输入顺序（拟议 / PENDING_POLICY_PARAM）"
NOTICE = "仅作辅助测算，须人工复核，不构成最终审计或结算依据。"
CENT = D("0.01")
ZERO = D(0)


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("profit 必须为十进制数")
    token = str(value) if not isinstance(value, D) else format(value, "f")
    if "e" in token.lower() or not re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", token):
        raise ValueError("profit 仅接受普通十进制写法")
    return D(token) or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(text):
    return json.loads(text, parse_int=number, parse_float=number,
                      parse_constant=number, object_pairs_hook=unique_object)


def fields(obj, *keys):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError("对象字段必须恰为 " + ", ".join(keys))


def ids(values):
    if not isinstance(values, list):
        raise ValueError("成员必须为数组")
    for item in values:
        if not isinstance(item, str) or not re.fullmatch(r"[A-Za-z0-9_一-鿿-]+", item):
            raise ValueError("成员 ID 无效")
    if len(set(values)) != len(values):
        raise ValueError("成员 ID 重复")
    return values


def money(value):
    result = value.quantize(CENT, rounding=ROUND_HALF_UP)
    return format(result or D("0.00"), "f")


def plain(value):
    text = format(value or ZERO, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def calculate(data):
    fields(data, "partners", "subsets")
    partners = ids(data["partners"])
    n = len(partners)
    if not 1 <= n <= 10 or not isinstance(data["subsets"], list):
        raise ValueError("须有 1 至 10 名伙伴且 subsets 必须为数组")
    bits = {p: 1 << i for i, p in enumerate(partners)}
    groups = [[p for p in partners if mask & bits[p]] for mask in range(1 << n)]
    profits = {}
    seen = set()
    conflicts = set()
    for row in data["subsets"]:
        fields(row, "members", "profit")
        members = ids(row["members"])
        if any(p not in bits for p in members):
            raise ValueError("子集含未知成员")
        mask = sum(bits[p] for p in members)
        value = number(row["profit"])
        if (mask, value) in seen:
            raise ValueError("子集重复")
        seen.add((mask, value))
        if mask in profits:
            conflicts.add(mask)
        else:
            profits[mask] = value

    alerts = []
    for mask, group in enumerate(groups):
        if mask not in profits or mask in conflicts:
            code = "MISSING_SUBSET" if mask not in profits else "PROFIT_CONFLICT"
            alerts.append(dict(level="CRITICAL", code=code, members=group))
    report = dict(partners=partners, expected=len(groups), received=len(profits),
                  alerts=alerts, marginals=[], allocations=[], reconciliation=None)
    if alerts:
        return report

    with localcontext() as ctx:
        # Cover the full input scale plus factorials, sums and division guard digits.
        high = max(0, max(v.adjusted() for v in profits.values()))
        scale = max(2, max(-v.as_tuple().exponent for v in profits.values()))
        ctx.prec = max(50, high + scale + 34)
        # Precision alone does not extend the context's default exponent range.
        ctx.Emax = MAX_EMAX
        ctx.Emin = MIN_EMIN
        ctx.rounding = ROUND_HALF_UP
        distribute(report, profits, groups, bits)
    return report


def distribute(report, profits, groups, bits):
    n = len(bits)
    factorial = [D(1)]
    for i in range(1, n + 1):
        factorial.append(factorial[-1] * D(i))
    denominator = factorial[n]
    totals = {p: ZERO for p in bits}
    for mask, group in enumerate(groups):
        k = len(group)
        for p, bit in bits.items():
            if mask & bit:
                continue
            weight = factorial[k] * factorial[n - k - 1]
            gain = profits[mask | bit] - profits[mask]
            totals[p] += gain * weight
            report["marginals"].append(dict(partner=p, members=group, gain=plain(gain),
                                            numerator=plain(weight), denominator=plain(denominator)))

    # Keep a common denominator through reconciliation and residual ranking.
    grand = profits[len(groups) - 1]
    delta = grand - profits[0]
    if sum(totals.values(), ZERO) != delta * denominator:
        raise ValueError("精确分配总额校验失败")
    target = D(money(delta))
    rounded = {p: D(money(v / denominator)) for p, v in totals.items()}
    gap = target - sum(rounded.values(), ZERO)
    step = CENT if gap > ZERO else -CENT
    order = sorted(bits, key=lambda p: totals[p] - rounded[p] * denominator,
                   reverse=gap > ZERO)
    final = rounded.copy()
    for p in order[:int(gap / step)]:
        final[p] += step
    allocated = sum(final.values(), ZERO)
    if allocated != target:
        raise ValueError("分配尾差校验失败")
    for p in bits:
        report["allocations"].append(dict(partner=p, rounded=money(rounded[p]),
                                          adjustment=money(final[p] - rounded[p]),
                                          amount=money(final[p])))
    report["reconciliation"] = dict(empty=plain(profits[0]), grand=plain(grand),
                                    incremental=plain(delta), target=money(target),
                                    adjustment=money(gap), allocated=money(allocated),
                                    difference=money(target - allocated))


def demo():
    rows = [dict(members=m, profit=v) for m, v in
            [([], "800"), (["A"], "920"), (["B"], "880"), (["A", "B"], "1050.01")]]
    return [dict(partners=["A", "B"], subsets=r) for r in (rows, rows[:1] + rows[2:])]


def md_id(partner):
    # The ID grammar excludes backticks, whitespace and table delimiters.
    return f"`{partner}`"


def md_members(members):
    return "、".join(map(md_id, members)) or "空集 ∅"


def markdown(result):
    lines = [f"# {TITLE}", "", NOTICE, "", POLICY]
    for i, r in enumerate(result["reports"], 1):
        lines += ["", f"## 案例 {i}　{md_members(r['partners'])}", "",
                  f"子集已收 {r['received']} / 应收 {r['expected']}。"]
        for a in r["alerts"]:
            reason = "缺失子集" if a["code"] == "MISSING_SUBSET" else "子集利润冲突"
            lines.append(f"- **CRITICAL** {a['code']} {reason}（{md_members(a['members'])}）")
        c = r["reconciliation"]
        if c is None:
            lines.append("暂停分配，请核对原始利润。")
            continue
        lines += ["", "### 分配与对账", "",
                  f"全集 {c['grand']} 减空集 {c['empty']}，增量 {c['incremental']}，目标 {c['target']}。",
                  "", "|伙伴|独立舍入|尾差调整|最终分配|", "|---|---:|---:|---:|"]
        for row in r["allocations"]:
            lines.append(f"|{md_id(row['partner'])}|{row['rounded']}|{row['adjustment']}|{row['amount']}|")
        lines += ["", f"调整合计 {c['adjustment']}，已分配 {c['allocated']}，差额 {c['difference']}。",
                  "", "### 边际收益", "", "|原子集|加入伙伴|增益|权重|", "|---|---|---:|---:|"]
        for m in r["marginals"]:
            lines.append(f"|{md_members(m['members'])}|{md_id(m['partner'])}|{m['gain']}|"
                         f"{m['numerator']}/{m['denominator']}|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true")
    source.add_argument("--input", type=Path)
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true")
    args = parser.parse_args(argv)
    try:
        cases = demo() if args.demo else [parse_json(args.input.read_text(encoding="utf-8-sig"))]
        reports = [calculate(case) for case in cases]
        result = dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, reports=reports)
        print(markdown(result) if args.format == "md" else
              json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and any(r["alerts"] for r in reports) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
