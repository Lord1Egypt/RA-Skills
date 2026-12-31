#!/usr/bin/env python3
"""企业资产违约距离测算与目标资产反推。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "企业资产违约距离测算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅作情景测算辅助工具，不构成最终审计结论或授信建议。"
FIELDS = ("V", "B", "m", "s", "T", "target_distance")
ZERO = D("0")
MONEY = D("0.01")
METRIC = D("0.000001")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("须为十进制数")
    token = str(value)
    if "e" in token or "E" in token or not re.fullmatch(
            r"-?[0-9]{1,36}(?:\.[0-9]{1,36})?", token):
        raise ValueError("仅接受普通十进制数，整数和小数部分各最多 36 位")
    result = D(token)
    return result if result else ZERO


class NumericToken(str):
    """保留 JSON 数字的原文，并与字符串类型的场景标识区分。"""


def parse_token(token):
    # 保留原始写法，避免极小的普通小数被 Decimal 转成指数形式。
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return NumericToken(token)


def reject_constant(token):
    raise ValueError("禁止非有限数")


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def load_input(raw):
    return json.loads(raw, parse_int=parse_token, parse_float=parse_token,
                      parse_constant=reject_constant, object_pairs_hook=unique_object)


def plain(value):
    if not value:
        return "0"
    result = format(value, "f")
    return result.rstrip("0").rstrip(".") if "." in result else result


def rounded(value, unit):
    with localcontext() as ctx:
        ctx.prec = max(34, value.adjusted() - unit.adjusted() + 2)
        return plain(value.quantize(unit, rounding=ROUND_HALF_UP))


def measure(row):
    if not isinstance(row, dict) or set(row) != {"id", *FIELDS}:
        raise ValueError("场景须且仅须含 id、V、B、m、s、T、target_distance")
    label = row["id"]
    if type(label) is not str or not re.fullmatch(
            r"[A-Za-z0-9\u4e00-\u9fff_-]{1,64}", label):
        raise ValueError("场景 id 无效")
    values = {key: number(row[key]) for key in FIELDS}
    v, b, drift, sigma, years, target = values.values()
    if min(v, b, sigma, years) <= ZERO:
        raise ValueError("V、B、s 和 T 必须大于零")

    cushion = (v / b).ln()
    carry = (drift - sigma * sigma / D("2")) * years
    scale = sigma * years.sqrt()
    distance = (cushion + carry) / scale
    exponent = target * scale - carry
    if exponent.copy_abs() > D("10000"):
        raise ValueError("反推指数绝对值超过计算上限 10000")
    # 大正指数会产生很长的整数部分，须在计算指数前预留到分的精度。
    with localcontext() as ctx:
        if exponent > D("300"):
            ctx.prec += int(exponent)
            exponent = target * sigma * years.sqrt() - carry
        required = b * exponent.exp()
        gap = max(ZERO, required - v)
    return dict(id=label, inputs={k: plain(n) for k, n in values.items()},
                log_cushion=rounded(cushion, METRIC), distance=rounded(distance, METRIC),
                target_asset_value=rounded(required, MONEY), shortfall=rounded(gap, MONEY),
                level="CRITICAL" if distance < target else "OK")


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"scenarios"}:
        raise ValueError("顶层须且仅须含 scenarios")
    rows = data["scenarios"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 1000:
        raise ValueError("需要 1 至 1000 个场景")
    seen = set()
    results = []
    with localcontext() as ctx:
        ctx.prec = 256
        ctx.rounding = ROUND_HALF_UP
        for row in rows:
            result = measure(row)
            if result["id"] in seen:
                raise ValueError("场景 id 重复")
            seen.add(result["id"])
            results.append(result)
    return dict(policy=POLICY, disclaimer=NOTICE, results=results)


def build_demo_data():
    base = dict(B="8000000", m="0.04", s="0.2", T="1", target_distance="2")
    return dict(scenarios=[dict(base, id="基准", V="13000000"),
                           dict(base, id="压力", V="9000000")])


def render_markdown(report):
    lines = [f"# {TITLE}", "", f"目标距离为{report['policy']}。", report["disclaimer"],
             "", "低于目标距离时标记 CRITICAL，按舍入前数值比较。金额沿用输入单位。", "",
             "|场景|资产 V|债务壁垒 B|年漂移率 m|年波动率 s|年限 T|目标距离|对数缓冲|违约距离|目标资产值|缺口|状态|",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for row in report["results"]:
        # id 白名单排除了反引号和竖线，行内代码可原样保留下划线。
        cells = [f"`{row['id']}`", *row["inputs"].values(), row["log_cushion"], row["distance"],
                 row["target_asset_value"], row["shortfall"], row["level"]]
        lines.append("|" + "|".join(cells) + "|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="低于目标时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else load_input(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(
        row["level"] == "CRITICAL" for row in report["results"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
