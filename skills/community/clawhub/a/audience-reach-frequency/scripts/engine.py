#!/usr/bin/env python3
"""跨渠道广告去重触达与频次核算。"""

import argparse
import json
import re
import string
import sys
from decimal import Decimal, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "跨渠道广告去重触达与频次核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
DISCLAIMER = "仅作辅助核算，不构成最终审计结论。分组互斥性须由数据提供方确认。"
ZERO = Decimal("0")


def count(value, field):
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
        raise ValueError(f"{field} 必须是非负整数")
    token = str(value)
    if not re.fullmatch(r"-?[0-9]+(?:\.0+)?", token):
        raise ValueError(f"{field} 仅接受普通十进制整数或小数部分全为零的数")
    n = Decimal(token)
    if n < ZERO or n.adjusted() >= 40:
        raise ValueError(f"{field} 不得为负，整数部分最多 40 位有效数字")
    return n.copy_abs().to_integral_exact(rounding=ROUND_HALF_UP)


def identifier(value, field):
    if not isinstance(value, str) or not value or value != value.strip():
        raise ValueError(f"{field} 必须为非空字符串，首尾不得留白")
    if any(ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in '\u2028\u2029'
           or 0xd800 <= ord(c) <= 0xdfff for c in value):
        raise ValueError(f"{field} 含控制字符、换行符或无效码位")
    return value


def fields(obj, required):
    if not isinstance(obj, dict) or obj.keys() != set(required.split()):
        raise ValueError(f"对象须且仅含字段 {required}")


def calculate(data):
    # Two 40-digit factors plus up to 19 digits each for channel and cell counts.
    with localcontext() as ctx:
        ctx.prec = 128
        ctx.rounding = ROUND_HALF_UP
        return aggregate(data)


def aggregate(data):
    fields(data, "cap_k cells")
    cap = count(data["cap_k"], "cap_k")
    if not isinstance(data["cells"], list) or not data["cells"]:
        raise ValueError("cells 必须是非空数组")

    seen = set()
    bins = {}
    lost = {}
    details = []
    for cell in data["cells"]:
        fields(cell, "cell_id headcount exposures")
        key = identifier(cell["cell_id"], "cell_id")
        if key in seen:
            raise ValueError("cell_id 重复，无法保证去重")
        seen.add(key)
        people = count(cell["headcount"], "headcount")
        exposures = cell["exposures"]
        if not isinstance(exposures, dict) or not exposures:
            raise ValueError("exposures 必须是非空渠道对象")
        frequency = ZERO
        positive = []
        for channel, raw in exposures.items():
            identifier(channel, "渠道名")
            lost.setdefault(channel, ZERO)
            impressions = count(raw, "exposures")
            frequency += impressions
            if impressions:
                positive.append(channel)
        # A removal eliminates reach only for people with one active channel.
        if len(positive) == 1:
            lost[positive[0]] += people
        if people:
            bins[frequency] = bins.get(frequency, ZERO) + people
        details.append(dict(cell_id=key, headcount=people, frequency=frequency,
                            excess_impressions=people * max(frequency - cap, ZERO)))

    reach = sum((n for f, n in bins.items() if f > ZERO), ZERO)
    excess = sum((row["excess_impressions"] for row in details), ZERO)
    return dict(title=TITLE, policy=POLICY, disclaimer=DISCLAIMER, cap_k=cap,
                status="CRITICAL" if excess else "OK",
                reach=reach, excess_impressions=excess, cells=details,
                histogram={str(f): bins[f] for f in sorted(bins)},
                reach_lost={name: lost[name] for name in sorted(lost)})


def build_demo_data():
    return {"cap_k": 3, "cells": [
        {"cell_id": "未曝光", "headcount": 20, "exposures": {"甲": 0, "乙": 0}},
        {"cell_id": "仅甲", "headcount": 60, "exposures": {"甲": 2}},
        {"cell_id": "仅乙", "headcount": 30, "exposures": {"乙": 3}},
        {"cell_id": "交叉", "headcount": 40, "exposures": {"甲": 2, "乙": 3}},
    ]}


def escape_label(label):
    return "".join("\\" + c if c in string.punctuation else c for c in label)


def render_markdown(r):
    lines = [f"# {r['title']}", "", r["disclaimer"], "",
             f"人均频次上限 K = {r['cap_k']}（{r['policy']}）。",
             f"去重触达 **{r['reach']}** 人，超限曝光 **{r['excess_impressions']}** 次。",
             "", f"**{r['status']}** " + ("存在超限曝光。" if r["excess_impressions"] else "无超限曝光。"),
             "", "## 分组明细", "", "|分组|人数|每人总频次|超限曝光次数|", "|---|---:|---:|---:|"]
    for row in r["cells"]:
        lines.append(f"|{escape_label(row['cell_id'])}|{row['headcount']}|"
                     f"{row['frequency']}|{row['excess_impressions']}|")
    lines += ["", "## 频次直方图", "", "|每人总频次|人数|", "|---:|---:|"]
    lines.extend(f"|{f}|{n}|" for f, n in r["histogram"].items())
    lines += ["", "## 逐一移除渠道", "", "|移除渠道|损失触达人数|", "|---|---:|"]
    lines.extend(f"|{escape_label(c)}|{n}|" for c, n in r["reach_lost"].items())
    return "\n".join(lines)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 对象含重复键")
    return obj


def plain_number(token):
    if "e" in token or "E" in token or token in ("NaN", "Infinity", "-Infinity"):
        raise ValueError("禁止科学计数法和非有限数")
    return count(token, "JSON 数值")


def load_input(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object,
                      parse_int=plain_number, parse_float=plain_number, parse_constant=plain_number)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="内置脱敏示例")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="超限曝光时返回 2")
    args = parser.parse_args(argv)
    try:
        report = calculate(build_demo_data() if args.demo else load_input(args.input))
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, default=str, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["status"] == "CRITICAL" else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
