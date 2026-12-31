#!/usr/bin/env python3
"""辅助部门交互分配成本核算。"""
import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "辅助部门交互分配成本核算"
NOTICE = "仅供辅助核算，不构成最终审计结论。"
POLICY = "拟议 / PENDING_POLICY_PARAM"
ZERO, ONE, CENT = D(0), D(1), D("0.01")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数")
    token = format(value, "f") if isinstance(value, D) else str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,18})?", token):
        raise ValueError("只接受普通十进制，整数最多30位，小数最多18位")
    result = D(token)
    if result < ZERO:
        raise ValueError("数值不能为负")
    return result or ZERO


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_float=number,
                      parse_int=number, parse_constant=number, object_pairs_hook=unique_object)


def identifier(value):
    if (not isinstance(value, str) or not value or value != value.strip()
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                   or 0xd800 <= ord(c) <= 0xdfff for c in value)):
        raise ValueError("部门 ID 为空、首尾有空白或含非法字符")
    return value


def validate(data):
    required = {"services", "operating_units"}
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"declared_total"}:
        raise ValueError("根字段缺失或多余")
    rows, units = data["services"], data["operating_units"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 64:
        raise ValueError("services 需要 1 至 64 项")
    if not isinstance(units, list) or not 1 <= len(units) <= 1000:
        raise ValueError("operating_units 需要 1 至 1000 项")
    ids = []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"id", "cost", "shares"}:
            raise ValueError("辅助部门必须提供 id、cost、shares")
        ids.append(identifier(row["id"]))
    recipients = set(ids + [identifier(u) for u in units])
    if len(recipients) != len(ids) + len(units):
        raise ValueError("部门 ID 重复")
    costs, shares = [], []
    for row in rows:
        costs.append(number(row["cost"]))
        raw = row["shares"]
        if not isinstance(raw, dict) or not raw.keys() <= recipients:
            raise ValueError("shares 须为已知接收部门到比例的映射")
        ratios = {key: number(v) for key, v in raw.items()}
        if sum(ratios.values(), ZERO) != ONE:
            raise ValueError(f"{row['id']} 的分配比例之和必须等于 1")
        shares.append(ratios)
    declared = number(data["declared_total"]) if "declared_total" in data else None
    return ids, units, costs, shares, declared


def solve(matrix):
    """Bareiss elimination on scaled Decimal integers, then common-denominator backsolve."""
    n = len(matrix)
    scale = D(10) ** 18
    a = [[(x * scale).to_integral_exact() for x in row] for row in matrix]
    previous = ONE
    for k in range(n):
        p = max(range(k, n), key=lambda i: abs(a[i][k]))
        a[k], a[p] = a[p], a[k]
        pivot = a[k][k]
        if not pivot:
            raise ValueError("交互矩阵奇异，请检查是否存在封闭服务循环")
        for i in range(k + 1, n):
            for j in range(k + 1, n + 1):
                a[i][j] = (pivot * a[i][j] - a[i][k] * a[k][j]) / previous
            a[i][k] = ZERO
        previous = pivot
    denominator = abs(previous)
    totals = [ZERO] * n
    for i in reversed(range(n)):
        known = sum((a[i][j] * totals[j] for j in range(i + 1, n)), ZERO)
        totals[i] = (a[i][n] * denominator - known) / a[i][i]
    return totals, denominator


def money(value):
    rounded = value.quantize(CENT, rounding=ROUND_HALF_UP)
    return rounded if rounded else ZERO.quantize(CENT)


def calculate(data):
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 80, ROUND_HALF_UP
        ids, units, costs, shares, declared = validate(data)
        # Each minor has at most n! terms, each factor <= 10^18 except one cost
        # column (< 10^48). Allow two minors per product and guard digits.
        ctx.prec = 40 * len(ids) + 100
        matrix = [[(ONE if i == j else ZERO) - row.get(key, ZERO)
                   for j, row in enumerate(shares)] + [costs[i]]
                  for i, key in enumerate(ids)]
        totals, den = solve(matrix)
        original = sum(costs, ZERO)
        assigned = {u: sum((t * s.get(u, ZERO) for t, s in zip(totals, shares)), ZERO)
                    for u in units}
        if sum(assigned.values(), ZERO) != original * den:
            raise ValueError("未舍入分配额与原始成本不平")
        amounts = {u: money(v / den) for u, v in assigned.items()}
        allocated = sum(amounts.values(), ZERO)
        difference = allocated - money(original)
        alerts = []
        if declared is not None and declared != original:
            alerts.append(dict(level="CRITICAL", code="TOTAL_CONFLICT",
                               message="申报总额与原始成本合计在舍入前不符。"))
        if difference:
            alerts.append(dict(level="WARNING", code="ROUNDING_GAP",
                               message="逐部门舍入产生尾差，未自动调账。"))
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE,
                    service_totals={k: str(money(t / den)) for k, t in zip(ids, totals)},
                    allocations={k: str(v) for k, v in amounts.items()},
                    original_total=str(money(original)), allocated_total=str(allocated),
                    declared_total=str(money(declared)) if declared is not None else None,
                    rounding_gap=str(money(difference)), alerts=alerts)


def build_demo_data():
    return dict(services=[
        dict(id="动力", cost=8000, shares={"维修": "0.2", "甲线": "0.8"}),
        dict(id="维修", cost=4000, shares={"动力": "0.1", "乙线": "0.9"})],
        operating_units=["甲线", "乙线"], declared_total=11900)


def render_markdown(report):
    lines = [f"# {TITLE}", "", NOTICE, "", f"政策参数标记为 {POLICY}。金额单位为元。"]
    for title, field in (("辅助部门交互总成本", "service_totals"), ("经营部门分摊", "allocations")):
        lines += ["", f"## {title}", "", "|部门|金额|", "|---|---:|"]
        for key, amount in report[field].items():
            safe = "".join(c if c.isalnum() else f"&#{ord(c)};" for c in key)
            lines.append(f"|{safe}|{amount}|")
    lines += ["", "## 对账", "", f"原始合计 {report['original_total']}，"
              f"分摊合计 {report['allocated_total']}，尾差 {report['rounding_gap']}，"
              f"申报总额 {report['declared_total'] or '未提供'}。", "", "## 提示", ""]
    lines.extend(f"- **{a['level']}** {a['code']} {a['message']}" for a in report["alerts"])
    if not report["alerts"]:
        lines.append("无预警。")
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
        report = calculate(build_demo_data() if args.demo else load_input(args.input))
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
