#!/usr/bin/env python3
"""注塑机射胶行程余量核算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "注塑机射胶行程余量核算"
POLICY = "拟议 / PENDING_POLICY_PARAM"
NOTICE = "仅供工艺核算辅助，不构成最终审核或开机许可。"
KEYS = ("part_mass_g", "cavities", "runner_mass_g", "melt_density_g_cm3",
        "screw_diameter_mm", "stroke_mm", "cushion_mm", "pi")
ZERO = D("0")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("需要十进制数字或数字字符串")
    if isinstance(value, D):
        if not value.is_finite() or not -30 <= value.as_tuple().exponent <= 0 or value.adjusted() >= 30:
            raise ValueError("十进制数超出范围")
        return value or ZERO
    token = str(value)
    if not re.fullmatch(r"-?[0-9]{1,30}(?:\.[0-9]{1,30})?", token):
        raise ValueError("仅允许普通十进制数，整数和小数部分各最多 30 位")
    return D(token) or ZERO


def raw_decimal(token):
    if "e" in token or "E" in token:
        raise ValueError("禁止科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def parse_json(text):
    return json.loads(text, parse_float=raw_decimal, parse_int=raw_decimal,
                      parse_constant=raw_decimal, object_pairs_hook=unique_object)


def fixed(value):
    rounded = value.quantize(D("0.001"), rounding=ROUND_HALF_UP)
    return format(rounded.copy_abs() if not rounded else rounded, "f")


def evaluate(row, seen):
    if not isinstance(row, dict) or set(row) != {"id", *KEYS}:
        raise ValueError("工况字段缺失或多余")
    key = row["id"]
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key):
        raise ValueError("工况 ID 格式错误")
    if key in seen:
        raise ValueError("工况 ID 重复")
    seen.add(key)
    part, count, runner, density, diameter, stroke, cushion, pi = (
        number(row[k]) for k in KEYS)
    if part <= ZERO or count <= ZERO or count != count.to_integral_value():
        raise ValueError("单件质量须为正，型腔数须为正整数")
    if runner < ZERO or stroke <= ZERO or cushion < ZERO:
        raise ValueError("流道质量和料垫不得为负，可用行程须为正")
    if not D("3") < pi < D("4"):
        raise ValueError("圆周率近似值须大于 3 且小于 4")

    mass = part * count + runner
    area = pi * diameter * diameter / D("4") if diameter > ZERO else None
    alerts = []
    if density <= ZERO:
        alerts.append("熔体密度非正")
    if diameter <= ZERO:
        alerts.append("螺杆直径非正")
    result = dict(id=key, cavities=int(count), shot_mass_g=fixed(mass),
                  melt_volume_cm3=fixed(mass / density) if density > ZERO else None,
                  screw_area_mm2=fixed(area) if area is not None else None,
                  required_stroke_mm=None, margin_mm=None, status="CRITICAL", alerts=alerts)
    if alerts:
        return result

    # 通分后直接比较分子，避免循环小数相减或显示舍入改变余量符号。
    numerator = mass * D("1000")
    denominator = density * area
    balance = (stroke - cushion) * denominator - numerator
    result.update(required_stroke_mm=fixed(numerator / denominator),
                  margin_mm=fixed(balance / denominator))
    if balance < ZERO:
        alerts.append("扣除料垫后行程不足")
    elif balance == ZERO:
        result["status"] = "WARNING"
        alerts.append("扣除料垫后无剩余行程")
    else:
        result["status"] = "OK"
    return result


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"shots"}:
        raise ValueError("顶层仅允许 shots")
    rows = data["shots"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("shots 须为非空数组")
    with localcontext() as ctx:
        # 每因子最多 60 位，通分乘积最多五个因子，另留除法及舍入空间。
        ctx.prec = 512
        ctx.rounding = ROUND_HALF_UP
        seen = set()
        results = [evaluate(row, seen) for row in rows]
    return dict(title=TITLE, policy=POLICY, disclaimer=NOTICE, results=results)


def build_demo_data():
    base = dict(part_mass_g="12.5", cavities=4, runner_mass_g="6.52",
                melt_density_g_cm3="0.9", screw_diameter_mm=40, cushion_mm=5, pi="3.14")
    return {"shots": [dict(base, id=key, stroke_mm=s)
                      for key, s in (("A", 60), ("B", 55), ("C", 50))]}


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], "",
             f"料垫与判定规则为{report['policy']}。按舍入前余量判定，— 表示无法计算。",
             "", "|工况|腔数|射胶质量 g|熔体体积 cm³|螺杆面积 mm²|所需行程 mm|余量 mm|状态|提示|",
             "|---|---:|---:|---:|---:|---:|---:|---|---|"]
    for r in report["results"]:
        cells = [r["id"], str(r["cavities"]), r["shot_mass_g"], r["melt_volume_cm3"],
                 r["screw_area_mm2"], r["required_stroke_mm"], r["margin_mm"],
                 r["status"], "、".join(r["alerts"]) or "无"]
        lines.append("|" + "|".join(c or "—" for c in cells) + "|")
    return "\n".join(lines)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "[ERROR] 命令参数无效，请查看 --help\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="演示三种余量状态")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="json")
    parser.add_argument("--strict-exit", action="store_true", help="有严重问题时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_json(
            args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (OSError, ValueError, DecimalException, RecursionError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and any(
        r["status"] == "CRITICAL" for r in report["results"]) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
