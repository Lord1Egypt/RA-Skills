#!/usr/bin/env python3
"""平衡交叉量具 R&R 分析。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "交叉量具重复性与再现性分析"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作辅助分析，不构成最终审核或验收结论。"
ZERO = D(0)
HUNDRED = D(100)


def number(v):
    if isinstance(v, bool) or not isinstance(v, (str, int, D)):
        raise ValueError("数值类型无效")
    token = format(v, "f") if isinstance(v, D) else str(v)
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?(?:0|[1-9][0-9]{0,29})(?:\.[0-9]{1,18})?", token):
        raise ValueError("须用普通十进制，整数最多30位，小数最多18位")
    value = D(token)
    return value if value else ZERO


def raw_number(token):
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def load_data(text):
    return json.loads(text, parse_float=raw_number, parse_int=raw_number,
                      parse_constant=raw_number, object_pairs_hook=unique_object)


def dimension(ids, key):
    if not isinstance(ids, list) or len(ids) < 2:
        raise ValueError(f"{key} 至少需要两个 ID")
    for item in ids:
        if (not isinstance(item, str) or not item or item != item.strip()
                or any(ord(c) < 32 or 127 <= ord(c) <= 159 or c in "\u2028\u2029"
                       or 0xD800 <= ord(c) <= 0xDFFF for c in item)):
            raise ValueError(f"{key} ID 无效")
    if len(set(ids)) != len(ids):
        raise ValueError(f"{key} ID 重复")
    return len(ids)


def mean_squares(matrix, parts, operators, repeats):
    """将四个均方通分，保留精确分子直到完成方差截断与判级。"""
    if not isinstance(matrix, list) or len(matrix) != parts:
        raise ValueError("测量行数与零件数不符")
    columns = [ZERO] * operators
    squares = cells = rows = ZERO
    for i, row in enumerate(matrix, 1):
        if not isinstance(row, list) or len(row) != operators:
            raise ValueError(f"第{i}行操作员数不符")
        row_total = ZERO
        for j, cell in enumerate(row):
            if not isinstance(cell, list) or len(cell) != repeats:
                raise ValueError(f"第{i}行第{j+1}列重复次数不符")
            total = ZERO
            for reading in cell:
                x = number(reading)
                total += x
                squares += x * x
            cells += total * total
            row_total += total
            columns[j] += total
        rows += row_total * row_total

    p, o, r = D(parts), D(operators), repeats
    grand_sq = sum(columns, ZERO) ** 2
    cols = sum((v * v for v in columns), ZERO)
    denominator = p * o * r * (p - 1) * (o - 1) * (r - 1)
    return {
        "E": (r * squares - cells) * (p - 1) * (o - 1),
        "I": (p * o * cells - p * rows - o * cols + grand_sq) * (r - 1),
        "O": (o * cols - grand_sq) * (p - 1) * (r - 1),
        "P": (p * rows - grand_sq) * (o - 1) * (r - 1),
    }, denominator


def display(value):
    if not value:
        return "0"
    # 至少保留十二位小数精度，小方差保留十二位有效数字。
    unit = D(1).scaleb(min(-12, value.adjusted() - 11))
    return format(value.quantize(unit, rounding=ROUND_HALF_UP), "f").rstrip("0").rstrip(".")


def calculate(data):
    required = {"parts", "operators", "r", "measurements"}
    if not isinstance(data, dict) or not required <= data.keys() <= required | {"warn_pct", "critical_pct"}:
        raise ValueError("字段缺失或多余")
    parts = dimension(data["parts"], "parts")
    operators = dimension(data["operators"], "operators")
    r = number(data["r"])
    if r < 2 or r != r.to_integral_value():
        raise ValueError("r 必须是至少为2的整数")
    warn = number(data.get("warn_pct", 10))
    critical = number(data.get("critical_pct", 30))
    if not ZERO < warn < critical <= HUNDRED:
        raise ValueError("要求 0 < warn_pct < critical_pct ≤ 100")

    with localcontext() as ctx:
        # 读数最多48位有效数字，另留计数乘积和阈值平方的空间。
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        p, o, r = D(parts), D(operators), D(int(r))
        ms, denominator = mean_squares(data["measurements"], parts, operators, r)
        # 为方差分量追加公共分母 p*o*r。
        scale = p * o * r
        components = {
            "error": ms["E"] * scale,
            "interaction": max(ZERO, ms["I"] - ms["E"]) * p * o,
            "operator": max(ZERO, ms["O"] - ms["I"]) * o,
            "part": max(ZERO, ms["P"] - ms["I"]) * p,
        }
        gage = components["error"] + components["interaction"] + components["operator"]
        total = gage + components["part"]
        if not total:
            raise ValueError("总方差为零，无法计算量具占比")
        components.update(gage=gage, total=total)
        squared = HUNDRED ** 2 * gage
        level = "OK"
        if squared >= critical ** 2 * total:
            level = "CRITICAL"
        elif squared >= warn ** 2 * total:
            level = "WARNING"
        pct = (HUNDRED * (gage / total).sqrt()).quantize(D("0.000001"), rounding=ROUND_HALF_UP)
        return dict(parts=parts, operators=operators, r=int(r),
                    mean_squares={k: display(v / denominator) for k, v in ms.items()},
                    variance={k: display(v / (denominator * scale)) for k, v in components.items()},
                    grr_pct=format(pct, "f"), level=level, policy=POLICY,
                    warn_pct=format(warn, "f"), critical_pct=format(critical, "f"),
                    disclaimer=NOTICE)


def build_demo_data():
    return dict(parts=["P1", "P2", "P3"], operators=["A", "B"], r=2,
                measurements=[[["9.99", "10.01"], ["10.03", "10.05"]],
                              [["10.04", "10.06"], ["10.08", "10.10"]],
                              [["10.09", "10.11"], ["10.13", "10.15"]]])


def render_markdown(report):
    v = report["variance"]
    ms = report["mean_squares"]
    lines = [f"# {TITLE}", "", NOTICE, "",
             f"零件 {report['parts']} 件，操作员 {report['operators']} 位，每格重复 {report['r']} 次。",
             "", f"量具 R&R 占比 **{report['grr_pct']}%**，等级 **{report['level']}**。",
             f"阈值（{POLICY}）预警 ≥ {report['warn_pct']}%，严重 ≥ {report['critical_pct']}%。",
             "按未舍入占比判级。", "", "## 双因素方差分析", "",
             "|来源|均方|方差分量|", "|---|---:|---:|"]
    for label, key, component in (("重复误差", "E", "error"), ("交互", "I", "interaction"),
                                  ("操作员", "O", "operator"), ("零件", "P", "part")):
        lines.append(f"|{label} {key}|{ms[key]}|{v[component]}|")
    lines.extend(["", f"量具方差 G 为 {v['gage']}，总方差为 {v['total']}。"])
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] 参数无效，{message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件，- 表示标准输入")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="严重时返回 2")
    args = parser.parse_args(argv)
    try:
        if args.demo:
            data = build_demo_data()
        else:
            raw = sys.stdin.buffer.read() if args.input == Path("-") else args.input.read_bytes()
            data = load_data(raw.decode("utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["level"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
