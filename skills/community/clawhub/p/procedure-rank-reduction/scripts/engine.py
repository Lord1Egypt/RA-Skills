#!/usr/bin/env python3
"""同次多项诊疗支付折减复核。"""

import argparse
import json
import re
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path
from string import punctuation

TITLE = "同次多项诊疗支付折减复核"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供辅助复核，不构成最终审计或支付决定。"
CENT = Decimal("0.01")
ZERO = Decimal("0")
ONE = Decimal("1")


def token(raw):
    if "e" in raw or "E" in raw or not re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", raw):
        raise ValueError("只接受普通十进制数")
    if len(raw.lstrip("-").replace(".", "")) > 48:
        raise ValueError("数值最多 48 位数字")
    return Decimal(raw)


def number(value, key, *, factor=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{key} 必须为十进制数")
    n = value if isinstance(value, Decimal) else token(str(value))
    if not n.is_finite() or n < ZERO:
        raise ValueError(f"{key} 必须为非负有限数")
    if len(n.as_tuple().digits) > 48 or not -48 <= n.as_tuple().exponent <= 0:
        raise ValueError(f"{key} 精度超限")
    if factor and n > ONE:
        raise ValueError("折减系数须在 [0,1] 内")
    if not factor and n.as_tuple().exponent < -2:
        raise ValueError(f"{key} 最多两位小数")
    return n or ZERO


def money(n):
    return format(n.quantize(CENT, rounding=ROUND_HALF_UP), "f")


def ratio(n):
    return format(n.normalize(), "f")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def loads(raw):
    return json.loads(raw, parse_int=token, parse_float=token, parse_constant=token,
                      object_pairs_hook=unique_object)


def fields(obj, names):
    if not isinstance(obj, dict) or set(obj) != set(names.split()):
        raise ValueError(f"对象必须且只能含字段 {names}")


def records(rows, key):
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"{key} 必须为非空数组")
    return rows


def identifier(value, seen, key):
    if (not isinstance(value, str) or not value or value.strip() != value
            or any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
                   or 0xd800 <= ord(c) <= 0xdfff for c in value)):
        raise ValueError(f"{key} 无效")
    if value in seen:
        raise ValueError(f"{key} 重复")
    seen.add(value)
    return value


def review(row, seen, factors, tolerance):
    fields(row, "encounter_id payment lines")
    eid = identifier(row["encounter_id"], seen, "encounter_id")
    payment = number(row["payment"], "payment")
    ids = set()
    items = []
    for line in records(row["lines"], "lines"):
        fields(line, "line_id allowance exempt")
        lid = identifier(line["line_id"], ids, "line_id")
        if not isinstance(line["exempt"], bool):
            raise ValueError("exempt 必须为布尔值")
        items.append((line["exempt"], number(line["allowance"], "allowance"), lid))

    items.sort(key=lambda item: (item[0], -item[1], item[2]))
    total = ZERO
    details = []
    for position, (exempt, allowance, lid) in enumerate(items, 1):
        if not exempt and str(position) not in factors:
            raise ValueError(f"缺少第 {position} 位折减系数")
        factor = ONE if exempt else factors[str(position)]
        payable = (allowance * factor).quantize(CENT, rounding=ROUND_HALF_UP)
        total += payable
        details.append(dict(line_id=lid, allowance=money(allowance), exempt=exempt,
                            rank=None if exempt else position, factor=ratio(factor),
                            payable=money(payable)))
    variance = payment - total
    return dict(encounter_id=eid, lines=details, expected=money(total), payment=money(payment),
                variance=money(variance), absolute_variance=money(abs(variance)),
                status="CRITICAL" if abs(variance) > tolerance else "OK")


def calculate(data):
    with localcontext() as ctx:
        # Two 48-digit operands fit exactly, with room for cent rounding and sums.
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        fields(data, "rank_factors tolerance encounters")
        tolerance = number(data["tolerance"], "tolerance")
        raw = data["rank_factors"]
        if not isinstance(raw, dict) or set(raw) != {str(i) for i in range(1, len(raw) + 1)}:
            raise ValueError("rank_factors 必须为从 1 连续编号的对象")
        factors = {str(i): number(raw[str(i)], "rank_factors", factor=True)
                   for i in range(1, len(raw) + 1)}
        seen = set()
        results = [review(row, seen, factors, tolerance)
                   for row in records(data["encounters"], "encounters")]
        return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, tolerance=money(tolerance),
                    rank_factors={k: ratio(v) for k, v in factors.items()},
                    encounters=results, critical_count=sum(1 for r in results if r["status"] == "CRITICAL"))


def build_demo_data():
    return dict(rank_factors={"1": 1, "2": "0.5"}, tolerance="0.01", encounters=[
        dict(encounter_id="E-A", payment="175.02", lines=[
            dict(line_id="B", allowance="50.01", exempt=False),
            dict(line_id="A", allowance=100, exempt=False),
            dict(line_id="X", allowance=50, exempt=True)]),
        dict(encounter_id="E-B", payment=79, lines=[
            dict(line_id="A", allowance=60, exempt=False),
            dict(line_id="B", allowance=40, exempt=False)])])


def escape(value):
    return "".join("\\" + c if c in punctuation else c for c in value)


def render_markdown(report):
    factors = "、".join(f"第{k}位 {v}" for k, v in report["rank_factors"].items())
    out = [f"# {TITLE}", "", NOTICE, "", f"折减系数与容差均为{POLICY}。",
           f"系数按位次为 {factors or '无'}，容差 {report['tolerance']} 元。",
           f"超差 {report['critical_count']} 次。差额为实付减应付，金额单位为元。"]
    for r in report["encounters"]:
        out.extend(["", f"## 就诊 {escape(r['encounter_id'])} · {r['status']}", "",
                    "|行号|核定额|豁免|位次|系数|应付|", "|---|---:|---|---:|---:|---:|"])
        for line in r["lines"]:
            out.append(f"|{escape(line['line_id'])}|{line['allowance']}|"
                       f"{'是' if line['exempt'] else '否'}|{line['rank'] or '—'}|"
                       f"{line['factor']}|{line['payable']}|")
        out.extend(["", f"应付合计 {r['expected']}，实付 {r['payment']}，"
                    f"差额 {r['variance']}，绝对差额 {r['absolute_variance']}。"])
    return "\n".join(out)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="存在超差时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else loads(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
        print(json.dumps(report, ensure_ascii=False, indent=2)
              if args.format == "json" else render_markdown(report))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    return 2 if args.strict_exit and report["critical_count"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
