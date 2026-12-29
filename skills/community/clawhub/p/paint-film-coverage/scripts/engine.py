#!/usr/bin/env python3
"""涂层干膜耗漆与桶数测算。"""

import argparse
import json
import re
import sys
from decimal import Decimal as D, DecimalException, ROUND_HALF_UP, localcontext
from pathlib import Path

TITLE = "涂层干膜耗漆与桶数测算"
FIELDS = ("area_m2", "dry_microns", "solids_fraction", "transfer_efficiency", "can_litres")
ZERO = D("0")
ONE = D("1")


def number(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, D)):
        raise ValueError("数值必须为普通十进制数或对应字符串")
    if isinstance(value, D):
        if not value.is_finite() or not -12 <= value.as_tuple().exponent <= 0:
            raise ValueError("十进制数精度或格式无效")
        value = format(value, "f")
    if not re.fullmatch(r"-?[0-9]{1,24}(?:\.[0-9]{1,12})?", str(value)):
        raise ValueError("仅接受整数部分最多 24 位、小数部分最多 12 位的十进制数")
    result = D(value)
    if result < ZERO:
        raise ValueError("数量和比例不能为负数")
    return result or ZERO


def parse_token(token):
    if "e" in token or "E" in token:
        raise ValueError("不接受科学计数法")
    return number(token)


def unique_object(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 含重复字段")
    return obj


def parse_input(raw):
    return json.loads(raw, parse_int=parse_token, parse_float=parse_token,
                      parse_constant=parse_token, object_pairs_hook=unique_object)


def coating_id(value):
    if not isinstance(value, str) or any(
        ord(c) < 32 or 0x7f <= ord(c) <= 0x9f or c in "\u2028\u2029"
        or 0xd800 <= ord(c) <= 0xdfff for c in value
    ):
        raise ValueError("涂层 ID 必须是无控制字符的有效文本")
    if not value.strip():
        raise ValueError("涂层 ID 不能为空")
    return value.strip()


def litres(value):
    return format(value.quantize(D("0.001"), rounding=ROUND_HALF_UP), "f")


def estimate(key, area, thickness, solids, efficiency, capacity):
    dry = area * thickness / D("1000")
    ratio = solids * efficiency
    # 在干膜体积上做精确商余运算，避免先舍入耗漆量导致少买一桶。
    per_can = ratio * capacity
    whole, remainder = divmod(dry, per_can)
    cans = whole + ONE if remainder else whole
    unused = (per_can - remainder) / ratio if remainder else ZERO
    return dict(id=key, dry_litres=litres(dry), required_litres=litres(dry / ratio),
                cans=int(cans), purchased_litres=litres(cans * capacity),
                unused_litres=litres(unused))


def calculate(data):
    if not isinstance(data, dict) or set(data) != {"coatings"}:
        raise ValueError("根对象应仅含 coatings")
    rows = data["coatings"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("coatings 必须是非空数组")
    alerts, results, seen = [], [], set()
    with localcontext() as ctx:
        # 每个因子最多 36 位有效数字，三因子积最多 108 位，另留除法保护位。
        ctx.prec = 200
        ctx.rounding = ROUND_HALF_UP
        for index, row in enumerate(rows, 1):
            if not isinstance(row, dict) or set(row) != {"id", *FIELDS}:
                raise ValueError(f"第 {index} 行字段缺失或多余")
            key = coating_id(row["id"])
            if key in seen:
                raise ValueError(f"第 {index} 行涂层 ID 重复")
            seen.add(key)
            values = {field: number(row[field]) for field in FIELDS}
            blocked = False
            for field in ("solids_fraction", "transfer_efficiency", "can_litres"):
                if values[field] == ZERO:
                    code, message = "ZERO_DIVISOR", "除数不能为零"
                elif field != "can_litres" and values[field] > ONE:
                    code, message = "FRACTION_ABOVE_ONE", "比例不能超过 1"
                else:
                    continue
                alerts.append(dict(level="CRITICAL", id=key, field=field,
                                   code=code, message=message))
                blocked = True
            if not blocked:
                results.append(estimate(key, *(values[field] for field in FIELDS)))
    return dict(skill_id="440_paint_film_coverage", policy="拟议 / PENDING_POLICY_PARAM",
                disclaimer="仅供辅助测算，不构成最终审计或采购结论。",
                results=results, alerts=alerts)


def escape_id(key):
    return re.sub(r"([!-/:-@\[-`{-~])", r"\\\1", key)


def render_markdown(report):
    lines = [f"# {TITLE}", "", report["disclaimer"], f"未确认参数均为{report['policy']}。",
             "", "## 风险提示", ""]
    for alert in report["alerts"]:
        lines.append(f"- **{alert['level']}** {escape_id(alert['id'])} "
                     f"`{alert['field']}` {alert['message']}（{alert['code']}），该涂层未测算。")
    if not report["alerts"]:
        lines.append("无预警。")
    lines += ["", "## 各涂层独立采购", "", "|涂层|干膜 L|耗漆 L|桶数|采购 L|余漆 L|",
              "|---|---:|---:|---:|---:|---:|"]
    for row in report["results"]:
        lines.append(f"|{escape_id(row['id'])}|{row['dry_litres']}|{row['required_litres']}|"
                     f"{row['cans']}|{row['purchased_litres']}|{row['unused_litres']}|")
    return "\n".join(lines)


def build_demo_data():
    base = dict(id="底涂", area_m2=1200, dry_microns=75, solids_fraction="0.6",
                transfer_efficiency="0.8", can_litres=20)
    return dict(coatings=[base, dict(base, id="面涂", dry_microns=50),
                          dict(base, id="待核涂层", solids_fraction="1.05", transfer_efficiency=0)])


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, f"[ERROR] {message}\n")


def main(argv=None):
    parser = Parser(description=TITLE, allow_abbrev=False)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="脱敏演示")
    source.add_argument("--input", type=Path, help="UTF-8 JSON 文件")
    parser.add_argument("--format", choices=("json", "md"), default="md")
    parser.add_argument("--strict-exit", action="store_true", help="严重风险时返回 2")
    args = parser.parse_args(argv)
    try:
        data = build_demo_data() if args.demo else parse_input(args.input.read_text(encoding="utf-8-sig"))
        report = calculate(data)
    except (ValueError, OSError, DecimalException, RecursionError, OverflowError) as exc:
        print(f"[ERROR] 输入无效，{exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2)
          if args.format == "json" else render_markdown(report))
    return 2 if args.strict_exit and report["alerts"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    raise SystemExit(main())
