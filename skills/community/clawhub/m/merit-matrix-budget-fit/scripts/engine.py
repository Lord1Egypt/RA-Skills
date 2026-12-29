#!/usr/bin/env python3
"""调薪矩阵与预算系数反算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "调薪矩阵与预算系数反算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作预算测算辅助工具，不构成最终审计结论或调薪审批。"
CENT = D("0.01")
BASE = D("10000")
ZERO = D("0")
ONE = D("1")


def parse_number(token):
    if "e" in token.lower() or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", token):
        raise ValueError("仅接受普通十进制数")
    return D(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def read_json(text):
    return json.loads(text, parse_int=parse_number, parse_float=parse_number,
                      parse_constant=parse_number, object_pairs_hook=unique_object)


def number(value, field, places):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError(f"{field} 必须为十进制数")
    n = parse_number(value) if isinstance(value, str) else D(value)
    if not n.is_finite() or n < ZERO or n.adjusted() >= 30:
        raise ValueError(f"{field} 必须非负且整数部分最多 30 位")
    if places == 0:
        integral = n.to_integral_value(rounding=ROUND_HALF_UP)
        if n != integral:
            raise ValueError(f"{field} 必须为整数基点")
        n = integral
    elif n.as_tuple().exponent < -places:
        raise ValueError(f"{field} 最多允许 {places} 位小数")
    return n if n else ZERO


def label(s):
    if (not isinstance(s, str) or not s or s != s.strip()
            or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                   or 0xD800 <= ord(c) <= 0xDFFF for c in s)):
        raise ValueError("标识必须为非空文本，不能含首尾空白、控制字符或非法码位")
    return s


def fields(obj, required):
    if not isinstance(obj, dict) or set(obj) != set(required.split()):
        raise ValueError(f"对象必须且仅含 {required}")


def map_employees(grid, employees):
    if not isinstance(grid, dict) or not grid:
        raise ValueError("grid 必须为非空对象")
    rates = {}
    columns = None
    for grade, row in grid.items():
        label(grade)
        if not isinstance(row, dict) or not row:
            raise ValueError("矩阵每行须为非空对象")
        if columns is not None and columns != row.keys():
            raise ValueError("矩阵各行评级不完整")
        columns = row.keys()
        for rating, rate in row.items():
            rates[grade, label(rating)] = number(rate, "rate", 12)

    if not isinstance(employees, list) or not employees:
        raise ValueError("employees 必须为非空数组")
    seen = set()
    rows = []
    for emp in employees:
        fields(emp, "id salary grade rating")
        key = label(emp["id"])
        if key in seen:
            raise ValueError("员工标识重复")
        seen.add(key)
        pair = label(emp["grade"]), label(emp["rating"])
        if pair not in rates:
            raise ValueError("员工职级与评级缺少对应费率")
        salary = number(emp["salary"], "salary", 2)
        rows.append((key, *pair, salary, rates[pair]))
    return rows


def calculate(data):
    # Three 30-digit integer parts, 14 fractional digits, plus room for summation.
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        return solve(data)


def solve(data):
    fields(data, "employees grid budget min_bp max_bp")
    budget = number(data["budget"], "budget", 2)
    low = number(data["min_bp"], "min_bp", 0)
    high = number(data["max_bp"], "max_bp", 0)
    if low > high:
        raise ValueError("系数下限不得超过上限")
    rows = map_employees(data["grid"], data["employees"])
    bases = [salary * rate / BASE for _, _, _, salary, rate in rows]

    def amounts(m):
        return ((base * m).quantize(CENT, rounding=ROUND_HALF_UP) for base in bases)

    def cost(m):
        return sum(amounts(m), ZERO)

    # Search for the rightmost feasible point, including rounded-cost plateaus.
    left, right = low, high
    best = None
    while left <= right:
        mid = (left + right) // D("2")
        if cost(mid) <= budget:
            best = mid
            left = mid + ONE
        else:
            right = mid - ONE

    trial = low if best is None else best
    total = cost(trial)
    details = [
        dict(id=key, grade=grade, rating=rating, salary=f"{salary:.2f}",
             rate=format(rate.normalize(), "f"), raise_amount=f"{amount:.2f}")
        for (key, grade, rating, salary, rate), amount in zip(rows, amounts(trial))
    ]
    report = dict(policy=POLICY, disclaimer=NOTICE, budget=f"{budget:.2f}",
                  min_bp=int(low), max_bp=int(high), best_bp=None, trial_bp=int(trial),
                  total_raise=f"{total:.2f}", slack=None, shortfall=None,
                  next_bp=None, next_overrun=None, employees=details, alerts=[])
    if best is None:
        report["shortfall"] = f"{total - budget:.2f}"
        report["alerts"].append(dict(level="CRITICAL", code="NO_FIT",
                                     message="下限试算已超预算，区间内无可行系数。"))
    else:
        report.update(best_bp=int(best), slack=f"{budget - total:.2f}")
        if best < high:
            report.update(next_bp=int(best + ONE), next_overrun=f"{cost(best + ONE) - budget:.2f}")
    return report


def render_markdown(r):
    lines = [f"# {TITLE}", "", f"矩阵、预算及系数范围均为{r['policy']}。{r['disclaimer']}",
             "", "## 预算核对", "",
             f"预算 {r['budget']} 元，系数范围 [{r['min_bp']}, {r['max_bp']}] 基点。"]
    if r["best_bp"] is None:
        a = r["alerts"][0]
        lines += ["", f"**{a['level']} · {a['code']}** {a['message']}缺口 {r['shortfall']} 元。"]
    else:
        lines += ["", f"最高可行系数 {r['best_bp']} 基点，结余 {r['slack']} 元。",
                  f"下一步 {r['next_bp']} 基点将超预算 {r['next_overrun']} 元。"
                  if r["next_bp"] is not None else "已达系数上限。"]
    lines += ["", f"## 按 {r['trial_bp']} 基点试算，调薪合计 {r['total_raise']} 元", "",
              "|员工标识|职级|评级|薪资（元）|费率（比例）|增加额（元）|", "|---|---|---|---:|---:|---:|"]
    for row in r["employees"]:
        cells = [re.sub(r"([\\|*_`<>\[\]~&])", r"\\\1", v) for v in row.values()]
        lines.append("|" + "|".join(cells) + "|")
    return "\n".join(lines)


def demo():
    return dict(budget="800", min_bp=9000, max_bp=11000,
                grid={"G1": {"A": "0.05", "B": "0.03"}, "G2": {"A": "0.06", "B": "0.04"}},
                employees=[dict(id="E01", grade="G1", rating="B", salary=8000),
                           dict(id="E02", grade="G2", rating="A", salary=12000)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="无解时返回 2")
    args = parser.parse_args(argv)
    try:
        data = demo() if args.demo else read_json(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
